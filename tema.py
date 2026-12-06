"""Estilo de la app (modo oscuro): colores, íconos, CSS y formato de pesos y fechas.

Cada color significa lo mismo en toda la app: azul = Colpensiones, naranja = fondo privado,
verde azulado = semanas; verde, ámbar y rojo = bien, atención y mal (siempre con ícono y texto).
"""
import html

import streamlit as st

C = {
    "fondo": "#0e0f13", "superficie": "#16171c", "tinta": "#f2f1ec", "tinta2": "#b9b7af",
    "suave": "#8b897f", "rejilla": "#26272e", "borde": "rgba(255,255,255,0.08)",
    "colpensiones": "#3d8be8", "fondo_privado": "#e8702f", "semanas": "#22b3a6",
    "bien": "#3fbf7f", "atencion": "#e0a63a", "mal": "#ef6461",
}

# Íconos de línea (SVG): no dependen de ninguna fuente externa.
_SVG = ("<svg viewBox='0 0 24 24' width='22' height='22' fill='none' stroke='currentColor' stroke-width='2' "
        "stroke-linecap='round' stroke-linejoin='round' aria-hidden='true'>{}</svg>")
ICONOS = {
    "ok": _SVG.format("<path d='M20 6 9 17l-5-5'/>"),
    "alerta": _SVG.format("<path d='M12 9v4M12 17h.01'/><path d='M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z'/>"),
    "no": _SVG.format("<path d='M18 6 6 18M6 6l12 12'/>"),
    "reloj": _SVG.format("<circle cx='12' cy='12' r='9'/><path d='M12 7v5l3 2'/>"),
    "doc": _SVG.format("<path d='M14 3H6a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V9z'/><path d='M14 3v6h6M8 13h8M8 17h5'/>"),
    "persona": _SVG.format("<circle cx='12' cy='7' r='4'/><path d='M5 21a7 7 0 0 1 14 0'/>"),
    "nino": _SVG.format("<circle cx='12' cy='6' r='3'/><path d='M8 21v-6l-2-3 3-2h6l3 2-2 3v6M10 21v-4h4v4'/>"),
    "subir": _SVG.format("<path d='M3 17l6-6 4 4 8-8'/><path d='M14 7h7v7'/>"),
    "moneda": _SVG.format("<circle cx='12' cy='12' r='9'/><path d='M15 9.5c-.5-1-1.6-1.5-3-1.5-1.7 0-3 .9-3 2s1.3 1.7 3 2 3 .9 3 2-1.3 2-3 2c-1.4 0-2.5-.5-3-1.5M12 6v2M12 16v2'/>"),
    "escudo": _SVG.format("<path d='M12 3 4 6v6c0 5 3.5 8 8 9 4.5-1 8-4 8-9V6z'/><path d='m9 12 2 2 4-4'/>"),
    "casa": _SVG.format("<path d='M3 11 12 4l9 7'/><path d='M5 10v10h14V10'/><path d='M10 20v-6h4v6'/>"),
    "candado": _SVG.format("<rect x='4' y='11' width='16' height='10' rx='2'/><path d='M8 11V7a4 4 0 0 1 8 0v4'/>"),
    "lupa": _SVG.format("<circle cx='11' cy='11' r='7'/><path d='m20 20-3.5-3.5'/>"),
    "flecha": _SVG.format("<path d='M5 12h14M13 6l6 6-6 6'/>"),
    "pausa": _SVG.format("<rect x='6' y='4' width='4' height='16' rx='1'/><rect x='14' y='4' width='4' height='16' rx='1'/>"),
    "calendario": _SVG.format("<rect x='3' y='5' width='18' height='16' rx='2'/><path d='M16 3v4M8 3v4M3 10h18'/>"),
}


# ---------------------------------------------------------------------------
# CSS de la página (lo de adentro de las tarjetas del resumen está en resumen.py)
# ---------------------------------------------------------------------------
def css_global():
    st.markdown(f"""<style>
.block-container {{padding-top:2.4rem; padding-bottom:3rem; max-width:1100px;}}
/* Streamlit les pone su propio tamaño a los párrafos: estas clases lo reemplazan */
[data-testid='stMarkdownContainer'] p.fuente {{font-size:12px !important; line-height:1.45;}}
h1, h2, h3 {{letter-spacing:-0.02em;}}
iframe {{border:0;}}
div[class*="st-key-tarjeta"] {{background:{C['superficie']}; border-radius:16px !important;
    border-color:{C['borde']} !important;}}

/* encabezado de cada página: corto, para que el contenido sea el protagonista */
.enc {{margin:0 0 1rem 0;}}
.enc .eyebrow {{font-size:12px; font-weight:700; letter-spacing:.12em; text-transform:uppercase; color:{C['suave']};
               margin-bottom:6px;}}
.enc h1 {{font-size:32px; font-weight:850; line-height:1.1; margin:0; padding:0; color:{C['tinta']};
          letter-spacing:-0.035em;}}
.enc p {{color:{C['tinta2']}; font-size:15.5px; margin:8px 0 0 0;}}
.fuente {{font-size:12px; color:{C['suave']}; margin:6px 0 0 0;}}
.fuente a {{color:{C['tinta2']};}}
.externa {{display:inline-block; font-size:11px; font-weight:700; letter-spacing:.05em; text-transform:uppercase;
           color:{C['atencion']}; border:1px solid color-mix(in srgb, {C['atencion']} 45%, transparent);
           border-radius:6px; padding:1px 6px; margin-right:6px;}}

/* barra lateral: título pequeño encima de los controles */
.lado {{font-size:11.5px; font-weight:750; letter-spacing:.12em; text-transform:uppercase; color:{C['suave']};
        margin:.2rem 0 -.2rem 0;}}
.lado-nota {{font-size:12.5px; color:{C['tinta2']}; line-height:1.45;}}
.lado-nota b {{color:{C['tinta']};}}

/* pasos cortos con ícono, en la barra lateral (cómo responde Prisma) */
.pasos-lado {{display:flex; flex-direction:column; gap:10px; margin:.35rem 0 .4rem;}}
.pasos-lado div {{display:flex; gap:10px; align-items:flex-start; font-size:13px; color:{C['tinta2']}; line-height:1.4;}}
.pasos-lado svg {{flex:none; width:18px; height:18px; color:{C['tinta']}; margin-top:1px;}}
.pasos-lado b {{color:{C['tinta']};}}

/* Antes y después: tabla de tres momentos */
.sec {{font-size:12px; font-weight:750; letter-spacing:.12em; text-transform:uppercase; color:{C['suave']};
       margin:2.2rem 0 .8rem 0;}}
.comparar {{width:100%; border-collapse:collapse; font-size:14.5px; color:{C['tinta2']}; margin-top:.4rem;}}
.comparar th, .comparar td {{text-align:left; vertical-align:top; padding:12px 14px; border:0;
    border-bottom:1px solid {C['rejilla']};}}
.comparar th {{color:{C['tinta']}; font-size:15px; font-weight:750;}}
.comparar th small {{display:block; font-size:12px; font-weight:500; color:{C['suave']}; margin-top:2px;}}
.comparar td:first-child {{color:{C['tinta']}; font-weight:650; white-space:nowrap;}}
.comparar .nuevo {{background:{C['superficie']}; color:{C['tinta']};}}

/* Antes y después: línea de tiempo vertical */
.linea {{position:relative; margin-left:6px; padding-left:26px; border-left:2px solid {C['rejilla']};}}
.hito {{position:relative; padding:0 0 22px 0;}}
.hito::before {{content:''; position:absolute; left:-33px; top:4px; width:12px; height:12px; border-radius:50%;
    background:{C['fondo']}; border:2px solid {C['tinta2']};}}
.hito.futuro::before {{background:{C['tinta']}; border-color:{C['tinta']};}}
.hito .f {{font-size:12.5px; font-weight:700; color:{C['suave']}; letter-spacing:.02em;}}
.hito .t {{font-size:16px; font-weight:750; color:{C['tinta']}; margin:2px 0 3px;}}
.hito .x {{font-size:14px; color:{C['tinta2']}; line-height:1.5; max-width:680px;}}

/* glosario */
.glosario {{display:grid; grid-template-columns:repeat(auto-fit, minmax(250px, 1fr)); gap:14px 26px; padding:4px 2px;}}
.glosario div {{font-size:14px; color:{C['tinta2']}; line-height:1.45;}}
.glosario b {{display:block; color:{C['tinta']}; font-size:14.5px;}}
</style>""", unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Piezas
# ---------------------------------------------------------------------------
def esc(x) -> str:
    return html.escape(str(x)) if x is not None else ""


def encabezado(titulo: str, descripcion: str | None = None, eyebrow: str | None = None):
    st.markdown("<div class='enc'>" + (f"<div class='eyebrow'>{esc(eyebrow)}</div>" if eyebrow else "")
                + f"<h1>{esc(titulo)}</h1>" + (f"<p>{descripcion}</p>" if descripcion else "") + "</div>",
                unsafe_allow_html=True)


def titulo_lateral(texto: str):
    """Título pequeño en la barra lateral (p. ej. "Tus datos")."""
    st.sidebar.markdown(f"<div class='lado'>{esc(texto)}</div>", unsafe_allow_html=True)


def tarjeta(clave: str):
    """Contenedor con borde (el CSS lo reconoce por la clave)."""
    return st.container(border=True, key=f"tarjeta_{clave}")


def fuente(texto: str):
    st.markdown(f"<p class='fuente'>{texto}</p>", unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Formato colombiano
# ---------------------------------------------------------------------------
MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]


def miles(n: float) -> str:
    """1250 -> '1.250'"""
    return f"{n:,.0f}".replace(",", ".")


def porcentaje(x: float) -> str:
    """1.5 -> '1,5 %', 2.0 -> '2 %'"""
    return f"{x:.1f}".replace(".", ",").removesuffix(",0") + " %"


def mes_anio(fecha) -> str:
    """date(2032, 9, 2) -> 'sep 2032'"""
    return f"{MESES[fecha.month - 1]} {fecha.year}" if fecha else "—"


def millones(valor: float) -> str:
    """72768346 -> '$72,8 M'; valores pequeños con formato normal."""
    if abs(valor) >= 1_000_000:
        return "$" + f"{valor / 1_000_000:,.1f}".replace(",", "§").replace(".", ",").replace("§", ".") + " M"
    return "$" + miles(valor)
