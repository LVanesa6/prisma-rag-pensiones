"""Prisma: pensiones y reforma pensional en Colombia (interfaz web con Streamlit).

    streamlit run app.py

Tres páginas (carpeta vistas/), en el menú de la barra de la izquierda:
  Pregúntale a Prisma -> chat con el asistente RAG (tools + traza): lo que pide el taller
  Mi pensión          -> tus datos (en la barra) y un resumen en tarjetas que pasan solas (resumen.py)
  Antes y después     -> cómo cambiaron las reglas, una línea de tiempo y un glosario
El estilo está en tema.py.
"""
import streamlit as st

from tema import css_global

st.set_page_config(page_title="Prisma · Pensiones y reforma", page_icon="assets/favicon.svg", layout="wide",
                   initial_sidebar_state="expanded")
st.logo("assets/prisma_logo.svg", icon_image="assets/prisma_icono.svg", size="large")
css_global()

pagina = st.navigation([
    st.Page("vistas/chat.py", title="Pregúntale a Prisma", icon=":material/forum:", default=True),
    st.Page("vistas/mi_pension.py", title="Mi pensión", icon=":material/person:"),
    st.Page("vistas/historia.py", title="Antes y después", icon=":material/timeline:"),
], position="sidebar")
pagina.run()
