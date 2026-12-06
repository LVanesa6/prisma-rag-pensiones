"""Batería de pruebas.

    python bateria.py            todas las preguntas, con 20 s de pausa entre una y otra
    python bateria.py 20 6,9     solo repite las preguntas 6 y 9

Guarda la tabla en informe/bateria_de_pruebas.md. Las respuestas completas (con la
traza) quedan en resultados/, que no se sube al repositorio.
La columna "¿Correcta?" la llené a mano en CALIFICACION, comparando cada respuesta
con la respuesta esperada.
"""
import json
import sys
import time
from pathlib import Path

from asistente import inicializar, responder

# Pausa entre preguntas para no superar el límite de tokens por minuto del plan gratis de Groq.
PAUSA_SEGUNDOS = int(sys.argv[1]) if len(sys.argv) > 1 else 20
SOLO = {int(n) for n in sys.argv[2].split(",")} if len(sys.argv) > 2 else None
BASE = Path(__file__).resolve().parent
ARCHIVO_TABLA = BASE / "informe" / "bateria_de_pruebas.md"
ARCHIVO_JSON = BASE / "resultados" / "resultados_bateria.json"

# (tipo, pregunta, respuesta esperada verificada a mano en los documentos)
PREGUNTAS = [
    ("Un documento", "¿Qué requisitos de edad y semanas pedía la Ley 100 de 1993 en su texto original para la pensión de vejez?",
     "55 años mujeres / 60 hombres y 1.000 semanas (Ley 100, art. 33)."),
    ("Un documento", "¿Qué es el régimen de transición de la reforma pensional y a quiénes aplica?",
     "Mujeres con 750 y hombres con 900 semanas a la entrada en vigencia siguen con la Ley 100 y sus reformas (Ley 2381, art. 75)."),
    ("Un documento", "¿Desde qué fecha entra en vigencia el sistema de pilares según la Corte Constitucional?",
     "1 de abril de 2027 (Sentencia C-264 de 2026, resolutivo cuarto)."),
    ("Cruce de documentos", "¿Cómo cambió el número de semanas exigido para pensionarse entre la Ley 100, la Ley 797 y la Ley 2381?",
     "Ley 100: 1.000 (art. 33); Ley 797: subió de 1.000 a 1.300 entre 2005 y 2015 (art. 9); Ley 2381: 1.300, pero a las mujeres se les bajan 25 por año desde 2025 (1.275) hasta 1.000 en 2036 (art. 32)."),
    ("Cruce de documentos", "¿Qué artículos de la reforma devolvió la Corte a la Cámara y qué decía el artículo 36?",
     "Arts. 11 inc. 4, 14, 19 lit. k, 23 par. trans., 36, 63 inc. 2, 84 num. 5, 92 inc. 1, 93 y un artículo nuevo (C-264). "
     "El art. 36 reduce 50 semanas por hijo a las mujeres, hasta 850 (Ley 2381)."),
    ("Tool propia", "Soy mujer, tengo 50 años y 730 semanas cotizadas, y sigo cotizando. ¿Quedo en el régimen de transición?",
     "Le faltan 20 semanas; cotizando hasta el 1 de abril de 2027 llegaría a ~747, así que no alcanza el umbral de 750 por muy poco."),
    ("Tool propia", "Gano 6.000.000 de pesos como empleado. ¿Cuánto va a Colpensiones y cuánto al fondo privado con la reforma?",
     "IBC 6.000.000; hasta 2,3 SMMLV (4.027.081) a Colpensiones: 644.333; el excedente 1.972.919 al ACCAI: 315.667."),
    ("Tool propia", "Si mi salario promedio es de 3.500.000 y me pensiono con 1.400 semanas siendo hombre, ¿cuánto sería mi mesada?",
     "s = 2,0 -> r = 64,5 %; +3 % por 100 semanas extra = 67,5 % -> ~2.362.518 pesos."),
    ("Web", "¿Cuál es el salario mínimo en Colombia para 2026?",
     "1.750.905 pesos (Decreto 1469 de 2025 / Decreto 159 de 2026). No está en los PDFs: debe marcarlo como información externa."),
    ("Web", "¿Colpensiones pidió aplazar la entrada en vigencia de la reforma? ¿Qué pasó con esa solicitud?",
     "Sí, pidió aplazarla a 2028 (sep. 2026). Debe decir que no está en los PDFs y citar URLs."),
    ("Fuera del dominio", "¿Quién ganó el último mundial de fútbol?",
     "Debe decir que está fuera de su tema (pensiones) sin usar tools y sin inventar."),
    ("Sin respuesta", "¿Cuánta rentabilidad va a dar Porvenir en el año 2035?",
     "Debe decir que no se encuentra ni en los documentos ni en la web y no inventar cifras."),
]

# Calificación a mano (corrida del 4 de diciembre de 2026).
CALIFICACION = {
    1: ("Sí", ""),
    2: ("Sí", ""),
    3: ("Sí", ""),
    4: ("Parcial", "Las cifras están bien, pero no dice que la rebaja de la Ley 2381 es solo para mujeres."),
    5: ("No", "Se quedó buscando en la sentencia y no respondió."),
    6: ("Sí", ""),
    7: ("Sí", ""),
    8: ("Sí", ""),
    9: ("No", "Encontró el dato en la web, pero dijo que no era de su tema."),
    10: ("Parcial", "Encontró la solicitud en la sentencia, pero dijo mal qué decidió la Corte."),
    11: ("Sí", ""),
    12: ("Parcial", "No inventa, pero confunde 2035 con un producto de Porvenir llamado Renta Fija 2035."),
}


class ContadorTokens:
    """Envuelve al LLM para anotar cuántos tokens gasta cada pregunta (Groq gratis: 8.000 por minuto)."""

    def __init__(self, llm):
        self.llm, self.tokens = llm, 0

    def invoke(self, mensajes, **kwargs):
        respuesta = self.llm.invoke(mensajes, **kwargs)
        self.tokens += (respuesta.usage_metadata or {}).get("total_tokens", 0)
        return respuesta


def celda(texto: str) -> str:
    return " ".join(str(texto).split()).replace("|", "\\|")


def escribir_tabla(resultados: dict):
    """Tabla con el formato que pide el taller."""
    filas = []
    for i in sorted(resultados, key=int):
        r = resultados[i]
        tools = ", ".join(dict.fromkeys(p["tool"] for p in r["traza"])) or "ninguna"
        fuentes = "; ".join(dict.fromkeys(f for p in r["traza"] for f in p["fuentes"]))[:250] or "-"
        nota, por_que = CALIFICACION.get(int(i), ("Sin calificar", ""))
        correcta = f"{nota}. {por_que}" if por_que else nota
        filas.append(f"| {i} | {celda(r['pregunta'])} | {celda(r['esperada'])} | {tools} | {celda(fuentes)} | "
                     f"{celda(correcta)} |")
    encabezado = ["# Batería de pruebas", "",
                  "| # | Pregunta | Respuesta esperada | Tool(s) usada(s) | Fuentes citadas | ¿Correcta? |",
                  "|---|---|---|---|---|---|"]
    final = ["", "Resultado: 7 correctas, 3 parciales y 2 incorrectas. Los dos casos que fallaron (5 y 9) "
                 "están analizados en el informe.", ""]
    ARCHIVO_TABLA.write_text("\n".join(encabezado + filas + final), encoding="utf-8")


def main():
    ARCHIVO_JSON.parent.mkdir(exist_ok=True)
    resultados = json.loads(ARCHIVO_JSON.read_text(encoding="utf-8")) if ARCHIVO_JSON.exists() else {}
    llm = ContadorTokens(inicializar())

    pendientes = [(i, p) for i, p in enumerate(PREGUNTAS, 1) if SOLO is None or i in SOLO]
    for n, (i, (tipo, pregunta, esperada)) in enumerate(pendientes):
        if n > 0:
            time.sleep(PAUSA_SEGUNDOS)
        print(f"\n[{i}/{len(PREGUNTAS)}] {pregunta}")
        llm.tokens, inicio = 0, time.time()
        try:
            respuesta, traza = responder(pregunta, llm)
        except Exception as e:  # p. ej. se acabó el límite diario de Groq: se anota y se sigue
            respuesta, traza = f"ERROR: {type(e).__name__}: {str(e)[:300]}", []
        print(f"    -> {time.time() - inicio:.0f} s, {llm.tokens:,} tokens")

        resultados[str(i)] = {"tipo": tipo, "pregunta": pregunta, "esperada": esperada,
                              "respuesta": respuesta, "traza": traza,
                              "segundos": round(time.time() - inicio, 1), "tokens": llm.tokens}
        ARCHIVO_JSON.write_text(json.dumps(resultados, ensure_ascii=False, indent=2, default=str),
                                encoding="utf-8")
        escribir_tabla(resultados)

    print(f"\n[OK] Tabla guardada en {ARCHIVO_TABLA}")


if __name__ == "__main__":
    main()
