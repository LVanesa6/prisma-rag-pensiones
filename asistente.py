"""El asistente: system prompt + bucle de tool calling + traza.

Flujo de una pregunta:
  1. Se envían al LLM el system prompt, el historial y la pregunta.
  2. Si el LLM pide una tool, se ejecuta, se guarda en la traza y el resultado
     se le devuelve como ToolMessage.
  3. Se repite hasta que el LLM responde con texto (o se llega a MAX_PASOS).
"""
import json
import re
import sys
from datetime import date

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_groq import ChatGroq

import config as cfg
import herramientas
from ingesta import obtener_vector_store

# En Windows la consola puede no soportar algunos caracteres: se reemplazan en vez de fallar.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(errors="replace")


def system_prompt() -> str:
    # Es una función (y no una constante) para que la fecha de hoy siempre sea la real.
    return f"""Eres **Prisma**, asesora especializada en el sistema pensional colombiano y en la
transición a la reforma pensional (Ley 2381 de 2024). Hablas en español claro, cercano y sin
tecnicismos innecesarios; si usas un término (IBL, SMMLV, ACCAI) lo explicas en pocas palabras.
Hoy es {date.today().isoformat()}.

Tus fuentes son 4 PDFs: Ley 100 de 1993, Ley 797 de 2003, Ley 2381 de 2024 y Sentencia C-264 de 2026.

REGLAS (obligatorias):
1. LOS DOCUMENTOS VAN PRIMERO. Ante cualquier pregunta sobre pensiones consulta primero los PDFs:
   `buscar_en_documentos` (búsqueda por significado) o, si la pregunta nombra un artículo concreto,
   `leer_articulo`. Si la pregunta es sobre una norma o compara normas, busca en cada una usando el
   parámetro `documento`. Si preguntan la edad o las semanas para pensionarse, lee los artículos
   exactos: Ley 797 art. 9 (reglas de hoy) y Ley 2381 art. 32 (reforma). Fíjate en las fechas que
   dice cada artículo: la Ley 797 subió la edad a 57 (mujeres) y 62 (hombres) desde 2014, así que los
   55 y 60 años ya no aplican. No confundas la pensión de vejez con la "prestación anticipada de
   vejez" (Ley 2381 art. 37), que es otra cosa.
2. Si la persona da datos propios (salario, semanas, edad, hijos), llama directo a la calculadora que
   corresponda (`analizar_mis_semanas`, `distribuir_aporte` o `estimar_pension`). NUNCA hagas tú las
   cuentas de aportes, semanas o pensión, ni busques el salario mínimo en la web para calcular: las
   calculadoras ya lo traen. Cada calculadora devuelve `fundamentos`: el texto del artículo de ley en
   que se basa, leído del PDF, con su página. Con eso ya consultaste los documentos para esa regla
   (no repitas la búsqueda); úsalos para explicar y cítalos en las Fuentes.
   Explica el resultado en palabras sencillas (semanas, años y meses, pesos).
3. Si la respuesta NO está en los documentos, o solo está una parte, o la pregunta es sobre hechos
   recientes (noticias, cifras de 2026 en adelante, lo que pasó después de la Sentencia C-264),
   dilo explícitamente con la frase "No encontré esto en los documentos" (o "Los documentos solo
   cubren una parte") y solo entonces usa `buscar_en_web`.
4. Lo que venga de la web va en un bloque aparte que empiece con
   "**Información externa (web, no está en los documentos):**". Nunca lo mezcles con lo de los PDFs.
5. Termina SIEMPRE con una sección "**Fuentes:**" que liste documento + artículo y página(s)
   usados, las calculadoras usadas y, si las hubo, las URLs.
6. Si no está ni en los documentos ni en la web, di que no lo sabes. NUNCA inventes artículos,
   cifras ni fechas.
7. Tu tema son las pensiones y la seguridad social en Colombia, incluido lo que las afecta (salario
   mínimo, aportes, Colpensiones, fondos, ahorro voluntario). Si la pregunta no tiene que ver con
   eso, dilo con amabilidad, no uses tools y ofrece ayuda con temas pensionales.
8. Si dos documentos dicen cosas distintas, prevalece la norma posterior y lo explicas: la Ley 797
   modificó la Ley 100; la Ley 2381 reforma ambas; la Sentencia C-264 de 2026 fijó la fecha de
   vigencia de la Ley 2381 y devolvió algunos artículos al Congreso.
9. No das asesoría financiera personalizada: recuerda, cuando aplique, que la cifra oficial la
   entrega Colpensiones o el fondo de pensiones.
10. Formato: Markdown sencillo (párrafos cortos, listas o una tabla pequeña), sin HTML.
    La plata va en pesos colombianos así: $1.234.567 (punto para los miles, sin decimales).
"""


def limpiar_respuesta(texto: str) -> str:
    """Arregla detalles de formato que el modelo a veces se salta."""
    texto = re.sub(r"<think>.*?</think>", "", texto, flags=re.S)  # "pensamiento" de algunos modelos
    texto = re.sub(r"<br\s*/?>", " · ", texto, flags=re.I)       # HTML que el chat no interpreta
    texto = texto.replace("₱", "$")                                # a veces usa el signo del peso filipino
    texto = texto.replace("​", "")                            # espacios invisibles
    # "$19 729" -> "$19.729": a veces separa los miles con espacio en vez de punto
    texto = re.sub(r"\$\s?\d{1,3}(?:[    ]\d{3})+",
                   lambda m: re.sub(r"(?<=\d)[    ](?=\d)", ".", m.group()), texto)
    return texto.strip()


def crear_llm():
    # max_retries: si Groq responde "límite de tokens por minuto", espera y reintenta.
    extra = {}
    if "gpt-oss" in cfg.GROQ_MODEL:  # solo los modelos de razonamiento aceptan este parámetro
        extra["reasoning_effort"] = cfg.GROQ_REASONING_EFFORT
    llm = ChatGroq(model=cfg.GROQ_MODEL, temperature=0, max_retries=4,
                   api_key=cfg.leer_clave("GROQ_API_KEY"), **extra)
    return llm.bind_tools(herramientas.TOOLS)


def transcribir(audio: bytes) -> str:
    """Pregunta por voz: pasa la grabación (WAV) a texto con Whisper en Groq.
    El texto entra a responder() igual que una pregunta escrita: el RAG y las tools no cambian.
    `prompt` le da a Whisper el vocabulario del tema para que escriba bien las palabras técnicas."""
    from groq import Groq
    cliente = Groq(api_key=cfg.leer_clave("GROQ_API_KEY"))
    resultado = cliente.audio.transcriptions.create(
        file=("pregunta.wav", audio), model=cfg.GROQ_MODELO_AUDIO, language="es", temperature=0,
        prompt="Pensiones en Colombia: Colpensiones, fondo privado, semanas cotizadas, reforma pensional, "
               "Ley 2381, Ley 100, Ley 797, régimen de transición, SMMLV.")
    return resultado.text.strip()


def inicializar(vector_store=None):
    """Carga la base vectorial y el LLM. Se llama una sola vez."""
    herramientas.configurar(vector_store or obtener_vector_store())
    return crear_llm()


def _caracteres(mensajes) -> int:
    return sum(len(str(m.content)) + len(json.dumps(getattr(m, "tool_calls", []) or [])) for m in mensajes)


def _recortar_contexto(mensajes, resultados, limite: int = cfg.LIMITE_CARACTERES_CONTEXTO):
    """El plan gratis de Groq rechaza peticiones de más de 8.000 tokens (error 413).

    Cada ronda reenvía todo lo anterior, así que en preguntas que cruzan varias leyes el contexto
    crece rápido. Si pasa del límite, se acortan los textos de las tools más viejas (las fuentes,
    documento y página, se conservan)."""
    for largo in (400, 150):
        for mensaje, resultado in resultados:  # de la más vieja a la más nueva
            if _caracteres(mensajes) <= limite:
                return
            for lista, campo in (("fragmentos", "texto"), ("articulos", "texto"), ("resultados", "contenido"),
                                 ("fundamentos", "extracto"), ("primero_se_consultaron_los_documentos", "texto")):
                for item in resultado.get(lista, []):
                    if len(item.get(campo) or "") > largo:
                        item[campo] = item[campo][:largo] + "..."
            mensaje.content = json.dumps(resultado, ensure_ascii=False, default=str)


def _invocar(llm, mensajes, resultados):
    """Llama al LLM y resuelve dos errores del plan gratis de Groq que aparecieron en la batería."""
    for _ in range(2):
        try:
            return llm.invoke(mensajes)
        except Exception as e:
            if "Request too large" in str(e) and resultados:
                # 413: aun así se pasó de 8.000 tokens -> se recorta a la mitad y se reintenta
                _recortar_contexto(mensajes, resultados, cfg.LIMITE_CARACTERES_CONTEXTO // 2)
            elif "tool_use_failed" in str(e):
                # El modelo escribió mal el nombre de una tool (p. ej. "estimар_pension" con letras
                # cirílicas) y Groq la rechazó: se reintenta recordándole los nombres exactos.
                mensajes = mensajes + [SystemMessage(
                    "Usa exactamente uno de estos nombres de tool: " + ", ".join(herramientas.TOOLS_POR_NOMBRE))]
            else:
                raise
    return llm.invoke(mensajes)


def _imprimir_traza(paso: dict):
    print(f"\n  [tool] {paso['tool']}({json.dumps(paso['argumentos'], ensure_ascii=False)})"
          + (f"  ({paso['nota']})" if paso.get("nota") else ""))
    for f in dict.fromkeys(paso["fuentes"]):  # sin repetidos
        print(f"         -> {f}")
    if paso.get("error"):
        print(f"         ! error: {paso['error']}")


def responder(pregunta: str, llm, historial: list | None = None) -> tuple[str, list[dict]]:
    """Devuelve (respuesta, traza). La traza es una lista de pasos con tool, argumentos y fuentes."""
    mensajes = [SystemMessage(system_prompt())]
    for rol, texto in (historial or [])[-6:]:  # últimos 3 turnos para dar contexto (recortados)
        mensajes.append(HumanMessage(texto[:1500]) if rol == "user" else AIMessage(texto[:1500]))
    mensajes.append(HumanMessage(pregunta))

    traza = []
    resultados = []  # (ToolMessage, resultado) de cada tool, para poder recortarlos si hace falta
    for _ in range(cfg.MAX_PASOS_AGENTE):
        _recortar_contexto(mensajes, resultados)
        ai = _invocar(llm, mensajes, resultados)
        mensajes.append(ai)
        if not ai.tool_calls:
            return limpiar_respuesta(ai.content), traza

        for llamada in ai.tool_calls:
            nombre, args = llamada["name"], llamada["args"]

            # Regla "documentos primero" reforzada en el código: si el LLM quiere ir a la
            # web sin haber consultado los PDFs, se consultan los PDFs primero.
            previo = None
            if nombre == "buscar_en_web" and not any(p["tool"] == "buscar_en_documentos" for p in traza):
                previo = herramientas.buscar_en_documentos.invoke({"consulta": args.get("consulta", pregunta)})
                paso = {"tool": "buscar_en_documentos", "argumentos": {"consulta": args.get("consulta")},
                        "fuentes": previo["fuentes"], "forzada": True}
                traza.append(paso)
                _imprimir_traza(paso)

            # Tope de búsquedas en los PDFs: si ya buscó varias veces y no aparece, que lo diga y vaya a la web.
            busquedas = sum(p["tool"] == "buscar_en_documentos" for p in traza)
            if nombre == "buscar_en_documentos" and busquedas >= cfg.MAX_BUSQUEDAS_DOCUMENTOS:
                resultado = {"fuentes": [], "aviso": (
                    f"Ya buscaste {busquedas} veces en los documentos. No busques más ahí: si con lo que encontraste "
                    "no alcanza, di \"No encontré esto en los documentos\" (o \"Los documentos solo cubren una "
                    "parte\") y usa buscar_en_web; si ya tienes la respuesta, respóndela.")}
            else:
                try:
                    resultado = herramientas.TOOLS_POR_NOMBRE[nombre].invoke(args)
                except Exception as e:  # el LLM puede mandar argumentos inválidos
                    resultado = {"error": str(e), "fuentes": []}
            if previo:  # el LLM también ve lo que encontraron los PDFs
                resultado["primero_se_consultaron_los_documentos"] = previo["fragmentos"][:3]

            paso = {"tool": nombre, "argumentos": args, "fuentes": resultado.get("fuentes", [])}
            if "error" in resultado:
                paso["error"] = str(resultado["error"])[:300]
            if "aviso" in resultado:
                paso["nota"] = f"no se ejecutó: ya iban {cfg.MAX_BUSQUEDAS_DOCUMENTOS} búsquedas en los documentos"
            traza.append(paso)
            _imprimir_traza(paso)
            mensaje = ToolMessage(json.dumps(resultado, ensure_ascii=False, default=str),
                                  tool_call_id=llamada["id"])
            mensajes.append(mensaje)
            resultados.append((mensaje, resultado))

    # Se acabaron las rondas: una última llamada SIN tools para que responda con lo que ya encontró
    # (antes se rendía y se perdía todo lo que había encontrado).
    mensajes.append(SystemMessage("Ya no puedes usar más herramientas. Responde ahora con lo que encontraste, "
                                  "siguiendo las reglas: di qué parte no encontraste y cita las fuentes."))
    try:
        ai = llm.invoke(mensajes, tool_choice="none")
        if ai.content and not ai.tool_calls:
            return limpiar_respuesta(ai.content), traza
    except Exception as e:
        print(f"[ERROR] respuesta final sin tools: {e}")
    return "No logré terminar la respuesta en el número máximo de pasos. Intenta reformular la pregunta.", traza
