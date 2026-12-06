"""Calculadoras pensionales (funciones puras, sin LLM).

Las usan dos partes del proyecto:
  * la página "Mi pensión" de la interfaz, y
  * las tools del asistente (herramientas.py), cuando alguien pregunta en el chat.

Cada función devuelve un diccionario con los números y con la norma de la que
salen, para que el resultado siempre se pueda rastrear hasta la ley.
"""
from datetime import date, timedelta
from math import floor

import config as cfg


# ---------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------
def pesos(valor: float) -> str:
    """1750905.4 -> '$1.750.905' (formato colombiano)."""
    return "$" + f"{round(valor):,}".replace(",", ".")


def semanas_a_texto(semanas: float) -> str:
    """Convierte semanas a 'X años y Y meses'."""
    if semanas <= 0:
        return "0 meses"
    meses_totales = round(semanas / cfg.SEMANAS_POR_ANIO * 12)
    anios, meses = divmod(meses_totales, 12)
    partes = []
    if anios:
        partes.append(f"{anios} año{'s' if anios != 1 else ''}")
    if meses:
        partes.append(f"{meses} mes{'es' if meses != 1 else ''}")
    return " y ".join(partes) or "menos de 1 mes"


def _sumar_semanas(fecha: date, semanas: float) -> date:
    return fecha + timedelta(days=round(semanas * 7))


def _sexo(s: str) -> str:
    s = (s or "").strip().upper()[:1]
    if s in ("F", "M"):
        return s
    if s == "H":  # "hombre"
        return "M"
    raise ValueError("sexo debe ser 'F' (mujer) o 'M' (hombre)")


# ---------------------------------------------------------------------------
# Semanas exigidas
# ---------------------------------------------------------------------------
def semanas_requeridas(sexo: str, anio: int) -> int:
    """Semanas mínimas para pensión de vejez según el año en que se cumple.

    Hombres: 1.300. Mujeres: bajan 25 por año desde 2026 hasta 1.000 en 2036
    (Ley 2381 art. 32; para el régimen anterior la Corte ordenó la misma
    reducción en la Sentencia C-197 de 2023).
    """
    if _sexo(sexo) == "M":
        return 1300
    if anio <= 2025:
        return 1300
    return max(1000, 1250 - 25 * (anio - 2026))


# ---------------------------------------------------------------------------
# 1. ¿Quedo en el régimen de transición? ¿Cuánto me falta para pensionarme?
# ---------------------------------------------------------------------------
def _cuando_cumple(sexo: str, semanas_actuales: float, ritmo: float, hoy: date, fecha_edad: date,
                   descuento: int = 0) -> tuple[int, date | None, date | None]:
    """Semanas exigidas, fecha en que se completan y fecha en que podría pensionarse.

    Para las mujeres el requisito baja cada 1 de enero (25 semanas por año hasta 1.000 en 2036),
    así que se revisa año por año, desde que cumple la edad (o desde hoy), hasta encontrar el
    primer momento en que sus semanas alcanzan lo exigido ese año. `descuento` resta semanas
    (beneficio por hijos), sin bajar de 850.
    """
    def exigidas(anio: int) -> int:
        base = semanas_requeridas(sexo, anio)
        return max(cfg.MINIMO_SEMANAS_CON_HIJOS, base - descuento) if descuento else base

    inicio = max(hoy, fecha_edad)
    for anio in range(inicio.year, inicio.year + 80):
        desde = max(inicio, date(anio, 1, 1))     # primer día posible dentro de ese año
        faltan = exigidas(anio) - semanas_actuales
        if faltan <= 0:
            fecha_semanas = hoy                   # ya tiene las semanas que se exigen ese año
        elif ritmo > 0:
            fecha_semanas = _sumar_semanas(hoy, faltan)
        else:
            continue                              # no cotiza: espera a que el requisito baje
        fecha_pension = max(desde, fecha_semanas)
        if fecha_pension.year == anio:
            return exigidas(anio), fecha_semanas, fecha_pension
    return exigidas(inicio.year), None, None      # no cotiza y nunca alcanzaría el requisito


def analizar_semanas(sexo: str, semanas_actuales: float, fecha_nacimiento: date,
                     cotiza_actualmente: bool = True, hoy: date | None = None, hijos: int = 0) -> dict:
    sexo = _sexo(sexo)
    hoy = hoy or date.today()
    ritmo = cfg.SEMANAS_POR_ANIO if cotiza_actualmente else 0.0  # semanas que suma por año

    # --- Régimen de transición (Ley 2381 art. 75) ---
    umbral = cfg.SEMANAS_TRANSICION[sexo]
    dias_hasta_vigencia = max(0, (cfg.FECHA_VIGENCIA_REFORMA - hoy).days)
    semanas_al_corte = semanas_actuales + ritmo * dias_hasta_vigencia / 365.25
    faltan_transicion = max(0.0, umbral - semanas_actuales)
    en_transicion = semanas_al_corte >= umbral

    if semanas_actuales >= umbral:
        estado = "ya_cumple"
    elif en_transicion:
        estado = "alcanza_si_sigue_cotizando"
    else:
        estado = "no_alcanza"

    # --- Fecha en que cumple la edad ---
    edad_pension = cfg.EDAD_PENSION[sexo]
    try:
        fecha_edad = fecha_nacimiento.replace(year=fecha_nacimiento.year + edad_pension)
    except ValueError:  # 29 de febrero
        fecha_edad = fecha_nacimiento.replace(year=fecha_nacimiento.year + edad_pension, day=28)
    edad_actual = (hoy - fecha_nacimiento).days / 365.25

    # --- Semanas requeridas y fecha estimada de pensión ---
    requeridas, fecha_semanas, fecha_pension = _cuando_cumple(sexo, semanas_actuales, ritmo, hoy, fecha_edad)
    faltan_pension = max(0.0, requeridas - semanas_actuales)

    # --- Beneficio por hijos (solo mujeres del sistema nuevo; art. 36, pendiente) ---
    beneficio = None
    if sexo == "F" and hijos > 0:
        contados = min(int(hijos), cfg.MAX_HIJOS_BENEFICIO)
        req_h, _, fecha_h = _cuando_cumple(sexo, semanas_actuales, ritmo, hoy, fecha_edad,
                                           descuento=cfg.SEMANAS_POR_HIJO * contados)
        anio_h = fecha_h.year if fecha_h else max(hoy.year, fecha_edad.year)
        base_h = semanas_requeridas(sexo, anio_h)  # lo que se pediría ese mismo año sin el beneficio
        beneficio = {
            "hijos_que_cuentan": contados,
            "semanas_menos": base_h - req_h,
            "semanas_exigidas_con_beneficio": req_h,
            "semanas_exigidas_sin_beneficio_ese_anio": base_h,
            "fecha_estimada_pension_con_beneficio": fecha_h.isoformat() if fecha_h else None,
            "aplica": not en_transicion,
            "explicacion": (
                "No te aplica: quedas en transición y te sigue rigiendo la Ley 100 (Ley 2381, art. 75)."
                if en_transicion else
                f"Con {contados} hijo(s) te pedirían {base_h - req_h} semanas menos en {anio_h} "
                f"({req_h} en vez de {base_h}). Solo sirve si cumples 57 años sin completar las semanas."),
            "estado": ("Pendiente: la Corte devolvió el artículo 36 a la Cámara (Sentencia C-264 de 2026); "
                       "todavía no se aplica."),
            "norma": "Ley 2381 de 2024, art. 36; Sentencia C-264 de 2026, resolutivo segundo",
        }

    return {
        "sexo": sexo,
        "semanas_actuales": semanas_actuales,
        "edad_actual": round(edad_actual, 1),
        "transicion": {
            "umbral": umbral,
            "fecha_corte": cfg.FECHA_VIGENCIA_REFORMA.isoformat(),
            "semanas_estimadas_al_corte": round(semanas_al_corte),
            "faltan_semanas": round(faltan_transicion),
            "estado": estado,
            "queda_en_transicion": en_transicion,
            "regimen_que_aplica": (
                "Ley 100 de 1993 y sus reformas (régimen anterior)" if en_transicion
                else "Ley 2381 de 2024 (sistema de pilares)"
            ),
            "norma": "Ley 2381 de 2024, art. 75; vigencia según Sentencia C-264 de 2026",
        },
        "pension": {
            "edad_requerida": edad_pension,
            "fecha_cumple_edad": fecha_edad.isoformat(),
            "semanas_requeridas": requeridas,
            "faltan_semanas": round(faltan_pension),
            "faltan_en_tiempo": semanas_a_texto(faltan_pension),
            "fecha_cumple_semanas": fecha_semanas.isoformat() if fecha_semanas else None,
            "fecha_estimada_pension": fecha_pension.isoformat() if fecha_pension else None,
            "norma": "Ley 797 de 2003, art. 9; Ley 2381 de 2024, art. 32; Sentencia C-197 de 2023",
            "beneficio_hijos": beneficio,
        },
        "supuesto": (
            "Se asume que sigue cotizando todo el año sin interrupciones."
            if cotiza_actualmente else "Se asume que no está cotizando actualmente."
        ) + (" Como la reforma ya empezó, se asume que las semanas ingresadas son las que tenía "
             "el 1 de abril de 2027." if hoy >= cfg.FECHA_VIGENCIA_REFORMA else ""),
    }


# ---------------------------------------------------------------------------
# 2. ¿A dónde va mi aporte? (antes vs. después de la reforma)
# ---------------------------------------------------------------------------
def _fsp_ley_797(ibc_smmlv: float) -> float:
    """Aporte adicional al Fondo de Solidaridad Pensional (Ley 797 art. 8)."""
    if ibc_smmlv < 4:
        return 0.0
    if ibc_smmlv < 16:
        return 0.010
    if ibc_smmlv < 17:
        return 0.012
    if ibc_smmlv < 18:
        return 0.014
    if ibc_smmlv < 19:
        return 0.016
    if ibc_smmlv < 20:
        return 0.018
    return 0.020


def _fsp_ley_2381(ibc_smmlv: float) -> float:
    """Aporte adicional al Fondo de Solidaridad Pensional (Ley 2381 art. 20)."""
    if ibc_smmlv < 4:
        return 0.0
    if ibc_smmlv < 7:
        return 0.015
    if ibc_smmlv < 11:
        return 0.018
    if ibc_smmlv < 19:
        return 0.025
    if ibc_smmlv <= 20:
        return 0.028
    return 0.030


def _explicar_fsp(ibc_smmlv: float, tasa: float) -> str:
    """Frase lista para el usuario: si paga o no el aporte al Fondo de Solidaridad y por qué."""
    veces = f"{ibc_smmlv:.2f}".replace(".", ",")
    if tasa == 0:
        return (f"No pagas Fondo de Solidaridad Pensional: se paga desde 4 SMMLV ({pesos(4 * cfg.SMMLV)}) "
                f"y tu ingreso equivale a {veces} SMMLV, es decir, está por debajo de ese mínimo.")
    tasa_txt = f"{tasa * 100:.1f}".replace(".0", "").replace(".", ",")  # 1.5 -> "1,5"; 2.0 -> "2"
    return (f"Pagas {tasa_txt} % adicional al Fondo de Solidaridad Pensional porque tu ingreso "
            f"equivale a {veces} SMMLV (se paga desde 4 SMMLV).")


def distribuir_aporte(salario: float, independiente: bool = False) -> dict:
    """Muestra cuánto se cotiza y a quién le llega la plata, hoy y con la reforma."""
    smmlv = cfg.SMMLV
    ibc = min(max(salario, smmlv), cfg.TOPE_IBC_SMMLV * smmlv)  # entre 1 y 25 SMMLV
    s = ibc / smmlv

    cotizacion = ibc * cfg.TASA_COTIZACION
    if independiente:
        paga_trabajador, paga_empleador = cotizacion, 0.0
    else:  # 75 % empleador (12 puntos) y 25 % trabajador (4 puntos)
        paga_trabajador, paga_empleador = cotizacion * 0.25, cotizacion * 0.75

    # --- Con la reforma (Ley 2381 art. 19 y 23) ---
    tramo_colpensiones = min(ibc, cfg.UMBRAL_PRIMA_MEDIA_SMMLV * smmlv)
    tramo_accai = ibc - tramo_colpensiones
    fsp_nuevo = ibc * _fsp_ley_2381(s)

    # --- Hoy (Ley 100 / Ley 797) ---
    fsp_actual = ibc * _fsp_ley_797(s)

    return {
        "salario_ingresado": salario,
        "ibc": ibc,
        "ibc_en_smmlv": round(s, 2),
        "smmlv_usado": smmlv,
        "cotizacion_total_16": cotizacion,
        "paga_empleador": paga_empleador,
        "paga_trabajador": paga_trabajador,
        "hoy": {
            "descripcion": "Todo el 16 % va a la entidad que elegiste: Colpensiones o un fondo privado.",
            "a_la_entidad_elegida": cotizacion,
            "fondo_solidaridad_pensional": fsp_actual,
            "porcentaje_fsp": _fsp_ley_797(s) * 100,
            "explicacion_fsp": _explicar_fsp(s, _fsp_ley_797(s)),
            "norma": "Ley 797 de 2003, arts. 7 y 8",
        },
        "con_reforma": {
            "descripcion": ("El 16 % de la parte del salario hasta 2,3 SMMLV va a Colpensiones; el 16 % de la "
                            "parte que pasa de 2,3 SMMLV va al fondo privado (ACCAI)."),
            "base_colpensiones": tramo_colpensiones,
            "base_accai": tramo_accai,
            "a_colpensiones": tramo_colpensiones * cfg.TASA_COTIZACION,
            "a_accai": tramo_accai * cfg.TASA_COTIZACION,
            # Art. 23: los 16 puntos que van al fondo privado se reparten así (13,2 + 1 + 0,8 + 1 = 16)
            "reparto_de_a_accai": {
                "a_tu_cuenta_de_ahorro_individual_13_2_puntos": tramo_accai * 0.132,
                "al_fondo_de_ahorro_del_pilar_contributivo_1_punto": tramo_accai * 0.01,
                "gastos_de_administracion_hasta_0_8_puntos": tramo_accai * 0.008,
                "seguro_de_invalidez_y_muerte_hasta_1_punto": tramo_accai * 0.01,
            },
            "fondo_solidaridad_pensional": fsp_nuevo,
            "porcentaje_fsp": _fsp_ley_2381(s) * 100,
            "explicacion_fsp": _explicar_fsp(s, _fsp_ley_2381(s)),
            "norma": "Ley 2381 de 2024, arts. 19, 20 y 23",
        },
    }


# ---------------------------------------------------------------------------
# 3. ¿Cuánto me darían de pensión? (fórmula de tasa de reemplazo)
# ---------------------------------------------------------------------------
def _porcentaje_reemplazo(ibl: float, semanas: float, minimas: int) -> tuple[float, float, float]:
    """Fórmula r = 65,5 - 0,5·s más 1,5 % por cada 50 semanas adicionales.

    Tope: 80 % para ingresos bajos, que baja hasta 70,5 % con 20 SMMLV
    (es decir, nunca más de r + 15 puntos). Ley 797 art. 10 / Ley 2381 art. 32.
    """
    s = ibl / cfg.SMMLV
    r_base = 65.5 - 0.5 * s
    adicionales = floor(max(0, semanas - minimas) / 50) * 1.5
    tope = min(80.0, r_base + 15)
    return r_base, adicionales, min(r_base + adicionales, tope)


def estimar_pension(ibl: float, semanas: float, sexo: str, anio: int | None = None) -> dict:
    """Mesada estimada en los dos escenarios: régimen anterior y reforma.

    ibl: salario promedio de los últimos 10 años (Ingreso Base de Liquidación).
    """
    sexo = _sexo(sexo)
    anio = anio or date.today().year
    minimas = semanas_requeridas(sexo, anio)
    cumple = semanas >= minimas
    smmlv = cfg.SMMLV

    # Escenario A: régimen anterior (prima media en Colpensiones, Ley 797)
    r_base, extra, pct = _porcentaje_reemplazo(ibl, semanas, minimas)
    mesada_anterior = max(ibl * pct / 100, smmlv) if cumple else 0

    # Escenario B: reforma. Colpensiones liquida solo sobre lo cotizado hasta 2,3 SMMLV;
    # el resto lo paga el ACCAI como renta según el saldo ahorrado (no se puede estimar aquí).
    ibl_pm = min(ibl, cfg.UMBRAL_PRIMA_MEDIA_SMMLV * smmlv)
    r_base_b, extra_b, pct_b = _porcentaje_reemplazo(ibl_pm, semanas, minimas)
    mesada_colpensiones = max(ibl_pm * pct_b / 100, smmlv) if cumple else 0

    return {
        "cumple_semanas": cumple,
        "semanas": semanas,
        "semanas_minimas": minimas,
        "ibl": ibl,
        "ibl_en_smmlv": round(ibl / smmlv, 2),
        "regimen_anterior": {
            "tasa_base": round(r_base, 2),
            "puntos_por_semanas_extra": extra,
            "porcentaje_final": round(pct, 2),
            "mesada": mesada_anterior,
            "norma": "Ley 100 de 1993 art. 34, modificado por Ley 797 de 2003 art. 10",
        },
        "con_reforma": {
            "ibl_componente_prima_media": ibl_pm,
            "porcentaje_final": round(pct_b, 2),
            "mesada_colpensiones": mesada_colpensiones,
            "mas_accai": ibl > ibl_pm,
            "nota_accai": (
                "A esto se suma una renta vitalicia del fondo privado (ACCAI), que depende "
                "del saldo ahorrado y sus rendimientos." if ibl > ibl_pm else
                "Con este ingreso toda la pensión la paga Colpensiones."
            ),
            "norma": "Ley 2381 de 2024, art. 32",
        },
        "advertencia": (
            f"Estimación con el salario mínimo de {cfg.ANIO_SMMLV} ({pesos(smmlv)}). El régimen anterior "
            "se calcula como prima media (Colpensiones); en un fondo privado la pensión depende del saldo. "
            "La cifra oficial la calcula Colpensiones o el fondo."
        ),
    }
