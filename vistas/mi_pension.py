"""Mi pensión: tus datos van en la barra de la izquierda y el resultado sale en tarjetas que pasan solas, una
idea por tarjeta: cuándo te pensionas, tus semanas, la transición, tus hijos, a dónde va tu aporte, cuánto sería tu
pensión y qué hacer. Todo sale de las calculadoras de calculos.py: no usa el LLM y responde al instante."""
import re
from datetime import date

import streamlit as st

import calculos
import config as cfg
from calculos import pesos
from resumen import (LUCES_PRISMA, apilada, capitulo, chips, columnas, comparar, cuadros, externa, frase,
                       gigante, diapositiva, lista, meta, mostrar, pildora, titulo)
from resumen import hijos as figuras_hijos
from tema import C, encabezado, fuente, mes_anio, miles, porcentaje, titulo_lateral

HIJOS = {"0": 0, "1": 1, "2": 2, "3 o más": 3}
LA_FM = ("https://www.lafm.com.co/politica/camara-subsano-tramite-de-reforma-pensional-sin-cambios-corte-"
         "constitucional-415469")
EL_ESPECTADOR = ("https://www.elespectador.com/economia/reforma-pensional-camara-vota-los-articulos-que-devolvio-"
                 "la-corte-constitucional/")
hoy = date.today()


def edad_en(fecha: date, nacimiento: date) -> int:
    return fecha.year - nacimiento.year - ((fecha.month, fecha.day) < (nacimiento.month, nacimiento.day))


def a_pesos(texto: str) -> int:
    """'5.000.000' (o '$5 000 000') -> 5000000; nunca menos que el salario mínimo."""
    return max(int(re.sub(r"\D", "", texto or "") or 0), cfg.SMMLV)


def formatear_salario():
    st.session_state.salario_txt = miles(a_pesos(st.session_state.salario_txt))


encabezado("¿Cuándo te pensionas?",
           "Pon tus datos en la barra de la izquierda. Toca a la derecha para avanzar, a la izquierda para volver "
           "y mantén presionado para pausar.", eyebrow="Mi pensión")

# ---------------------------------------------------------------------------
# Tus datos, en la barra lateral (persist_state="session": se conservan si cambias de página)
# ---------------------------------------------------------------------------
titulo_lateral("Tus datos")
with st.sidebar:
    sexo = st.segmented_control("Sexo", ["Mujer", "Hombre"], default="Mujer", required=True,
                                key="sexo", persist_state="session")
    hijos = 0
    if sexo == "Mujer":
        hijos = HIJOS[st.segmented_control(
            "Hijos", list(HIJOS), default="0", required=True, key="hijos", persist_state="session",
            help="Nacidos vivos o adoptados. La reforma descuenta 50 semanas por hijo, hasta 3 (art. 36).")]
    nacimiento = st.date_input("Fecha de nacimiento", value=date(1978, 3, 15), min_value=date(1940, 1, 1),
                               max_value=date(hoy.year - 16, 12, 31), format="DD/MM/YYYY",
                               key="nacimiento", persist_state="session")
    semanas = st.number_input("Semanas cotizadas", min_value=0, max_value=3000, value=650, step=10,
                              key="semanas", persist_state="session",
                              help="Están en tu historia laboral: en Mi Colpensiones o en la app de tu fondo.")
    # Texto y no number_input: así el salario se ve con puntos de miles ("5.000.000").
    st.session_state.setdefault("salario_txt", "5.000.000")
    salario = a_pesos(st.text_input("Salario mensual ($)", key="salario_txt", persist_state="session",
                                    on_change=formatear_salario,
                                    help="El ingreso sobre el que cotizas. Si es menor que el salario mínimo, "
                                         "se toma el mínimo."))
    entidad = st.segmented_control("¿Dónde cotizas?", ["Colpensiones", "Fondo privado"], default="Colpensiones",
                                   required=True, key="entidad", persist_state="session",
                                   help="Fondos privados: Porvenir, Protección, Colfondos o Skandia.")
    cotiza = st.toggle("Sigo cotizando", value=True, key="cotiza", persist_state="session",
                       help="Actívalo si hoy te descuentan pensión del sueldo o pagas como independiente: así se "
                            "calcula que sigues sumando unas 52 semanas al año. Si lo apagas, tus semanas se quedan "
                            "como están y la fecha de pensión puede alejarse o no llegar.")
    independiente = st.toggle("Soy independiente", value=False, key="independiente", persist_state="session",
                              help="Los independientes pagan el 16 % completo.")

# ---------------------------------------------------------------------------
# Cálculos
# ---------------------------------------------------------------------------
s = "F" if sexo == "Mujer" else "M"
en_fondo = entidad == "Fondo privado"
sem = calculos.analizar_semanas(s, semanas, nacimiento, cotiza, hijos=hijos)
tr, pe = sem["transicion"], sem["pension"]
req, faltan = pe["semanas_requeridas"], pe["faltan_semanas"]
fecha_edad = date.fromisoformat(pe["fecha_cumple_edad"])
fecha_pension = date.fromisoformat(pe["fecha_estimada_pension"]) if pe["fecha_estimada_pension"] else None
fecha_semanas = date.fromisoformat(pe["fecha_cumple_semanas"]) if pe["fecha_cumple_semanas"] else None
anio_pension = fecha_pension.year if fecha_pension else hoy.year
ap = calculos.distribuir_aporte(salario, independiente)
est = calculos.estimar_pension(salario, max(semanas, req), s, anio_pension) if fecha_pension else None
bh = pe["beneficio_hijos"]
tarjetas = []

# ---------------------------------------------------------------------------
# 1. Portada: el año en que te pensionas
# ---------------------------------------------------------------------------
if fecha_pension is None:
    numero, sub = miles(faltan), "semanas te faltan, y sin cotizar no llegarías a pensionarte"
elif fecha_pension <= hoy:
    numero, sub = "Ya", "Cumples la edad y las semanas: puedes pedir tu pensión"
else:
    numero = str(fecha_pension.year)
    sub = f"Podrías pensionarte en {mes_anio(fecha_pension)}, a los {edad_en(fecha_pension, nacimiento)} años"
tarjetas.append(diapositiva(
    capitulo("Tu pensión"), gigante(numero, sub, degradado=True),
    chips([(miles(semanas), "semanas llevas"), (miles(req), "te pedirán"),
           ("Transición", "sigues con las reglas de hoy") if tr["queda_en_transicion"]
           else ("Sistema nuevo", "desde abril de 2027")]),
    id="portada", tema="prisma", luces=LUCES_PRISMA,
    fuente="Calculado con tus datos y las reglas que empiezan el 1 de abril de 2027."))

# ---------------------------------------------------------------------------
# 2. Tus semanas: cada cuadro son 50 semanas (casi un año cotizando)
# ---------------------------------------------------------------------------
if not cotiza:
    texto = "Como no estás cotizando, tus semanas no suben."
elif faltan > 0 and fecha_semanas:
    texto = (f"Si sigues cotizando, las completas en <b>{mes_anio(fecha_semanas)}</b>. "
             f"Cumples {pe['edad_requerida']} años en <b>{mes_anio(fecha_edad)}</b>.")
else:
    texto = f"Cumples {pe['edad_requerida']} años en <b>{mes_anio(fecha_edad)}</b>."
tarjetas.append(diapositiva(columnas(
    [capitulo("Tus semanas"), gigante(miles(semanas), f"de {miles(req)} que te pedirán en {anio_pension}"),
     pildora("reloj", f"Te faltan {miles(faltan)}: unos {pe['faltan_en_tiempo']}") if faltan > 0
     else pildora("bien", "Ya tienes las semanas")],
    [cuadros(semanas, req, 50, "Cada cuadro = 50 semanas, casi un año cotizando",
             ("llevas", "te faltan" if faltan > 0 else "")), frase(texto)]),
    id="semanas", tema="semanas",
    fuente="Ley 797 de 2003, art. 9, pág. 5 · Ley 2381 de 2024, art. 32, pág. 17"
           + (" · Supone que cotizas sin interrupciones." if cotiza else "")))

# ---------------------------------------------------------------------------
# 3. Régimen de transición
# ---------------------------------------------------------------------------
umbral, al_corte = tr["umbral"], tr["semanas_estimadas_al_corte"]
if tr["estado"] == "ya_cumple":
    tema_tr, palabra, sub = "bien", "Sí", "quedas en transición"
    texto = "Desde abril de 2027 te siguen aplicando las reglas de hoy (Ley 100 y Ley 797)."
elif tr["estado"] == "alcanza_si_sigue_cotizando":
    tema_tr, palabra, sub = "atencion", "Casi", "quedas en transición si no dejas de cotizar"
    texto = f"Te faltan <b>{tr['faltan_semanas']}</b> semanas antes del 1 de abril de 2027."
else:
    tema_tr, palabra, sub = "colpensiones", "No", "quedas en transición: te aplica el sistema nuevo"
    texto = "Tus semanas no se pierden: cuentan igual en el sistema nuevo."
tarjetas.append(diapositiva(
    capitulo("Régimen de transición"), gigante(palabra, sub, tamano="palabra"),
    meta(al_corte, umbral, f"Tendrías <b>{miles(al_corte)}</b> semanas el 1 de abril de 2027",
         f"{umbral} para quedar"),
    frase(texto),
    id="transicion", tema=tema_tr, fuente="Ley 2381 de 2024, art. 75, pág. 29"))

# ---------------------------------------------------------------------------
# 4. Mujeres con hijos (Ley 2381, art. 36: pendiente)
# ---------------------------------------------------------------------------
if bh and hijos > 0:
    n = bh["hijos_que_cuentan"]
    con, sin = bh["semanas_exigidas_con_beneficio"], bh["semanas_exigidas_sin_beneficio_ese_anio"]
    fh = date.fromisoformat(bh["fecha_estimada_pension_con_beneficio"]) if bh["fecha_estimada_pension_con_beneficio"] else None
    pendiente = pildora("atencion", "Pendiente: todavía no se aplica")
    if not bh["aplica"]:
        izq = [capitulo("Tus hijos"), figuras_hijos(n), gigante("No", "te aplica: quedas en transición", tamano="palabra")]
        der = [frase("Este descuento es del sistema nuevo; a ti te siguen las reglas de la Ley 100.")]
    else:
        if fh is None:
            texto = "Aun con el descuento, sin cotizar no completarías las semanas."
        elif fecha_pension and fh >= fecha_pension:
            texto = (f"Te pedirían {miles(con)} en vez de {miles(sin)}, pero tu fecha no cambia: cuando cumplas "
                     f"{pe['edad_requerida']} años ya tendrías las semanas.")
        else:
            texto = (f"Te pedirían {miles(con)} en vez de {miles(sin)}: podrías pensionarte en <b>{mes_anio(fh)}</b>"
                     + (f" y no en {mes_anio(fecha_pension)}." if fecha_pension else ", y sin el descuento no llegarías."))
        izq = [capitulo("Tus hijos"), figuras_hijos(n),
               gigante(f"−{bh['semanas_menos']}", "semanas menos por " + ("tu hijo" if n == 1 else f"tus {n} hijos"))]
        der = [pendiente, frase(texto)]
    tarjetas.append(diapositiva(
        columnas(izq, der), id="hijos", tema="atencion" if bh["aplica"] else "prisma",
        fuente="Ley 2381 de 2024, art. 36, pág. 19. La Corte lo devolvió a la Cámara (Sentencia C-264 de 2026). "
               f"{externa()}Según la prensa, la Cámara lo volvió a aprobar sin cambios el 28 de octubre de 2026 y "
               f"falta que la Corte lo revise (<a href='{LA_FM}' target='_blank'>La FM</a>, "
               f"<a href='{EL_ESPECTADOR}' target='_blank'>El Espectador</a>)."))

# ---------------------------------------------------------------------------
# 5. Tu aporte: a dónde va la plata cada mes
# ---------------------------------------------------------------------------
cotizacion = ap["cotizacion_total_16"]
umbral_pesos = pesos(cfg.UMBRAL_PRIMA_MEDIA_SMMLV * cfg.SMMLV)
if tr["queda_en_transicion"]:
    nombre, color = ("Fondo privado", C["fondo_privado"]) if en_fondo else ("Colpensiones", C["colpensiones"])
    segmentos = [(nombre, cotizacion, color, pesos(cotizacion))]
    texto = f"Como quedas en transición, sigues cotizando como hoy: todo va a {'tu fondo privado' if en_fondo else 'Colpensiones'}."
    escenario, norma = ap["hoy"], "Ley 797 de 2003, arts. 7 y 8"
else:
    escenario, norma = ap["con_reforma"], "Ley 2381 de 2024, arts. 19, 20 y 23 (págs. 9, 11 y 13)"
    segmentos = [("Colpensiones", escenario["a_colpensiones"], C["colpensiones"], pesos(escenario["a_colpensiones"])),
                 ("Fondo privado", escenario["a_accai"], C["fondo_privado"], pesos(escenario["a_accai"]))]
    texto = (f"Desde abril de 2027, lo que ganas hasta 2,3 salarios mínimos ({umbral_pesos}) cotiza en Colpensiones "
             "y el resto en un fondo privado." if escenario["a_accai"] > 0 else
             f"Ganas menos de 2,3 salarios mínimos ({umbral_pesos}): todo tu aporte va a Colpensiones.")
quien = ([(pesos(cotizacion), "lo pagas todo tú")] if independiente else
         [(pesos(ap["paga_trabajador"]), "pagas tú"), (pesos(ap["paga_empleador"]), "paga tu empleador")])
if escenario["fondo_solidaridad_pensional"] > 0:
    quien.append((f"+ {pesos(escenario['fondo_solidaridad_pensional'])}",
                  f"Fondo de Solidaridad ({porcentaje(escenario['porcentaje_fsp'])})"))
tarjetas.append(diapositiva(columnas(
    [capitulo("Tu aporte cada mes"), gigante(pesos(cotizacion), "van a tu pensión: el 16 % de tu salario", tamano="medio"),
     chips(quien)],
    [apilada(segmentos), frase(texto)]),
    id="aporte", tema="prisma", luz=C["fondo_privado"], fuente=norma))

# ---------------------------------------------------------------------------
# 6. ¿Cuánto podría ser tu pensión?
# ---------------------------------------------------------------------------
brecha = 0.0
if est is None:
    tarjetas.append(diapositiva(
        capitulo("Tu pensión"), gigante("Sin pensión", "si no completas las semanas", tamano="medio"),
        pildora("mal", "Sin las semanas no hay pensión de vejez"),
        frase("Pregúntale a Prisma qué opciones tienes si no completas las semanas."),
        id="pension", tema="prisma", luz=C["mal"], fuente="Ley 797 de 2003, art. 9, pág. 5"))
else:
    if tr["queda_en_transicion"]:
        mesada = est["regimen_anterior"]["mesada"]
        cap = "Referencia en Colpensiones" if en_fondo else "Tu pensión estimada"
        extra = " En un fondo privado depende de tu saldo: pide la proyección a tu fondo." if en_fondo else ""
        norma = "Ley 797 de 2003, art. 10, pág. 6"
    else:
        mesada = est["con_reforma"]["mesada_colpensiones"]
        cap = "Tu pensión de Colpensiones"
        extra = (" Además recibirías una renta del fondo privado, según lo que ahorres ahí."
                 if est["con_reforma"]["mas_accai"] else "")
        norma = "Ley 2381 de 2024, art. 32, pág. 17"
    brecha = max(0.0, salario - mesada)
    texto = f"Es el <b>{mesada / salario * 100:.0f} %</b> de tu salario."
    if brecha > 0:
        texto += f" Recibirías <b>{pesos(brecha)}</b> menos al mes que hoy."
    tarjetas.append(diapositiva(
        capitulo(cap), gigante(pesos(mesada), "al mes, en pesos de hoy", tamano="medio"),
        comparar([("Tu salario", salario, "rgba(255,255,255,.82)", pesos(salario)),
                  ("Tu pensión", mesada, C["colpensiones"], pesos(mesada))], salario,
                 diferencia=f"diferencia: {pesos(brecha)}" if brecha > 0 else ""),
        frase(texto + extra),
        id="pension", tema="prisma", luz=C["colpensiones"], acento="#a9d0ff",
        fuente=f"Fórmula de la tasa de reemplazo: {norma}. Supone que tu salario de hoy es el promedio de tus "
               "últimos 10 años. La cifra oficial la da tu administradora."))

# ---------------------------------------------------------------------------
# 7. Qué hacer y 8. Ojo con
# ---------------------------------------------------------------------------
hacer = [("doc", "Revisa tu historia laboral", "Descárgala y verifica que no falten semanas. Si faltan, pide la corrección.")]
if tr["estado"] == "alcanza_si_sigue_cotizando":
    hacer.append(("reloj", "No dejes de cotizar",
                  f"Te faltan {tr['faltan_semanas']} semanas para quedar en transición el 1 de abril de 2027."))
if tr["estado"] == "ya_cumple":
    hacer.append(("escudo", "Guarda un certificado",
                  "Pide uno con tus semanas antes del 1 de abril de 2027: es tu soporte de la transición."))
if not tr["queda_en_transicion"] and ap["con_reforma"]["a_accai"] > 0:
    hacer.append(("flecha", "Confirma tu fondo privado", "Ahí irá la parte de tu salario que pase de 2,3 salarios mínimos."))
if not cotiza:
    hacer.append(("persona", "Vuelve a cotizar", "Como independiente también sumas semanas."))
tarjetas.append(diapositiva(capitulo("Qué hacer"), titulo("Tus próximos pasos"), lista(hacer), id="hacer", tema="bien"))

tarjetas.append(diapositiva(
    capitulo("Ojo con"), titulo("Lo que te puede salir caro"),
    lista([("alerta", "Pagarle a tramitadores", "La ventana para cambiarte de régimen cerró el 16 de julio de 2026."),
           ("no", "Creer que pierdes tu plata", "Tus semanas y lo que llevas ahorrado se conservan con la reforma."),
           ("lupa", "Decidir con cifras de redes", "Pide la proyección oficial a Colpensiones o a tu fondo.")],
          nota={0: "Ley 2381 de 2024, art. 76"}),
    id="ojo", tema="atencion"))

mostrar(tarjetas, clave="mi_pension", descripcion="Resumen de tu pensión")
fuente(f"Cálculos con el salario mínimo de {cfg.ANIO_SMMLV} ({pesos(cfg.SMMLV)}). Son estimaciones; la cifra "
       "oficial la da Colpensiones o tu fondo. Nada de lo que escribes se guarda.")
