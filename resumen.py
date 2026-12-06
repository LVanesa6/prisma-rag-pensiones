"""Resumen en tarjetas que pasan solas, con una sola idea por tarjeta (se usa en Mi pensión).

Cada tarjeta lleva un dato grande, una frase corta y, si ayuda, un dibujo simple hecho con HTML (cuadros,
barras). Se dibujan dentro de un iframe (st.iframe) con su propio CSS y JavaScript, con la misma idea
del resumen de mi app de música.

Controles: tocar a la derecha = siguiente, a la izquierda = anterior, mantener presionado = pausa; también
las flechas del teclado y la barra espaciadora. La tarjeta que estás viendo se recuerda (sessionStorage):
si cambias un dato en la barra lateral, el resumen se redibuja y sigues en la misma tarjeta.

Uso:
    from resumen import diapositiva, capitulo, gigante, frase, mostrar
    mostrar([diapositiva(capitulo("Tu pensión"), gigante("2038", "es tu año"), tema="colpensiones")],
            clave="mi_pension")
"""
import json
from html import escape

import streamlit as st

from tema import C, ICONOS

ALTO = 600          # alto del reproductor (px)
DURACION_MS = 9000  # tiempo de cada tarjeta (un poco más que en la app de música: aquí hay una frase que leer)

# Un color por tema, con el mismo significado que en toda la app.
#   a -> b: degradado del fondo · ac: color de las cifras grandes · luz: mancha de luz desenfocada
TEMAS = {
    "prisma":       dict(a="#1d1f2b", b="#0a0a0e", ac="#f2f1ec", luz="#8b7cf2"),
    "colpensiones": dict(a="#1f5bb5", b="#0a1020", ac="#a9d0ff", luz=C["colpensiones"]),
    "semanas":      dict(a="#0f7a72", b="#061414", ac="#8ff0e4", luz=C["semanas"]),
    "privado":      dict(a="#b04d1d", b="#1b0d07", ac="#ffc3a3", luz=C["fondo_privado"]),
    "bien":         dict(a="#1b7a50", b="#07140e", ac="#9df0c4", luz=C["bien"]),
    "atencion":     dict(a="#94620f", b="#171006", ac="#ffdc8f", luz=C["atencion"]),
}
# Luces de la portada: los tres colores que salen del prisma
LUCES_PRISMA = (C["colpensiones"], "#8b7cf2", C["fondo_privado"])  # luces decorativas, sin significado de dato


# ---------------------------------------------------------------------------
# Una tarjeta
# ---------------------------------------------------------------------------
def diapositiva(*partes: str, id: str, tema: str = "prisma", fuente: str = "", luces: tuple[str, ...] = (),
             acento: str | None = None, luz: str | None = None, angulo: int = 155) -> str:
    """Una tarjeta. `partes` son piezas de HTML que entran una tras otra; `fuente` va abajo, en letra pequeña.
    `id` identifica la tarjeta: si cambias un dato y aparece o desaparece otra, sigues viendo la misma."""
    t = dict(TEMAS[tema])
    t["ac"] = acento or t["ac"]
    t["luz"] = luz or t["luz"]
    manchas = "".join(f"<i class='wr-blob' style='--c:{c};--d:{k}'></i>" for k, c in enumerate(luces))
    estilo = f"--a:{t['a']};--b:{t['b']};--ac:{t['ac']};--luz:{t['luz']};--ang:{angulo}deg"
    pie = f"<div class='wr-src'>{fuente}</div>" if fuente else ""
    return (f"<section class='wr-card{' wr-luces' if luces else ''}' data-id='{escape(id)}' style='{estilo}'>{manchas}"
            f"<div class='wr-z'>{''.join(p for p in partes if p)}</div>{pie}</section>")


def columnas(izquierda: list[str], derecha: list[str]) -> str:
    """Dos columnas (en el celular quedan una debajo de la otra)."""
    return ("<div class='wr-dos'><div class='wr-col'>" + "".join(p for p in izquierda if p) + "</div>"
            "<div class='wr-col wr-col2'>" + "".join(p for p in derecha if p) + "</div></div>")


# ---------------------------------------------------------------------------
# Piezas de texto
# ---------------------------------------------------------------------------
def capitulo(texto: str) -> str:
    return f"<div class='wr-chap'>{escape(texto)}</div>"


def titulo(texto: str) -> str:
    return f"<h2 class='wr-h2'>{escape(texto)}</h2>"


def portada(texto: str) -> str:
    return f"<h1 class='wr-mega'>{texto}</h1>"


def gigante(valor: str, sub: str = "", tamano: str = "", degradado: bool = False) -> str:
    """El dato protagonista. tamano: "" (año, %), "medio" (plata) o "palabra"."""
    clases = " ".join(c for c in ("wr-giant", tamano, "wr-grad" if degradado else "") if c)
    return f"<div class='{clases}'>{escape(valor)}</div>" + (f"<div class='wr-giant-sub'>{sub}</div>" if sub else "")


def frase(texto: str) -> str:
    """Una frase corta (puede llevar <b>)."""
    return f"<p class='wr-txt'>{texto}</p>"


def chips(items: list[tuple[str, str]]) -> str:
    """Datos cortos en píldoras: un número grande y una etiqueta mínima."""
    return "<div class='wr-chips'>" + "".join(f"<span><b>{escape(v)}</b>{escape(t)}</span>" for v, t in items) + "</div>"


_ESTADOS = {"bien": (C["bien"], "ok"), "atencion": (C["atencion"], "alerta"), "mal": (C["mal"], "no"),
            "info": ("#b9b7af", "flecha"), "reloj": (C["atencion"], "reloj")}


def pildora(tipo: str, texto: str) -> str:
    """Estado con ícono y texto (nunca solo el color). tipo = bien | atencion | mal | info | reloj."""
    color, icono = _ESTADOS[tipo]
    return f"<div class='wr-pill' style='--c:{color}'>{ICONOS[icono]}{escape(texto)}</div>"


def externa() -> str:
    """Marca para lo que viene de internet y no de los documentos."""
    return "<span class='wr-ext'>Externa</span>"


# ---------------------------------------------------------------------------
# Dibujos simples (sin librerías de gráficas)
# ---------------------------------------------------------------------------
def cuadros(llenos: float, total: float, unidad: float, titulo_panel: str, leyenda: tuple[str, str]) -> str:
    """Pictograma: cada cuadro es `unidad` (p. ej. 50 semanas). Llenos = lo que llevas; vacíos = lo que falta."""
    n = max(1, round(total / unidad + 0.49))  # un cuadro más si sobra un pedazo
    columnas_ = min(13, n)
    piezas = []
    for k in range(n):
        p = (llenos - k * unidad) / unidad  # qué tanto de este cuadro está lleno
        if p >= 1:
            piezas.append(f"<i class='si' style='--i:{k}'></i>")
        elif p > 0.05:
            piezas.append(f"<i class='parte' style='--i:{k};--p:{p * 100:.0f}%'></i>")
        else:
            piezas.append(f"<i style='--i:{k}'></i>")
    clave = f"<i></i>{escape(leyenda[0])}" + (f"<i class='vacio'></i>{escape(leyenda[1])}" if leyenda[1] else "")
    return (f"<div class='wr-panel'><div class='wr-panel-t'>{titulo_panel}</div>"
            f"<div class='wr-cuadros' style='--cols:{columnas_}'>{''.join(piezas)}</div>"
            f"<div class='wr-key'>{clave}</div></div>")


def meta(valor: float, umbral: float, etiqueta_valor: str, etiqueta_umbral: str) -> str:
    """Barra de avance con una marca blanca en la meta (p. ej. semanas para la transición)."""
    tope = max(valor, umbral) * 1.18 or 1
    return (f"<div class='wr-track'><span class='fill' style='width:{min(valor / tope, 1) * 100:.1f}%'></span>"
            f"<span class='meta' style='left:{umbral / tope * 100:.1f}%'><span>{etiqueta_umbral}</span></span></div>"
            f"<div class='wr-track-lbl'>{etiqueta_valor}</div>")


def apilada(segmentos: list[tuple[str, float, str, str]]) -> str:
    """Una barra partida en pedazos. Cada segmento: (nombre, valor, color, valor en texto)."""
    segmentos = [s for s in segmentos if s[1] > 0]
    barra = "".join(f"<i style='flex:{v:.4f};background:{c};--i:{k}'></i>" for k, (_, v, c, _t) in enumerate(segmentos))
    leyenda_ = "".join(f"<span><i style='background:{c}'></i>{escape(n)} <b>{escape(t)}</b></span>"
                       for n, _v, c, t in segmentos)
    return f"<div class='wr-stack'>{barra}</div><div class='wr-legend'>{leyenda_}</div>"


def comparar(filas: list[tuple[str, float, str, str]], tope: float, diferencia: str = "") -> str:
    """Barras horizontales en la misma escala. Cada fila: (etiqueta, valor, color, valor en texto).
    Con `diferencia` (un texto), lo que le falta a la última fila para llegar al tope se dibuja punteado y
    lleva ese texto adentro si cabe."""
    html_ = []
    for k, (etiqueta, valor, color, texto) in enumerate(filas):
        ancho = min(valor / tope, 1) * 100 if tope else 0
        rotulo = f"<span>{escape(diferencia)}</span>" if 100 - ancho >= 28 else ""
        hueco = (f"<u style='left:calc({ancho:.1f}% + 3px);right:0'>{rotulo}</u>"
                 if diferencia and k == len(filas) - 1 and ancho < 99 else "")
        html_.append(f"<div class='wr-cmp-row'><span class='lbl'>{escape(etiqueta)}</span>"
                     f"<div class='wr-cmp-bar'><i style='width:{ancho:.1f}%;background:{color};--i:{k}'></i>{hueco}</div>"
                     f"<span class='val'>{escape(texto)}</span></div>")
    return f"<div class='wr-cmp'>{''.join(html_)}</div>"


def columnas_tiempo(valores: list[list[float]], colores: list[str], inicio: str, fin: str,
                    leyenda: list[tuple[str, str]] | None = None, alto: int = 170) -> str:
    """Columnas en el tiempo (p. ej. año a año). Cada columna puede tener varias partes apiladas."""
    tope = max(sum(v) for v in valores) or 1
    cols = "".join(
        f"<div style='--h:{max(sum(v) / tope * 100, 1.5):.1f}%;--i:{k}'>"
        + "".join(f"<i style='flex:{p:.4f};background:{colores[j]}'></i>" for j, p in enumerate(v) if p > 0) + "</div>"
        for k, v in enumerate(valores))
    ley = ("<div class='wr-legend'>" + "".join(f"<span><i style='background:{c}'></i>{escape(n)}</span>"
                                               for n, c in leyenda) + "</div>") if leyenda else ""
    return (f"<div class='wr-cols' style='height:{alto}px'>{cols}</div>"
            f"<div class='wr-axis'><span>{escape(inicio)}</span><span>{escape(fin)}</span></div>{ley}")


def lista(items: list[tuple[str, str, str]], nota: dict[int, str] | None = None) -> str:
    """Tarjetitas con ícono: (icono, título, texto). nota = {posición: texto pequeño (fuente)}."""
    nota = nota or {}
    return "<ul class='wr-lista'>" + "".join(
        f"<li style='--i:{k}'><span class='ico'>{ICONOS[ico]}</span><div><b>{escape(t)}</b><small>{x}</small>"
        + (f"<em>{nota[k]}</em>" if k in nota else "") + "</div></li>"
        for k, (ico, t, x) in enumerate(items)) + "</ul>"


def hijos(n: int, total: int = 3) -> str:
    return "<div class='wr-hijos'>" + "".join(
        f"<span class='{'' if k < n else 'off'}' style='--i:{k}'>{ICONOS['nino']}</span>" for k in range(total)) + "</div>"


def icono(nombre: str) -> str:
    return f"<div class='wr-icono'>{ICONOS[nombre]}</div>"


def versus(a: tuple[str, str, str], b: tuple[str, str, str], conector: str = "o") -> str:
    """Dos opciones lado a lado: (título, texto, color del borde)."""
    caja = lambda t, x, c: f"<div style='--c:{c}'><b>{escape(t)}</b><small>{escape(x)}</small></div>"
    return f"<div class='wr-vs'>{caja(*a)}<span>{escape(conector)}</span>{caja(*b)}</div>"


def pilares(items: list[tuple[str, str]]) -> str:
    """Columnas iguales con número, nombre y una línea (los pilares de la reforma)."""
    return "<div class='wr-pilares'>" + "".join(
        f"<div style='--i:{k}'><b>{k + 1}</b><strong>{escape(n)}</strong><small>{escape(x)}</small></div>"
        for k, (n, x) in enumerate(items)) + "</div>"


def hitos(items: list[tuple[str, str, str]]) -> str:
    """Línea de tiempo corta: (fecha, título, texto)."""
    return "<ol class='wr-hitos'>" + "".join(
        f"<li style='--i:{k}'><span>{escape(f)}</span><b>{escape(t)}</b><small>{x}</small></li>"
        for k, (f, t, x) in enumerate(items)) + "</ol>"


# ---------------------------------------------------------------------------
# Reproductor
# ---------------------------------------------------------------------------
def render(tarjetas: list[str], clave: str) -> str:
    """Documento HTML completo con todas las tarjetas, las barras de progreso y los controles."""
    tarjetas = [t for t in tarjetas if t]
    barras = "".join("<span><i></i></span>" for _ in tarjetas)
    js = JS.replace("__DUR__", str(DURACION_MS)).replace("__CLAVE__", json.dumps("prisma-resumen-" + clave))
    return f"""<!doctype html><html lang='es'><head><meta charset='utf-8'>
<meta name='viewport' content='width=device-width, initial-scale=1'>
<link href='https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&display=swap' rel='stylesheet'>
<style>{CSS.replace("__ALTO__", str(ALTO))}</style></head><body>
<div class='wr' id='wr' tabindex='0'>
  {''.join(tarjetas)}
  <div class='wr-bars'>{barras}</div>
  <div class='wr-ctrl'>
    <button id='wr-prev' aria-label='Anterior'>&#8249;</button>
    <span id='wr-count'>1 / {len(tarjetas)}</span>
    <button id='wr-play' aria-label='Pausar'></button>
    <button id='wr-next' aria-label='Siguiente'>&#8250;</button>
  </div>
</div>
<script>{js}</script></body></html>"""


def mostrar(tarjetas: list[str], clave: str, descripcion: str = "Resumen"):
    st.iframe(render(tarjetas, clave), height=ALTO + 4, alt=descripcion)


JS = """
const stage = document.getElementById('wr');
const slides = [...stage.querySelectorAll('.wr-card')];
const bars = [...stage.querySelectorAll('.wr-bars i')];
const playBtn = document.getElementById('wr-play'), count = document.getElementById('wr-count');
const DUR = __DUR__, KEY = __CLAVE__;
const PAUSA = "<svg width='14' height='14' viewBox='0 0 14 14'><rect x='2' y='1' width='3.5' height='12' rx='1' fill='currentColor'/><rect x='8.5' y='1' width='3.5' height='12' rx='1' fill='currentColor'/></svg>";
const PLAY = "<svg width='14' height='14' viewBox='0 0 14 14'><path d='M3 1.5v11l9.5-5.5z' fill='currentColor'/></svg>";
let i = 0, elapsed = 0, last = performance.now(), paused = false, holding = false, downAt = 0;

function save() {
  try { sessionStorage.setItem(KEY, JSON.stringify({id: slides[i].dataset.id, i: i, p: paused})); } catch (e) {}
}
function show(n) {
  i = Math.max(0, Math.min(n, slides.length - 1));
  slides.forEach((s, k) => s.classList.toggle('on', k === i));
  bars.forEach((b, k) => b.style.width = k < i ? '100%' : '0%');
  elapsed = 0; count.textContent = (i + 1) + ' / ' + slides.length; save();
}
function setPaused(p) {
  paused = p; playBtn.innerHTML = p ? PLAY : PAUSA;
  playBtn.setAttribute('aria-label', p ? 'Reproducir' : 'Pausar');
  stage.classList.toggle('paused', p); save();
}
function tick(now) {
  if (!paused && !holding) elapsed += now - last;
  last = now;
  const p = Math.min(elapsed / DUR, 1);
  bars[i].style.width = (p * 100) + '%';
  if (p >= 1 && !paused) { if (i < slides.length - 1) show(i + 1); else setPaused(true); }
  requestAnimationFrame(tick);
}
// Toque a la izquierda = anterior, a la derecha = siguiente, mantener presionado = pausa.
// Los enlaces de las fuentes y los botones no cuentan como toque.
const ignorar = e => e.target.closest('.wr-ctrl, a');
stage.addEventListener('pointerdown', e => {
  if (ignorar(e)) return;
  downAt = performance.now(); holding = true; stage.classList.add('paused');
});
stage.addEventListener('pointerup', e => {
  if (ignorar(e) || !holding) return;
  holding = false; stage.classList.toggle('paused', paused);
  if (performance.now() - downAt < 250) {
    const x = e.clientX - stage.getBoundingClientRect().left;
    if (x < stage.clientWidth * 0.3) show(i - 1);
    else if (i === slides.length - 1) { setPaused(false); show(0); }
    else show(i + 1);
  }
});
stage.addEventListener('pointerleave', () => { holding = false; stage.classList.toggle('paused', paused); });
document.getElementById('wr-prev').onclick = () => show(i - 1);
document.getElementById('wr-next').onclick = () => show(i + 1);
playBtn.onclick = () => {
  if (paused && i === slides.length - 1 && elapsed >= DUR) show(0);
  setPaused(!paused);
};
document.addEventListener('keydown', e => {
  if (e.key === 'ArrowRight') show(i + 1);
  else if (e.key === 'ArrowLeft') show(i - 1);
  else if (e.key === ' ') { e.preventDefault(); setPaused(!paused); }
});
// Si la página se redibuja (cambiaste un dato), sigue en la misma tarjeta. Con "reducir movimiento"
// activado en el sistema, empieza en pausa.
let guardado = {};
try { guardado = JSON.parse(sessionStorage.getItem(KEY) || '{}'); } catch (e) {}
const porId = slides.findIndex(s => s.dataset.id === guardado.id);
show(porId >= 0 ? porId : (guardado.i || 0));
setPaused(guardado.p !== undefined ? guardado.p : window.matchMedia('(prefers-reduced-motion: reduce)').matches);
requestAnimationFrame(tick);
"""

CSS = """
html,body{margin:0;background:transparent;}
.wr{position:relative;max-width:980px;height:__ALTO__px;margin:0 auto;border-radius:26px;overflow:hidden;
    font-family:Inter,system-ui,-apple-system,'Segoe UI',sans-serif;color:#fff;background:#0a0a0e;outline:none;
    user-select:none;-webkit-user-select:none;touch-action:manipulation;cursor:pointer;
    box-shadow:inset 0 0 0 1px rgba(255,255,255,.06);}
.wr *{box-sizing:border-box;}
.wr-card{position:absolute;inset:0;overflow:hidden;padding:54px clamp(22px,5.5vw,60px) 78px;
    display:flex;align-items:center;isolation:isolate;opacity:0;visibility:hidden;transform:scale(1.05);
    transition:opacity .5s ease,transform .75s cubic-bezier(.2,.7,.2,1),visibility .5s;
    background:linear-gradient(var(--ang),var(--a),var(--b) 72%);}
/* velo que asegura el contraste del texto blanco */
.wr-card::before{content:'';position:absolute;inset:0;z-index:-1;
    background:radial-gradient(110% 80% at 100% 0%,rgba(255,255,255,.09),transparent 55%),
               linear-gradient(180deg,rgba(0,0,0,0),rgba(0,0,0,.35));}
/* mancha de luz del color del tema */
.wr-card::after{content:'';position:absolute;width:52%;aspect-ratio:1;right:-14%;bottom:-34%;z-index:-1;border-radius:50%;
    background:var(--luz);opacity:.3;filter:blur(72px);animation:wr-float 14s ease-in-out infinite alternate;}
.wr-luces{background:#0a0a0e;}
.wr-luces::after{display:none;}
.wr-blob{position:absolute;z-index:-1;width:58%;aspect-ratio:1;border-radius:50%;background:var(--c);filter:blur(76px);
    opacity:.55;animation:wr-float 13s ease-in-out infinite alternate;animation-delay:calc(var(--d) * -4s);}
.wr-blob:nth-child(1){right:-16%;top:-38%;}
.wr-blob:nth-child(2){right:16%;bottom:-52%;}
.wr-blob:nth-child(3){left:-18%;bottom:-58%;}
.wr-z{position:relative;width:100%;}

/* texto */
.wr-chap{font-size:13px;font-weight:750;letter-spacing:.14em;text-transform:uppercase;color:var(--ac);margin-bottom:12px;}
.wr-mega{font-size:clamp(38px,6.6vw,72px);line-height:1;font-weight:900;letter-spacing:-.045em;margin:0 0 18px;padding:0;}
.wr-h2{font-size:clamp(26px,4vw,40px);line-height:1.08;font-weight:850;letter-spacing:-.03em;margin:0 0 12px;padding:0;color:#fff;}
.wr-giant{font-size:clamp(64px,12vw,124px);font-weight:900;line-height:.92;letter-spacing:-.06em;color:var(--ac);
    margin:2px 0 6px;font-variant-numeric:tabular-nums;text-shadow:0 6px 30px rgba(0,0,0,.25);}
.wr-giant.medio{font-size:clamp(44px,8.4vw,88px);letter-spacing:-.05em;}
.wr-giant.palabra{font-size:clamp(64px,11vw,116px);}
.wr-grad{background:linear-gradient(95deg,#9cc6ff 0%,#cfc5ff 50%,#ffbf9c 100%);-webkit-background-clip:text;
    background-clip:text;color:transparent;width:fit-content;text-shadow:none;}
.wr-giant-sub{font-size:clamp(18px,2.5vw,25px);font-weight:800;line-height:1.2;margin-bottom:14px;max-width:34ch;}
.wr-txt{font-size:clamp(15px,1.75vw,18px);line-height:1.45;margin:12px 0 0;max-width:54ch;color:rgba(255,255,255,.88);}
.wr-txt b{color:#fff;}
.wr-src{position:absolute;left:clamp(22px,5.5vw,60px);right:230px;bottom:24px;font-size:11.5px;line-height:1.4;
    color:rgba(255,255,255,.62);}
.wr-src a{color:rgba(255,255,255,.82);cursor:pointer;}
.wr-ext{display:inline-block;font-size:10px;font-weight:800;letter-spacing:.06em;text-transform:uppercase;color:#ffdc8f;
    border:1px solid rgba(255,220,143,.5);border-radius:5px;padding:0 5px;margin-right:5px;}

/* dos columnas */
.wr-dos{display:grid;grid-template-columns:1fr 1.05fr;gap:clamp(20px,4vw,48px);align-items:center;}

/* píldoras con datos */
.wr-chips{display:flex;flex-wrap:wrap;gap:10px;margin:12px 0 4px;}
.wr-chips span{display:flex;flex-direction:column;padding:10px 16px;border-radius:16px;background:rgba(0,0,0,.28);
    backdrop-filter:blur(6px);font-size:13px;color:rgba(255,255,255,.86);}
.wr-chips b{font-size:22px;font-weight:900;color:var(--ac);line-height:1.15;font-variant-numeric:tabular-nums;}

/* estado: ícono + texto */
.wr-pill{display:inline-flex;align-items:center;gap:8px;padding:7px 14px 7px 10px;border-radius:999px;font-size:14px;
    font-weight:700;background:rgba(0,0,0,.32);border:1px solid color-mix(in srgb,var(--c) 60%,transparent);
    width:fit-content;margin-top:4px;}
.wr-pill svg{color:var(--c);width:18px;height:18px;flex:none;}

/* pictograma de cuadros */
.wr-panel{padding:20px 22px;border-radius:22px;background:rgba(0,0,0,.26);backdrop-filter:blur(8px);}
.wr-panel-t{font-size:13.5px;font-weight:700;color:rgba(255,255,255,.88);}
.wr-cuadros{display:grid;grid-template-columns:repeat(var(--cols),24px);gap:6px;margin:14px 0 14px;}
.wr-cuadros i{width:24px;height:24px;border-radius:7px;background:rgba(255,255,255,.07);
    box-shadow:inset 0 0 0 1.5px rgba(255,255,255,.3);}
.wr-cuadros i.si{background:var(--ac);box-shadow:none;}
.wr-cuadros i.parte{background:linear-gradient(90deg,var(--ac) var(--p),rgba(255,255,255,.07) var(--p));}
.wr-card.on .wr-cuadros i{animation:wr-pop .45s cubic-bezier(.2,.9,.3,1.3) both;animation-delay:calc(var(--i) * 28ms + .5s);}
.wr-key{font-size:12.5px;color:rgba(255,255,255,.78);display:flex;align-items:center;gap:8px;flex-wrap:wrap;}
.wr-key i{display:inline-block;width:12px;height:12px;border-radius:4px;background:var(--ac);margin-left:6px;}
.wr-key i:first-child{margin-left:0;}
.wr-key i.vacio{background:rgba(255,255,255,.07);box-shadow:inset 0 0 0 1.5px rgba(255,255,255,.35);}

/* barra con meta */
.wr-track{position:relative;height:18px;border-radius:999px;background:rgba(255,255,255,.13);margin:40px 0 10px;
    max-width:640px;}
.wr-track .fill{position:absolute;inset:0 auto 0 0;border-radius:999px;background:var(--ac);transform-origin:left;}
.wr-card.on .wr-track .fill{animation:wr-grow 1.1s cubic-bezier(.2,.8,.2,1) .4s both;}
.wr-track .meta{position:absolute;top:-9px;bottom:-9px;width:3px;margin-left:-1.5px;border-radius:2px;background:#fff;
    box-shadow:0 0 0 2px rgba(0,0,0,.35);}
.wr-track .meta span{position:absolute;bottom:calc(100% + 6px);left:50%;transform:translateX(-50%);white-space:nowrap;
    font-size:13px;font-weight:750;}
.wr-track-lbl{max-width:640px;font-size:14px;color:rgba(255,255,255,.85);}
.wr-track-lbl b{color:var(--ac);}

/* barra partida */
.wr-stack{display:flex;gap:3px;height:28px;max-width:700px;margin:18px 0 12px;}
.wr-stack i{border-radius:7px;transform-origin:left;min-width:8px;}
.wr-card.on .wr-stack i{animation:wr-grow .9s cubic-bezier(.2,.8,.2,1) both;animation-delay:calc(var(--i) * 140ms + .4s);}
.wr-legend{display:flex;flex-wrap:wrap;gap:8px 20px;font-size:13.5px;color:rgba(255,255,255,.85);}
.wr-legend span{display:flex;align-items:center;gap:8px;}
.wr-legend i{width:12px;height:12px;border-radius:4px;flex:none;}
.wr-legend b{color:#fff;font-variant-numeric:tabular-nums;}

/* barras para comparar */
.wr-cmp{display:flex;flex-direction:column;gap:14px;max-width:720px;margin:20px 0 6px;}
.wr-cmp-row{display:grid;grid-template-columns:104px 1fr 116px;gap:14px;align-items:center;font-size:14px;}
.wr-cmp-row .lbl{font-weight:650;color:rgba(255,255,255,.85);}
.wr-cmp-row .val{font-weight:800;text-align:right;font-variant-numeric:tabular-nums;}
.wr-cmp-bar{position:relative;height:24px;}
.wr-cmp-bar i{position:absolute;inset:0 auto 0 0;border-radius:7px;transform-origin:left;}
.wr-cmp-bar u{position:absolute;top:0;bottom:0;border-radius:7px;border:1.5px dashed rgba(255,255,255,.6);
    display:flex;align-items:center;justify-content:center;text-decoration:none;}
.wr-cmp-bar u span{font-size:12px;font-weight:700;color:rgba(255,255,255,.85);white-space:nowrap;}
.wr-card.on .wr-cmp-bar i{animation:wr-grow .9s cubic-bezier(.2,.8,.2,1) both;animation-delay:calc(var(--i) * 160ms + .4s);}
.wr-card.on .wr-cmp-bar u{animation:wr-fade .6s ease 1.2s both;}

/* columnas en el tiempo */
.wr-cols{display:flex;align-items:flex-end;gap:4px;max-width:760px;margin:16px 0 8px;}
.wr-cols > div{flex:1;height:var(--h);display:flex;flex-direction:column-reverse;gap:2px;transform-origin:bottom;}
.wr-cols > div i{border-radius:3px;min-height:2px;}
.wr-card.on .wr-cols > div{animation:wr-rise .7s cubic-bezier(.2,.8,.2,1) both;animation-delay:calc(var(--i) * 30ms + .35s);}
.wr-axis{display:flex;justify-content:space-between;max-width:760px;font-size:12.5px;color:rgba(255,255,255,.7);
    margin-bottom:10px;}

/* tarjetitas con ícono */
.wr-lista{list-style:none;margin:6px 0 0;padding:0;display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));
    gap:12px;}
.wr-lista li{display:flex;gap:14px;align-items:flex-start;padding:15px 17px;border-radius:18px;background:rgba(0,0,0,.28);
    backdrop-filter:blur(6px);}
.wr-lista .ico{flex:none;width:40px;height:40px;border-radius:12px;display:grid;place-items:center;color:var(--ac);
    background:rgba(255,255,255,.09);}
.wr-lista b{display:block;font-size:16px;font-weight:800;letter-spacing:-.01em;line-height:1.25;}
.wr-lista small{display:block;font-size:13.5px;line-height:1.4;color:rgba(255,255,255,.8);margin-top:4px;}
.wr-lista em{display:block;font-style:normal;font-size:11.5px;color:rgba(255,255,255,.58);margin-top:6px;}
.wr-lista em a{color:rgba(255,255,255,.8);}
.wr-card.on .wr-lista li{animation:wr-in .6s cubic-bezier(.2,.7,.2,1) both;animation-delay:calc(var(--i) * 110ms + .3s);}

/* hijos */
.wr-hijos{display:flex;gap:12px;margin:4px 0 16px;}
.wr-hijos span{width:62px;height:62px;border-radius:18px;display:grid;place-items:center;background:var(--ac);color:#1d1405;}
.wr-hijos span.off{background:rgba(255,255,255,.07);color:rgba(255,255,255,.4);box-shadow:inset 0 0 0 1.5px rgba(255,255,255,.25);}
.wr-hijos svg{width:32px;height:32px;}
.wr-card.on .wr-hijos span{animation:wr-pop .5s cubic-bezier(.2,.9,.3,1.3) both;animation-delay:calc(var(--i) * 120ms + .4s);}

/* ícono grande */
.wr-icono{width:84px;height:84px;border-radius:26px;display:grid;place-items:center;background:rgba(255,255,255,.1);
    color:var(--ac);margin-bottom:18px;}
.wr-icono svg{width:44px;height:44px;}

/* dos opciones */
.wr-vs{display:flex;align-items:center;gap:14px;flex-wrap:wrap;margin:14px 0 6px;}
.wr-vs div{padding:16px 18px;border-radius:18px;background:rgba(0,0,0,.3);border:2px solid var(--c);min-width:220px;}
.wr-vs b{display:block;font-size:18px;font-weight:850;}
.wr-vs small{font-size:13.5px;color:rgba(255,255,255,.78);}
.wr-vs > span{font-weight:900;font-size:20px;color:rgba(255,255,255,.7);}

/* pilares */
.wr-pilares{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;max-width:820px;margin:14px 0 6px;}
.wr-pilares div{min-height:170px;border-radius:18px 18px 8px 8px;background:rgba(0,0,0,.28);
    border:1px solid rgba(255,255,255,.16);display:flex;flex-direction:column;justify-content:flex-end;gap:4px;padding:14px;}
.wr-pilares b{font-size:26px;font-weight:900;color:var(--ac);line-height:1;}
.wr-pilares strong{font-size:16px;font-weight:850;}
.wr-pilares small{font-size:12.5px;line-height:1.35;color:rgba(255,255,255,.78);}
.wr-card.on .wr-pilares div{animation:wr-rise .7s cubic-bezier(.2,.8,.2,1) both;animation-delay:calc(var(--i) * 120ms + .35s);}

/* línea de tiempo corta */
.wr-hitos{list-style:none;margin:8px 0 0;padding:0 0 0 24px;position:relative;display:flex;flex-direction:column;
    gap:16px;max-width:720px;}
.wr-hitos:before{content:'';position:absolute;left:5px;top:8px;bottom:8px;width:2px;background:rgba(255,255,255,.3);}
.wr-hitos li{position:relative;}
.wr-hitos li:before{content:'';position:absolute;left:-24px;top:4px;width:12px;height:12px;border-radius:50%;
    background:var(--ac);box-shadow:0 0 0 3px rgba(0,0,0,.35);}
.wr-hitos span{font-size:12px;font-weight:800;letter-spacing:.08em;text-transform:uppercase;color:var(--ac);}
.wr-hitos b{display:block;font-size:17px;font-weight:800;margin-top:1px;}
.wr-hitos small{display:block;font-size:13.5px;color:rgba(255,255,255,.8);line-height:1.4;}
.wr-card.on .wr-hitos li{animation:wr-in .6s cubic-bezier(.2,.7,.2,1) both;animation-delay:calc(var(--i) * 150ms + .3s);}

/* movimiento */
@keyframes wr-float{from{transform:translate(0,0) scale(1);}to{transform:translate(8%,-6%) scale(1.12);}}
@keyframes wr-grow{from{transform:scaleX(0);}to{transform:scaleX(1);}}
@keyframes wr-rise{from{transform:scaleY(0);}to{transform:scaleY(1);}}
@keyframes wr-pop{from{opacity:0;transform:scale(.5);}to{opacity:1;transform:scale(1);}}
@keyframes wr-fade{from{opacity:0;}to{opacity:1;}}
@keyframes wr-in{from{opacity:0;transform:translateY(24px);}to{opacity:1;transform:none;}}
/* tarjeta activa: lo de adentro entra en orden */
.wr-card.on{opacity:1;visibility:visible;transform:none;z-index:1;}
.wr-card.on .wr-z > *,.wr-card.on .wr-col > *{animation:wr-in .7s cubic-bezier(.2,.7,.2,1) both;}
.wr-card.on .wr-z > .wr-dos{animation:none;}
.wr-card.on :is(.wr-z,.wr-col) > :nth-child(2){animation-delay:.12s;}
.wr-card.on :is(.wr-z,.wr-col) > :nth-child(3){animation-delay:.24s;}
.wr-card.on :is(.wr-z,.wr-col) > :nth-child(4){animation-delay:.38s;}
.wr-card.on :is(.wr-z,.wr-col) > :nth-child(5){animation-delay:.52s;}
.wr-card.on :is(.wr-z,.wr-col) > :nth-child(n+6){animation-delay:.66s;}
.wr-card.on .wr-col2 > *{animation-delay:.45s !important;}
.wr-card.on .wr-src{animation:wr-fade .8s ease .6s both;}
/* en pausa solo se congela lo decorativo; el contenido siempre termina de aparecer */
.wr.paused .wr-blob,.wr.paused .wr-card::after{animation-play-state:paused;}
/* barras de progreso y controles */
.wr-bars{position:absolute;z-index:5;top:16px;left:20px;right:20px;display:flex;gap:5px;pointer-events:none;}
.wr-bars span{flex:1;height:4px;border-radius:99px;background:rgba(255,255,255,.28);overflow:hidden;}
.wr-bars i{display:block;height:100%;width:0;background:#fff;border-radius:99px;}
.wr-ctrl{position:absolute;z-index:5;right:18px;bottom:16px;display:flex;align-items:center;gap:8px;cursor:default;}
.wr-ctrl button{width:38px;height:38px;border-radius:50%;border:0;cursor:pointer;color:#fff;font-size:20px;line-height:1;
    background:rgba(0,0,0,.38);backdrop-filter:blur(6px);display:grid;place-items:center;font-family:inherit;}
.wr-ctrl button:hover{background:rgba(0,0,0,.6);}
.wr-ctrl button:focus-visible{outline:2px solid #fff;outline-offset:2px;}
#wr-count{font-size:12px;font-weight:700;opacity:.85;min-width:44px;text-align:center;font-variant-numeric:tabular-nums;}
@media (max-width:700px){
  .wr{border-radius:20px;}
  .wr-card{padding:46px 20px 104px;align-items:flex-start;}
  .wr-dos{grid-template-columns:1fr;gap:14px;}
  .wr-src{right:20px;bottom:64px;font-size:10.5px;}
  .wr-giant{font-size:58px;}
  .wr-giant.medio{font-size:40px;}
  .wr-giant-sub{font-size:17px;margin-bottom:8px;}
  .wr-txt{font-size:14.5px;margin-top:8px;}
  .wr-chips span{padding:8px 12px;}
  .wr-chips b{font-size:18px;}
  .wr-cuadros{grid-template-columns:repeat(var(--cols),18px);gap:4px;}
  .wr-cuadros i{width:18px;height:18px;border-radius:5px;}
  .wr-panel{padding:14px;}
  .wr-cmp-row{grid-template-columns:74px 1fr 92px;gap:8px;font-size:12.5px;}
  .wr-lista{gap:8px;}
  .wr-lista li{padding:10px 12px;gap:10px;}
  .wr-lista .ico{width:32px;height:32px;}
  .wr-lista b{font-size:14.5px;}
  .wr-lista small{font-size:12.5px;}
  .wr-pilares{grid-template-columns:1fr 1fr;}
  .wr-pilares div{min-height:0;}
  .wr-hijos span{width:48px;height:48px;}
}
@media (prefers-reduced-motion:reduce){.wr *{animation:none!important;transition:none!important;}}
"""
