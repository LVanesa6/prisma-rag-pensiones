"""Configuración central del proyecto Prisma.

Todo valor que pueda cambiar (rutas, modelos, cifras legales) vive aquí,
para no tener "números mágicos" regados por el código.
"""
import os
from datetime import date
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

# ---------------------------------------------------------------------------
# Claves: primero se buscan en .env (local); en Streamlit Cloud llegan como
# "secrets", que Streamlit también expone como variables de entorno.
# ---------------------------------------------------------------------------
def leer_clave(nombre: str) -> str | None:
    valor = os.getenv(nombre)
    if valor:
        return valor
    try:  # solo existe cuando se ejecuta dentro de Streamlit
        import streamlit as st
        return st.secrets.get(nombre)
    except Exception:
        return None


# ---------------------------------------------------------------------------
# Rutas
# ---------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent
DOCS_DIR = BASE_DIR / "docs"
PERSIST_DIR = BASE_DIR / "chroma_pensiones"
COLLECTION_NAME = "normativa_pensional"

# Nombre "bonito" de cada PDF, que es el que se muestra en las citas.
DOCUMENTOS = {
    "ley_100_de_1993.pdf": "Ley 100 de 1993",
    "ley_797_de_2003.pdf": "Ley 797 de 2003",
    "ley_2381_de_2024_reforma_pensional.pdf": "Ley 2381 de 2024 (reforma pensional)",
    "sentencia_C-264_de_2026.pdf": "Sentencia C-264 de 2026",
}

# ---------------------------------------------------------------------------
# Chunking: un artículo tiene entre 600 y 2.500 caracteres; con 1.200 casi todos quedan en 1 o 2 chunks
# ---------------------------------------------------------------------------
CHUNK_SIZE = 1200
CHUNK_OVERLAP = 200
# Fragmentos por búsqueda. El plan gratis de Groq rechaza peticiones de más de 8.000 tokens y en
# la batería las preguntas que cruzan 3 leyes (3 búsquedas x 5 fragmentos) se pasaron. Con 4 (o 3
# cuando se busca dentro de una sola ley) caben, y el asistente igual encuentra el artículo.
TOP_K = 4
TOP_K_POR_DOCUMENTO = 3
# Tope del contexto que se le manda al LLM (≈ 5.000 tokens + las tools). Si se pasa, asistente.py
# acorta los textos de las tools más viejas.
LIMITE_CARACTERES_CONTEXTO = 20_000
# e5 da similitudes "comprimidas" (todo sale entre 0,75 y 0,92). En pruebas, las preguntas
# fuera del tema quedaron por debajo de 0,84 y las del tema por encima de 0,85.
UMBRAL_SIMILITUD = 0.84

# ---------------------------------------------------------------------------
# Modelos
# ---------------------------------------------------------------------------
# e5-small multilingüe: liviano (~470 MB), entiende español y admite textos
# de hasta 512 tokens, suficiente para un chunk de 1200 caracteres.
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "intfloat/multilingual-e5-small")
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
# Esfuerzo de razonamiento de gpt-oss. En pruebas, "low" respondió mal una pregunta que
# necesitaba leer varios fragmentos; "medium" acertó y tardó casi lo mismo (~3 s).
# "low" gasta menos tokens (el plan gratis de Groq permite 8.000 tokens por minuto).
GROQ_REASONING_EFFORT = os.getenv("GROQ_REASONING_EFFORT", "medium")
MAX_PASOS_AGENTE = 6  # máximo de rondas LLM -> tool -> LLM por pregunta
# Búsquedas en los PDFs por pregunta. En la batería el modelo a veces repetía casi la misma búsqueda hasta
# gastar todas las rondas sin ir a la web: desde la 4.a se le pide responder o usar buscar_en_web.
MAX_BUSQUEDAS_DOCUMENTOS = 3
# Preguntas por voz: Whisper en Groq (misma GROQ_API_KEY). Su límite es aparte del de tokens del LLM.
GROQ_MODELO_AUDIO = os.getenv("GROQ_MODELO_AUDIO", "whisper-large-v3-turbo")

# ---------------------------------------------------------------------------
# Cifras legales usadas por las calculadoras
# ---------------------------------------------------------------------------
SMMLV = 1_750_905                    # Decreto 1469 de 2025 / Decreto 159 de 2026
ANIO_SMMLV = 2026
FECHA_VIGENCIA_REFORMA = date(2027, 4, 1)   # Sentencia C-264 de 2026, resolutivo 4
SEMANAS_POR_ANIO = 365.25 / 7        # ≈ 52,18 semanas en un año
EDAD_PENSION = {"F": 57, "M": 62}    # Ley 797 art. 9 y Ley 2381 art. 32
SEMANAS_TRANSICION = {"F": 750, "M": 900}  # Ley 2381 art. 75
UMBRAL_PRIMA_MEDIA_SMMLV = 2.3       # Ley 2381 art. 19
TOPE_IBC_SMMLV = 25
TASA_COTIZACION = 0.16               # Ley 797 art. 7 y Ley 2381 art. 20

# Beneficio por hijos (Ley 2381 art. 36): 50 semanas menos por hijo, máximo 3 hijos, sin bajar de 850.
# La Corte devolvió el artículo a la Cámara (Sentencia C-264 de 2026, resolutivo segundo). Según la
# prensa, la Cámara lo votó de nuevo sin cambios el 28 de octubre de 2026 y falta que la Corte revise
# ese trámite: por eso las calculadoras lo muestran como "pendiente" y no lo suman a la fecha principal.
SEMANAS_POR_HIJO = 50
MAX_HIJOS_BENEFICIO = 3
MINIMO_SEMANAS_CON_HIJOS = 850
