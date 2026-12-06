"""Ingesta: PDFs -> páginas -> chunks -> embeddings -> ChromaDB (persistente).

Se ejecuta una sola vez:   python ingesta.py
Para reconstruir la base:  python ingesta.py --reindex

Las demás partes del proyecto solo llaman a `obtener_vector_store()`, que
reutiliza la base guardada en disco si ya existe.
"""
import re
import shutil
import sys

from langchain_chroma import Chroma
from langchain_community.document_loaders import PyPDFLoader
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

import config as cfg

# Encabezados que Función Pública repite en cada página; solo meten ruido.
RUIDO = [
    re.compile(r"Departamento Administrativo de la Función Pública\s*"),
    re.compile(r"^.*EVA - Gestor Normativo\s*$", re.MULTILINE),
    re.compile(r"Los datos publicados tienen propósitos exclusivamente informativos.*?contenidos\.", re.DOTALL),
]


def limpiar(texto: str) -> str:
    for patron in RUIDO:
        texto = patron.sub("", texto)
    texto = texto.replace("ﬁ", "fi").replace("ﬂ", "fl")  # ligaduras tipográficas del PDF
    return re.sub(r"[ \t]+", " ", texto).strip()


def cargar_pdfs():
    """Carga cada PDF página por página y deja metadatos limpios."""
    paginas = []
    for archivo, nombre in cfg.DOCUMENTOS.items():
        ruta = cfg.DOCS_DIR / archivo
        if not ruta.exists():
            sys.exit(f"[ERROR] Falta el documento {ruta}")
        docs = PyPDFLoader(str(ruta)).load()
        for d in docs:
            d.page_content = limpiar(d.page_content)
            d.metadata = {
                "documento": nombre,
                "archivo": archivo,
                "pagina": d.metadata.get("page", 0) + 1,  # PyPDF cuenta desde 0
            }
        paginas.extend(d for d in docs if d.page_content)
        print(f"  {nombre}: {len(docs)} páginas")
    print(f"Total: {len(paginas)} páginas\n")
    return paginas


def dividir_en_chunks(paginas):
    # Primero intenta cortar donde empieza un artículo, para que cada chunk
    # tenga un artículo (o una parte grande de él) con su número.
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=cfg.CHUNK_SIZE,
        chunk_overlap=cfg.CHUNK_OVERLAP,
        separators=["\nARTÍCULO", "\nArtículo", "\n\n", "\n", ". ", " "],
        keep_separator="start",
    )
    chunks = splitter.split_documents(paginas)
    print(f"{len(paginas)} páginas -> {len(chunks)} chunks "
          f"(size={cfg.CHUNK_SIZE}, overlap={cfg.CHUNK_OVERLAP})\n")
    return chunks


def cargar_embeddings():
    # Los modelos e5 esperan el prefijo "query: " en las preguntas y
    # "passage: " en los textos guardados; así recuperan mejor.
    return HuggingFaceEmbeddings(
        model_name=cfg.EMBEDDING_MODEL,
        model_kwargs={"device": "cpu"},
        encode_kwargs={"normalize_embeddings": True, "prompt": "passage: "},
        query_encode_kwargs={"normalize_embeddings": True, "prompt": "query: "},
    )


def obtener_vector_store(reindex: bool = False, embeddings=None):
    """Devuelve la base vectorial; la construye solo si no existe."""
    embeddings = embeddings or cargar_embeddings()

    if cfg.PERSIST_DIR.exists() and not reindex:
        vs = Chroma(
            collection_name=cfg.COLLECTION_NAME,
            embedding_function=embeddings,
            persist_directory=str(cfg.PERSIST_DIR),
        )
        if vs._collection.count() > 0:
            return vs

    if cfg.PERSIST_DIR.exists():
        shutil.rmtree(cfg.PERSIST_DIR)

    print("Construyendo la base vectorial...")
    chunks = dividir_en_chunks(cargar_pdfs())
    vs = Chroma.from_documents(
        documents=chunks,
        embedding=embeddings,
        collection_name=cfg.COLLECTION_NAME,
        persist_directory=str(cfg.PERSIST_DIR),
        collection_metadata={"hnsw:space": "cosine"},
    )
    print(f"[OK] {vs._collection.count()} chunks guardados en {cfg.PERSIST_DIR}")
    return vs


if __name__ == "__main__":
    obtener_vector_store(reindex="--reindex" in sys.argv)
