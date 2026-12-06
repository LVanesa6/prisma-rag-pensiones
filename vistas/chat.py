"""Pregúntale a Prisma: el chat con el asistente RAG (asistente.py).

Trazabilidad: debajo de cada respuesta, "Cómo llegó a esta respuesta" muestra qué tool se llamó, con qué
argumentos y qué fuentes devolvió. La conversación termina escribiendo "salir" o con el botón.
Preguntas por voz: el micrófono del cuadro de chat graba un audio, Whisper (Groq) lo pasa a texto y ese
texto sigue el mismo camino que una pregunta escrita.
"""
import streamlit as st

import config as cfg
from tema import ICONOS, encabezado, titulo_lateral

AVATAR = {"assistant": "assets/prisma_icono.svg", "user": ":material/person:"}
NOMBRES_TOOLS = {
    "buscar_en_documentos": "Buscó en los documentos",
    "buscar_en_web": "Buscó en internet (Tavily)",
    "leer_articulo": "Leyó un artículo exacto",
    "analizar_mis_semanas": "Calculadora de semanas",
    "distribuir_aporte": "Calculadora de aportes",
    "estimar_pension": "Calculadora de pensión",
}
VOZ = ":material/mic: Pregunta por voz, pasada a texto con Whisper"
PALABRAS_SALIDA = {"salir", "terminar", "adiós", "adios", "exit", "quit"}
SUGERENCIAS = [
    "¿Qué es el régimen de transición?",
    "¿Cuántas semanas necesita una mujer antes y después de la reforma?",
    "Soy hombre, tengo 52 años y 870 semanas. ¿Quedo en transición?",
    "¿Las mujeres con hijos necesitan menos semanas?",
    "Gano 5 millones al mes. ¿A dónde va mi aporte con la reforma?",
    "¿Colpensiones pidió aplazar la reforma?",
]


@st.cache_resource(show_spinner="Preparando la base de conocimiento (solo la primera vez, tarda un par de minutos)...")
def cargar_asistente():
    from asistente import inicializar
    return inicializar()


def mostrar_traza(traza: list):
    """Qué tool se llamó, con qué argumentos y qué fuentes devolvió."""
    if not traza:
        st.caption("Respondió sin usar herramientas.")
        return
    with st.expander(f"Cómo llegó a esta respuesta · {len(traza)} herramienta(s)", icon=":material/route:"):
        for i, paso in enumerate(traza, 1):
            extra = " · forzada por la regla \"documentos primero\"" if paso.get("forzada") else ""
            extra += f" · {paso['nota']}" if paso.get("nota") else ""
            st.markdown(f"**{i}. {NOMBRES_TOOLS.get(paso['tool'], paso['tool'])}** · `{paso['tool']}`{extra}")
            st.code(", ".join(f"{k}={v!r}" for k, v in paso["argumentos"].items()), language="python")
            if paso["fuentes"]:
                st.markdown("\n".join(f"- {f}" for f in dict.fromkeys(paso["fuentes"])))
            if paso.get("error"):
                st.caption(f"La herramienta reportó un error: {paso['error']}")


def texto_chat(texto: str) -> str:
    """Streamlit lee "$...$" como fórmula matemática: se escapan los signos de peso."""
    return texto.replace("$", r"\$")


def terminar_conversacion():
    st.session_state.chat = []
    st.toast("Conversación terminada. Puedes empezar otra cuando quieras.")


def elegir_sugerencia():
    st.session_state.pendiente = st.session_state.sugerencia
    st.session_state.sugerencia = None


if "chat" not in st.session_state:
    st.session_state.chat = []

encabezado("Pregúntale a Prisma",
           "Escribe o graba con el micrófono tu pregunta sobre pensiones y la reforma. "
           "Escribe o di <b>salir</b> para terminar.",
           eyebrow="Asistente")

# En la barra lateral: cómo responde y el botón para terminar
titulo_lateral("Cómo responde")
st.sidebar.markdown(
    "<div class='pasos-lado'>"
    f"<div>{ICONOS['doc']}<span><b>Busca primero en la ley:</b> las 4 normas en PDF.</span></div>"
    f"<div>{ICONOS['lupa']}<span><b>Si no está, te lo dice</b> y busca en internet, marcado como externo.</span></div>"
    f"<div>{ICONOS['ok']}<span><b>Cita sus fuentes:</b> artículo, página y enlaces.</span></div>"
    "</div>", unsafe_allow_html=True)
if st.session_state.chat:
    st.sidebar.button("Terminar conversación", icon=":material/close:", on_click=terminar_conversacion,
                      width="stretch")

faltan_claves = [k for k in ("GROQ_API_KEY", "TAVILY_API_KEY") if not cfg.leer_clave(k)]
if faltan_claves:
    st.warning("Para usar el chat falta configurar: " + ", ".join(faltan_claves) +
               ". Agrégalas al archivo `.env` (local) o a los *Secrets* de Streamlit Cloud.")

sugerencias = st.empty()
if not st.session_state.chat:
    sugerencias.pills("Prueba con", SUGERENCIAS, key="sugerencia", on_change=elegir_sugerencia)

conversacion = st.container()
with conversacion:
    for msg in st.session_state.chat:
        with st.chat_message(msg["rol"], avatar=AVATAR[msg["rol"]]):
            st.markdown(texto_chat(msg["texto"]))
            if msg.get("voz"):
                st.caption(VOZ)
            if msg["rol"] == "assistant":
                mostrar_traza(msg["traza"])

entrada = st.chat_input("Escribe tu pregunta o toca el micrófono...", accept_audio=True,
                        disabled=bool(faltan_claves))
pregunta, por_voz = None, False
if entrada:
    pregunta = entrada.text
    if entrada.audio:  # pregunta por voz: se pasa a texto y sigue igual que una escrita
        from asistente import transcribir
        with st.spinner("Pasando tu audio a texto..."):
            try:
                hablado = transcribir(entrada.audio.getvalue())
            except Exception as e:
                hablado = ""
                print(f"[ERROR audio] {e}")
        if hablado:
            pregunta, por_voz = f"{pregunta} {hablado}".strip(), True
        elif not pregunta:
            st.toast("No pude entender el audio. Intenta de nuevo, más cerca del micrófono, o escribe tu pregunta.",
                     icon=":material/mic_off:")
pregunta = pregunta or st.session_state.pop("pendiente", None)

if pregunta and pregunta.strip().lower().strip(".,;:!¡¿? ") in PALABRAS_SALIDA:
    terminar_conversacion()
    st.rerun()
elif pregunta and not faltan_claves:
    sugerencias.empty()
    with conversacion:
        with st.chat_message("user", avatar=AVATAR["user"]):
            st.markdown(texto_chat(pregunta))
            if por_voz:
                st.caption(VOZ)
        with st.chat_message("assistant", avatar=AVATAR["assistant"]):
            llm = cargar_asistente()
            from asistente import responder
            historial = [(m["rol"], m["texto"]) for m in st.session_state.chat]
            with st.spinner("Consultando los documentos..."):
                try:
                    respuesta, traza = responder(pregunta, llm, historial)
                except Exception as e:
                    respuesta, traza = (f"Tuve un problema al responder (`{type(e).__name__}`). "
                                        "Espera un momento e inténtalo de nuevo."), []
                    print(f"[ERROR] {e}")
            st.markdown(texto_chat(respuesta))
            mostrar_traza(traza)
    st.session_state.chat += [{"rol": "user", "texto": pregunta, "traza": [], "voz": por_voz},
                              {"rol": "assistant", "texto": respuesta, "traza": traza}]
    st.rerun()  # para que aparezca el botón "Terminar conversación" en la barra lateral
if not st.session_state.chat:
    st.caption("La primera respuesta tarda un poco más mientras se carga la base de conocimiento.")
