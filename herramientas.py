"""Tools que el LLM puede llamar. Él decide cuál usar en cada pregunta.

Cada tool devuelve un diccionario. La clave "fuentes" (si existe) es la que
se muestra en la traza y en las citas.
"""
import re
from datetime import date, timedelta

from langchain_core.tools import tool
from pypdf import PdfReader

import calculos
import config as cfg
from ingesta import limpiar

_vector_store = None  # se inyecta desde asistente.py al arrancar
_textos = {}          # texto completo de cada PDF, para leer_articulo (se carga una vez)


def configurar(vector_store):
    global _vector_store
    _vector_store = vector_store


def _resolver_documento(documento: str | None) -> str | None:
    """Convierte un nombre aproximado ("ley 2381", "C-264"...) en el nombre oficial."""
    if not documento:
        return None
    buscado = documento.lower().split("(")[0].strip()
    for nombre in cfg.DOCUMENTOS.values():
        if buscado in nombre.lower():
            return nombre
    return None


# ---------------------------------------------------------------------------
# 1. Búsqueda en los PDFs (obligatoria)
# ---------------------------------------------------------------------------
@tool
def buscar_en_documentos(consulta: str, documento: str | None = None) -> dict:
    """Busca en la colección de PDFs sobre pensiones en Colombia (Ley 100 de 1993,
    Ley 797 de 2003, Ley 2381 de 2024 y Sentencia C-264 de 2026).
    SIEMPRE se usa primero, antes que cualquier otra fuente.

    Args:
        consulta: lo que se quiere encontrar, en español.
        documento: opcional, para buscar solo en uno de: "Ley 100 de 1993",
            "Ley 797 de 2003", "Ley 2381 de 2024 (reforma pensional)",
            "Sentencia C-264 de 2026".
    """
    nombre = _resolver_documento(documento)
    filtro = {"documento": nombre} if nombre else None
    aviso = None
    if documento and not nombre:
        aviso = f"No reconocí el documento '{documento}'; busqué en toda la colección."

    k = cfg.TOP_K_POR_DOCUMENTO if filtro else cfg.TOP_K  # dentro de una sola ley bastan menos
    resultados = _vector_store.similarity_search_with_score(consulta, k=k, filter=filtro)
    fragmentos = [
        {
            "documento": d.metadata["documento"],
            "pagina": d.metadata["pagina"],
            "similitud": round(1 - distancia, 3),  # distancia coseno -> similitud
            "texto": d.page_content,
        }
        for d, distancia in resultados
    ]
    resultado = {
        "fragmentos": fragmentos,
        "fuentes": [f"{f['documento']}, pág. {f['pagina']}" for f in fragmentos],
    }
    if aviso:
        resultado["aviso"] = aviso
    # Aviso para el LLM. El 0,84 salió de probar preguntas del tema (0,85-0,91) y de otros temas (0,77-0,83).
    if fragmentos and fragmentos[0]["similitud"] < cfg.UMBRAL_SIMILITUD:
        resultado["aviso_relevancia"] = ("Similitud baja: es probable que la respuesta no esté en los "
                                         "documentos. Revisa el contenido antes de usarlo.")
    return resultado


# ---------------------------------------------------------------------------
# Tool propia: leer un artículo exacto (la búsqueda semántica falla con números)
# ---------------------------------------------------------------------------
def _cargar_texto(nombre: str) -> tuple[str, list[tuple[int, int]]]:
    """Devuelve el texto completo del PDF y una lista (posición_inicial, página)."""
    if nombre not in _textos:
        archivo = next(a for a, n in cfg.DOCUMENTOS.items() if n == nombre)
        partes, marcas, posicion = [], [], 0
        for i, pagina in enumerate(PdfReader(cfg.DOCS_DIR / archivo).pages, 1):
            texto = limpiar(pagina.extract_text() or "") + "\n"
            # La tabla de semanas del art. 32 de la Ley 2381 sale pegada del PDF ("20251275 20311125"):
            # se separa en "2025: 1275 semanas" para que el modelo la lea bien.
            texto = re.sub(r"\b(20[23]\d)(1[0-3]\d\d)\b", r" \1: \2 semanas;", texto)
            marcas.append((posicion, i))
            partes.append(texto)
            posicion += len(texto)
        _textos[nombre] = ("".join(partes), marcas)
    return _textos[nombre]


def _pagina_en(marcas, posicion: int) -> int:
    pagina = 1
    for inicio, num in marcas:
        if inicio > posicion:
            break
        pagina = num
    return pagina


def _paginas(marcas, desde: int, hasta: int) -> str:
    """Rango de páginas como texto: "29" o "17-18"."""
    ini, fin = _pagina_en(marcas, desde), _pagina_en(marcas, hasta)
    return str(ini) if ini == fin else f"{ini}-{fin}"


# El encabezado de un artículo empieza una línea y lleva punto, dos puntos o guion:
# "ARTÍCULO 75." / "Artículo 9°." (así no confunde una referencia como "artículo 33 de la presente ley").
ENCABEZADO = r"(?im)^\s*ART[IÍ]CULO\s+{}\s*[°º]?\s*[.:\-–]"


@tool
def leer_articulo(numero: int, documento: str = "Ley 2381 de 2024") -> dict:
    """Lee el texto exacto de un artículo de una ley. Úsala cuando la pregunta nombra
    un artículo concreto (por ejemplo "artículo 36 de la Ley 2381" o "art. 33 de la Ley 100").

    Args:
        numero: número del artículo, por ejemplo 75.
        documento: "Ley 100 de 1993", "Ley 797 de 2003" o "Ley 2381 de 2024".
    """
    nombre = _resolver_documento(documento)
    if not nombre or nombre.startswith("Sentencia"):
        return {"error": "Indica una ley: Ley 100 de 1993, Ley 797 de 2003 o Ley 2381 de 2024.", "fuentes": []}

    texto, marcas = _cargar_texto(nombre)
    # El artículo termina donde empieza el siguiente número (las leyes que modifican a otras
    # citan artículos ajenos en medio, por eso no sirve cortar en "cualquier ARTÍCULO").
    inicio = re.compile(ENCABEZADO.format(numero))
    siguiente = re.compile(ENCABEZADO.format(numero + 1))
    encontrados = []
    for m in inicio.finditer(texto):
        fin = siguiente.search(texto, m.end())
        bruto = texto[m.start(): fin.start() if fin else m.start() + 3500].strip()
        cuerpo = bruto[:3500] + (" [...]" if len(bruto) > 3500 else "")  # límite para no gastar tokens
        encontrados.append({"documento": nombre, "paginas": _paginas(marcas, m.start(), m.start() + len(cuerpo)),
                            "texto": cuerpo})
        if len(encontrados) == 2:  # a veces una ley cita el texto de otra
            break

    if not encontrados:
        return {"error": f"No encontré el artículo {numero} en {nombre}.", "fuentes": []}
    return {"articulos": encontrados,
            "fuentes": [f"{a['documento']}, art. {numero}, pág. {a['paginas']}" for a in encontrados]}


# ---------------------------------------------------------------------------
# 2. Búsqueda web con Tavily (obligatoria)
# ---------------------------------------------------------------------------
@tool
def buscar_en_web(consulta: str) -> dict:
    """Busca en internet con Tavily. Úsala SOLO después de buscar_en_documentos y
    solo si la respuesta no estaba en los PDFs (por ejemplo: noticias recientes,
    salario mínimo de un año, estado de un trámite en el Congreso).

    Args:
        consulta: búsqueda en español, idealmente con "Colombia" y el año.
    """
    from langchain_tavily import TavilySearch

    buscador = TavilySearch(max_results=4, tavily_api_key=cfg.leer_clave("TAVILY_API_KEY"))
    respuesta = buscador.invoke({"query": consulta})
    if "error" in respuesta:
        return {"error": str(respuesta["error"]), "fuentes": []}
    resultados = [
        {"titulo": r.get("title"), "url": r.get("url"), "contenido": (r.get("content") or "")[:800]}
        for r in respuesta.get("results", [])
    ]
    return {"resultados": resultados, "fuentes": [r["url"] for r in resultados]}


# ---------------------------------------------------------------------------
# 3. Tools propias del dominio (calculadoras)
#
# Cada calculadora devuelve, además de sus cifras, los "fundamentos": el pedazo
# del artículo de la ley en que se basa, leído del PDF y con su página real.
# Así el asistente puede citar documento + artículo + página también aquí.
# ---------------------------------------------------------------------------
LEY_797 = cfg.DOCUMENTOS["ley_797_de_2003.pdf"]
LEY_2381 = cfg.DOCUMENTOS["ley_2381_de_2024_reforma_pensional.pdf"]


def _fundamento(numero: int, documento: str, frase: str, largo: int = 450) -> dict | None:
    """Extracto del artículo `numero` que empieza en la línea donde aparece `frase`."""
    texto, marcas = _cargar_texto(documento)
    m = re.compile(ENCABEZADO.format(numero)).search(texto)
    if not m:
        return None
    fin = re.compile(ENCABEZADO.format(numero + 1)).search(texto, m.end())
    fin = fin.start() if fin else len(texto)
    pos = texto.find(frase, m.start(), fin)
    # el extracto arranca al inicio de la línea donde está la frase (o en el encabezado si no la halla)
    desde = max(m.start(), texto.rfind("\n", m.start(), pos) + 1) if pos > m.start() else m.start()
    hasta = min(desde + largo, fin)
    extracto = " ".join(texto[desde:hasta].split())  # quita los saltos de línea del PDF
    return {"documento": documento, "articulo": numero, "paginas": _paginas(marcas, desde, hasta),
            "extracto": extracto + ("..." if hasta < fin else "")}


def _con_fundamentos(datos: dict, *articulos) -> dict:
    """Agrega los extractos de ley al resultado de una calculadora y arma sus fuentes."""
    fundamentos = [f for f in (_fundamento(*a) for a in articulos) if f]
    datos["fundamentos"] = fundamentos
    datos["fuentes"] = [f"{f['documento']}, art. {f['articulo']}, pág. {f['paginas']}" for f in fundamentos]
    return datos


@tool
def analizar_mis_semanas(sexo: str, semanas_cotizadas: float, edad: float,
                         cotiza_actualmente: bool = True, hijos: int = 0) -> dict:
    """Calcula si la persona queda en el régimen de transición (750 semanas mujeres /
    900 hombres al 1 de abril de 2027), cuántas semanas le faltan para pensionarse,
    cuánto tiempo es eso y en qué fecha aproximada podría pensionarse. Para mujeres
    con hijos muestra además el beneficio del art. 36 (50 semanas menos por hijo).

    Args:
        sexo: "F" para mujer o "M" para hombre.
        semanas_cotizadas: semanas cotizadas hasta hoy.
        edad: edad actual en años.
        cotiza_actualmente: si hoy está cotizando (True) o no (False).
        hijos: solo mujeres; hijos nacidos vivos o adoptivos (0 si no se sabe).
    """
    hoy = date.today()
    nacimiento = hoy - timedelta(days=round(edad * 365.25))  # fecha aproximada a partir de la edad
    datos = calculos.analizar_semanas(sexo, semanas_cotizadas, nacimiento, cotiza_actualmente, hoy, hijos)
    articulos = [(75, LEY_2381, "RÉGIMEN DE TRANSICIÓN"),   # 750 / 900 semanas
                 (32, LEY_2381, "cincuenta y siete")]        # edad y semanas para pensionarse
    if datos["pension"]["beneficio_hijos"]:
        articulos.append((36, LEY_2381, "BENEFICIO DE SEMANAS", 600))  # semanas menos por hijo
    return _con_fundamentos(datos, *articulos)


@tool
def distribuir_aporte(salario_mensual: float, independiente: bool = False) -> dict:
    """Muestra cuánto se cotiza a pensión con un salario y a dónde va la plata hoy
    y con la reforma (hasta 2,3 salarios mínimos a Colpensiones; el excedente al
    fondo privado ACCAI), más el aporte al Fondo de Solidaridad Pensional.

    Args:
        salario_mensual: salario o ingreso base de cotización en pesos.
        independiente: True si es independiente (paga el 16 % completo).
    """
    datos = calculos.distribuir_aporte(salario_mensual, independiente)
    return _con_fundamentos(datos,
                            (19, LEY_2381, "b) El Componente de Prima Media"),  # hasta 2,3 SMMLV
                            (20, LEY_2381, "La cotización al Pilar", 1000),  # 16 %, 75/25 y Solidaridad
                            (23, LEY_2381, "Trece punto dos", 300))    # 13,2 puntos a la cuenta individual


@tool
def estimar_pension(salario_promedio: float, semanas_cotizadas: float, sexo: str) -> dict:
    """Estima la mesada pensional con la fórmula de tasa de reemplazo
    (r = 65,5 - 0,5·s, más 1,5 % por cada 50 semanas extra), en el régimen
    anterior (Colpensiones) y con la reforma. En un fondo privado del régimen
    anterior la pensión depende del saldo ahorrado, no de esta fórmula.

    Args:
        salario_promedio: promedio del salario de los últimos 10 años (IBL), en pesos.
        semanas_cotizadas: semanas totales al momento de pensionarse.
        sexo: "F" o "M".
    """
    datos = calculos.estimar_pension(salario_promedio, semanas_cotizadas, sexo)
    return _con_fundamentos(datos,
                            (10, LEY_797, "fórmula siguiente", 600),   # fórmula del régimen anterior
                            (32, LEY_2381, "fórmula siguiente", 600))  # la misma fórmula en la reforma


TOOLS = [buscar_en_documentos, buscar_en_web, leer_articulo, analizar_mis_semanas, distribuir_aporte,
         estimar_pension]
TOOLS_POR_NOMBRE = {t.name: t for t in TOOLS}
