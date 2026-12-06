"""Antes y después: cómo cambiaron las reglas para pensionarse (tabla corta), cómo llegamos hasta aquí (línea
de tiempo) y un glosario plegado."""
import streamlit as st

import config as cfg
from calculos import pesos
from tema import encabezado, fuente

LA_FM = ("https://www.lafm.com.co/politica/camara-subsano-tramite-de-reforma-pensional-sin-cambios-corte-"
         "constitucional-415469")
EL_ESPECTADOR = ("https://www.elespectador.com/economia/reforma-pensional-camara-vota-los-articulos-que-devolvio-"
                 "la-corte-constitucional/")
EXTERNA = "<span class='externa'>Externa</span>"

# (dato, antes: Ley 100 de 1993, hoy: Ley 797 de 2003, desde el 1 de abril de 2027: Ley 2381 de 2024)
COMPARACION = [
    ("Cómo funciona", "Dos regímenes que compiten: eliges uno", "Igual: Colpensiones o un fondo privado",
     "Pilares que se complementan"),
    ("Edad", "55 mujeres · 60 hombres", "57 mujeres · 62 hombres", "57 mujeres · 62 hombres"),
    ("Semanas", "1.000", "1.300 (mujeres: 1.250 en 2026)", "1.300 (mujeres bajan hasta 1.000 en 2036)"),
    ("Tu aporte va", "Al régimen que elegiste", "Al régimen que elegiste",
     "Hasta 2,3 salarios mínimos a Colpensiones; el resto a un fondo privado"),
]
HITOS = [
    ("23 dic 1993", "Ley 100 de 1993", "Crea dos regímenes que compiten: prima media (hoy Colpensiones) y ahorro "
     "individual (fondos privados)."),
    ("29 ene 2003", "Ley 797 de 2003", "Sube las semanas hasta 1.300 y la edad a 57 y 62 años, y fija la fórmula "
     "de la pensión."),
    ("2023", "Sentencia C-197 de 2023", "La Corte ordena bajar las semanas de las mujeres desde 2026, hasta 1.000 "
     "en 2036."),
    ("16 jul 2024", "Ley 2381 de 2024", "Se aprueba la reforma: pilares que se complementan en vez de regímenes que "
     "compiten."),
    ("17 jun 2025", "Auto 841 de 2025", "La Corte encuentra un error en el trámite de la Cámara y la ley queda en "
     "suspenso mientras se corrige."),
    ("16 jul 2026", "Cierra la ventana de traslado", "Último día para cambiarse entre Colpensiones y un fondo "
     "privado (Ley 2381, art. 76)."),
    ("25 ago 2026", "Sentencia C-264 de 2026", "La Corte avala la ley, fija su inicio y devuelve artículos a la "
     "Cámara, entre ellos el 36 (semanas menos por hijos)."),
    ("28 oct 2026", "La Cámara vuelve a votar", f"{EXTERNA}Según la prensa, aprobó sin cambios los artículos "
     "devueltos. Falta que la Corte revise ese trámite."),
    ("1 abr 2027", "Empieza el sistema de pilares", "Con 750 semanas (mujeres) o 900 (hombres) sigues con las "
     "reglas de hoy; si no, pasas al sistema nuevo."),
]
GLOSARIO = [
    ("Semana cotizada", "7 días de aportes a pensión. Un año completo son unas 52 semanas."),
    ("SMMLV", f"Salario mínimo legal mensual vigente: {pesos(cfg.SMMLV)} en {cfg.ANIO_SMMLV}."),
    ("IBC", "Ingreso base de cotización: el salario sobre el que se calcula tu aporte."),
    ("IBL", "Ingreso base de liquidación: el promedio de tus salarios de los últimos 10 años."),
    ("Prima media", "El régimen de Colpensiones: la pensión sale de una fórmula y de un fondo común."),
    ("Ahorro individual", "El régimen de los fondos privados: la pensión depende de lo que ahorraste."),
    ("ACCAI", "El fondo privado que, con la reforma, recibe lo que pase de 2,3 salarios mínimos."),
    ("Régimen de transición", "Deja con las reglas de hoy a quien tenga 750 (mujeres) o 900 (hombres) semanas "
                              "el 1 de abril de 2027."),
    ("Fondo de Solidaridad", "Aporte extra de quienes ganan 4 salarios mínimos o más, para quienes no alcanzan "
                             "a pensionarse."),
]

encabezado("Antes y después de la reforma", "Treinta años de reglas para pensionarse en Colombia.",
           eyebrow="Antes y después")

# Tabla corta: tres momentos, cuatro datos
st.markdown(
    "<table class='comparar'><thead><tr><th></th><th>Antes<small>Ley 100 de 1993</small></th>"
    "<th>Hoy<small>Ley 797 de 2003</small></th><th class='nuevo'>Desde el 1 abr 2027<small>Ley 2381 de 2024</small>"
    "</th></tr></thead><tbody>"
    + "".join(f"<tr><td>{d}</td><td>{a}</td><td>{h}</td><td class='nuevo'>{n}</td></tr>" for d, a, h, n in COMPARACION)
    + "</tbody></table>", unsafe_allow_html=True)
fuente("Ley 100 de 1993, arts. 12 y 33 (págs. 3 y 8); Ley 797 de 2003, art. 9 (pág. 5); Ley 2381 de 2024, arts. 3, "
       "19 y 32. La Ley 2381 (art. 32) baja las semanas de las mujeres 25 por año desde 2025 hasta 1.000 en 2036; la "
       "Sentencia C-197 de 2023 (no está en los documentos) aplica esa rebaja también a las reglas de hoy desde 2026.")

st.markdown("<div class='sec'>Cómo llegamos hasta aquí</div>", unsafe_allow_html=True)
st.markdown("<div class='linea'>" + "".join(
    f"<div class='hito{' futuro' if i == len(HITOS) - 1 else ''}'><div class='f'>{f}</div>"
    f"<div class='t'>{t}</div><div class='x'>{x}</div></div>"
    for i, (f, t, x) in enumerate(HITOS)) + "</div>", unsafe_allow_html=True)
fuente("Ley 2381 de 2024, arts. 75 y 76; Sentencia C-264 de 2026 (pág. 2 cuenta el Auto 841 de 2025). Votación del "
       f"28 de octubre de 2026: <a href='{LA_FM}' target='_blank'>La FM</a> y "
       f"<a href='{EL_ESPECTADOR}' target='_blank'>El Espectador</a>.")

with st.expander("Glosario: las palabras que más vas a ver", icon=":material/menu_book:"):
    st.markdown("<div class='glosario'>" + "".join(f"<div><b>{t}</b>{x}</div>" for t, x in GLOSARIO) + "</div>",
                unsafe_allow_html=True)
