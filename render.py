"""Compone el vídeo vertical 1080×1920 del resorte vs péndulo y sintetiza audio CC0 1.0."""

from functools import lru_cache
import io
import json
import math
from pathlib import Path
import subprocess
import tokenize
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from periodo_mas import (
    G,
    K_RESORTE,
    L_BASE,
    L_DOBLE,
    MASA_4X,
    MASA_BASE,
    THETA0_DEG,
    X0,
    extraer_fragmento_codigo,
    simular,
)

RAIZ = Path(__file__).resolve().parent
VIDEO = RAIZ / "video"
ANCHO, ALTO, FPS, DURACION = 1080, 1920, 30, 45
TOTAL_CUADROS = FPS * DURACION

# Paleta oscura de física clásica + identidad Reox Lab
FONDO = "#060912"
PANEL = "#0d1522"
PANEL_OSC = "#09101b"
BORDE = "#25364d"
REJILLA = "#1c2a3b"
CLARO = "#f4f7fb"
SUAVE = "#b4c5d8"
ORO = "#ffd257"
ORO_OSC = "#9b7018"
ORO_LUZ = "#fff1b8"
TURQUESA = "#2dd4c8"
TURQUESA_LUZ = "#7ef2e8"
TURQUESA_OSC = "#147d76"
COBRE = "#d97b3e"
COBRE_LUZ = "#f5aa6e"
COBRE_OSC = "#7d3d18"
PLATA = "#b9c7d9"
PLATA_OSC = "#5f7087"
ROJO = "#ff596d"
TEAL = "#64e9d8"

SIM = simular()
LINEAS_CODIGO = extraer_fragmento_codigo()

LOGO = Image.open(RAIZ / "assets/logo-v2.png").convert("RGBA")
LOGO.thumbnail((84, 84), Image.Resampling.LANCZOS)


@lru_cache(maxsize=64)
def fuente(tam, estilo="regular"):
    """Carga una fuente TrueType DejaVu del tamaño y estilo solicitados."""
    rutas = {
        "regular": "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "bold": "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "serif": "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
        "serif_bold": "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
        "mono": "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
        "mono_bold": "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
    }
    return ImageFont.truetype(rutas[estilo], tam)


def decimal(valor, cifras=2):
    """Formatea un número con coma decimal española."""
    return f"{valor:.{cifras}f}".replace(".", ",")


def texto(d, x, y, cadena, tam, color=CLARO, estilo="regular", ancla="lt"):
    """Dibuja texto con el anclaje PIL especificado."""
    d.text((x, y), str(cadena), font=fuente(tam, estilo), fill=color, anchor=ancla)


def dibujar_formula(d, x, y, radicando, tam=36, color=CLARO, ancla="rt"):
    """Dibuja T = 2π√(radicando) con tipografía serif limpia."""
    txt = f"T = 2π√({radicando})"
    d.text((x, y), txt, font=fuente(tam, "serif_bold"), fill=color, anchor=ancla)


def _crear_base():
    """Prepara el lienzo base con logo v2 en cabecera y pastilla «Simulado con Python»."""
    img = Image.new("RGB", (ANCHO, ALTO), FONDO)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((50, 32, 138, 120), radius=14, fill="#0b0910", outline="#3c3020", width=2)
    img.paste(LOGO, (52, 34), LOGO)
    texto(d, 154, 54, "REOX LAB", 34, ORO, "bold", "lt")
    texto(d, 1028, 76, "Movimiento armónico simple", 23, SUAVE, "regular", "rm")
    d.line((52, 134, 1028, 134), fill=BORDE, width=2)
    # Pastilla «Simulado con Python» visible en todas las fases
    d.rounded_rectangle((52, 148, 392, 192), radius=22, fill="#101c2d", outline="#2e4561", width=2)
    texto(d, 222, 170, "Simulado con Python", 22, SUAVE, "bold", "mm")
    return img


BASE = _crear_base()


def _medir_periodo_en_vivo(t_actual):
    """Devuelve el periodo medido en vivo (s) de resorte y péndulo en el tramo del vídeo."""
    t_res = SIM.medidas["T_resorte_medido_s"]
    if t_actual < 10.0:
        return t_res, SIM.medidas["T_pendulo_base_medido_s"]
    # Tras duplicar l en t = 10,0 s, mide con cruces reales acumulados en t >= 10,0 s
    idx_ini = 1000
    idx_fin = min(len(SIM.t_video) - 1, round(t_actual * 100))
    if idx_fin <= idx_ini + 2:
        return t_res, None
    th_seg = SIM.th_video[idx_ini:idx_fin + 1]
    t_seg = SIM.t_video[idx_ini:idx_fin + 1]
    cruces = []
    for i in range(len(th_seg) - 1):
        y0, y1 = th_seg[i], th_seg[i + 1]
        if (y0 > 0.0 >= y1) or (y0 < 0.0 <= y1):
            frac = abs(y0) / (abs(y0) + abs(y1) + 1e-12)
            cruces.append(float(t_seg[i] + frac * (t_seg[i + 1] - t_seg[i])))
    if len(cruces) >= 2:
        # Cada par de cruces consecutivos equivale a un semiperiodo T/2
        semiperiodos = np.diff(cruces)
        return t_res, 2.0 * float(np.mean(semiperiodos))
    return t_res, None


def dibujar_resorte(d, caja, x_m, t_medido, compacto=False):
    """Dibuja el sistema masa-resorte horizontal con fórmula y periodo medido."""
    x0, y0, x1, y1 = caja
    pw, ph = x1 - x0, y1 - y0
    d.rounded_rectangle(caja, radius=24, fill=PANEL_OSC, outline=BORDE, width=2)

    # Rejilla sutil
    for gx in range(x0 + 80, x1 - 40, 90):
        d.line((gx, y0 + 20, gx, y1 - 20), fill="#121d2b", width=1)

    # Cabecera del panel: etiqueta, parámetros, fórmula y contador de periodo medido
    tam_tit = 24 if compacto else 27
    texto(d, x0 + 28, y0 + 22, "RESORTE HORIZONTAL", tam_tit, TURQUESA_LUZ, "bold", "lt")
    texto(
        d, x0 + 28, y0 + (54 if compacto else 58),
        f"m = {decimal(MASA_BASE, 3)} kg  ·  k = {decimal(K_RESORTE, 3)} N/m  ·  x₀ = {decimal(X0, 2)} m",
        20 if compacto else 22, SUAVE, "regular", "lt",
    )
    dibujar_formula(d, x1 - 28, y0 + 22, "m/k", tam=30 if compacto else 35, color=CLARO, ancla="rt")

    # Pastilla del periodo medido en vivo
    badge_w = 262 if compacto else 284
    badge_h = 44 if compacto else 50
    bx1, by0 = x1 - 24, y0 + (68 if compacto else 74)
    bx0, by1 = bx1 - badge_w, by0 + badge_h
    d.rounded_rectangle((bx0, by0, bx1, by1), radius=14, fill="#0d2329", outline=TURQUESA, width=2)
    texto(
        d, 0.5 * (bx0 + bx1), 0.5 * (by0 + by1),
        f"T medido = {decimal(t_medido, 2)} s",
        24 if compacto else 27, TURQUESA_LUZ, "bold", "mm",
    )

    # Geometría física del resorte sobre plataforma plateada con patas doradas
    plat_y = y1 - (92 if compacto else 118)
    plat_x0 = x0 + 70
    plat_x1 = x1 - 70
    ancla_x = x0 + 112
    x_eq = x0 + 0.58 * pw
    escala_x = (0.20 * pw) / X0  # +-0,20 m ocupa +-20 % del ancho del panel
    bloque_cx = x_eq + x_m * escala_x

    lado = 88 if compacto else 112
    bloque_izq = bloque_cx - 0.5 * lado
    bloque_der = bloque_cx + 0.5 * lado
    bloque_top = plat_y - lado
    eje_resorte_y = plat_y - 0.5 * lado

    # Patas doradas y plataforma plateada
    for px_pata in (plat_x0 + 48, plat_x1 - 48):
        d.rectangle((px_pata - 10, plat_y + 16, px_pata + 10, plat_y + 56), fill=ORO_OSC, outline=ORO, width=2)
        d.rounded_rectangle((px_pata - 24, plat_y + 52, px_pata + 24, plat_y + 66), radius=5, fill=ORO)
    d.rounded_rectangle((plat_x0, plat_y, plat_x1, plat_y + 18), radius=7, fill=PLATA, outline=PLATA_OSC, width=2)

    # Marca de equilibrio x = 0 sobre la plataforma
    d.line((x_eq, plat_y - 10, x_eq, plat_y + 26), fill=TURQUESA, width=2)
    texto(d, x_eq, plat_y + 32, "x = 0", 19, SUAVE, "regular", "mt")

    # Placa metálica izquierda (anclaje del resorte)
    d.rounded_rectangle(
        (ancla_x - 32, eje_resorte_y - 78, ancla_x, plat_y),
        radius=6, fill="#738399", outline=PLATA, width=2,
    )
    for by in (eje_resorte_y - 54, eje_resorte_y + 26):
        d.ellipse((ancla_x - 22, by - 5, ancla_x - 12, by + 5), fill=ORO)

    # Resorte helicoidal de cobre (tramos traseros oscuros + tramos frontales brillantes)
    s_ini = ancla_x + 12
    s_fin = bloque_izq - 10
    d.line((ancla_x, eje_resorte_y, s_ini, eje_resorte_y), fill=COBRE_LUZ, width=6)
    d.line((s_fin, eje_resorte_y, bloque_izq, eje_resorte_y), fill=COBRE_LUZ, width=6)
    n_espiras = 11
    radio_y = 28 if compacto else 34
    n_pts = n_espiras * 14
    xs_h = []
    ys_h = []
    zs_h = []
    for i in range(n_pts + 1):
        u = i / n_pts
        ang = u * n_espiras * 2.0 * math.pi
        px_h = s_ini + u * (s_fin - s_ini) + 5.0 * math.sin(ang)
        py_h = eje_resorte_y + radio_y * math.sin(ang)
        pz_h = math.cos(ang)
        xs_h.append(px_h)
        ys_h.append(py_h)
        zs_h.append(pz_h)

    # Paso 1: segmentos posteriores (cobre oscuro); paso 2: segmentos frontales (cobre claro)
    for frente in (False, True):
        col = COBRE_LUZ if frente else COBRE_OSC
        grosor = 7 if frente else 6
        for i in range(n_pts):
            if (zs_h[i] >= 0.0) == frente:
                d.line((xs_h[i], ys_h[i], xs_h[i + 1], ys_h[i + 1]), fill=col, width=grosor)

    # Bloque cúbico turquesa con bisel 3D
    prof = 16 if compacto else 20
    # Cara superior e izquierda/derecha en perspectiva leve
    d.polygon(
        [
            (bloque_izq, bloque_top),
            (bloque_izq + prof, bloque_top - prof),
            (bloque_der + prof, bloque_top - prof),
            (bloque_der, bloque_top),
        ],
        fill=TURQUESA_LUZ,
    )
    d.polygon(
        [
            (bloque_der, bloque_top),
            (bloque_der + prof, bloque_top - prof),
            (bloque_der + prof, plat_y - prof),
            (bloque_der, plat_y),
        ],
        fill=TURQUESA_OSC,
    )
    d.rectangle((bloque_izq, bloque_top, bloque_der, plat_y), fill=TURQUESA, outline=TURQUESA_LUZ, width=2)
    texto(d, bloque_cx, eje_resorte_y, "m", 28 if compacto else 32, "#061518", "bold", "mm")


def dibujar_pendulo(d, caja, th_rad, l_actual, t_medido, compacto=False):
    """Dibuja el péndulo simple (soporte L invertida, hilo, esfera dorada y arco)."""
    x0, y0, x1, y1 = caja
    pw, ph = x1 - x0, y1 - y0
    d.rounded_rectangle(caja, radius=24, fill=PANEL_OSC, outline=BORDE, width=2)

    for gx in range(x0 + 80, x1 - 40, 90):
        d.line((gx, y0 + 20, gx, y1 - 20), fill="#121d2b", width=1)

    tam_tit = 24 if compacto else 27
    texto(d, x0 + 28, y0 + 22, "PÉNDULO SIMPLE", tam_tit, ORO, "bold", "lt")
    factor_l = " (×2)" if l_actual > 1.5 else ""
    texto(
        d, x0 + 28, y0 + (54 if compacto else 58),
        f"l = {decimal(l_actual, 3)} m{factor_l}  ·  g = {decimal(G, 2)} m/s²  ·  θ₀ = {decimal(THETA0_DEG, 0)}°",
        20 if compacto else 22, SUAVE, "regular", "lt",
    )
    dibujar_formula(d, x1 - 28, y0 + 22, "l/g", tam=30 if compacto else 35, color=CLARO, ancla="rt")

    badge_w = 262 if compacto else 284
    badge_h = 44 if compacto else 50
    bx1, by0 = x1 - 24, y0 + (68 if compacto else 74)
    bx0, by1 = bx1 - badge_w, by0 + badge_h
    d.rounded_rectangle((bx0, by0, bx1, by1), radius=14, fill="#221b0c", outline=ORO, width=2)
    txt_t = f"T medido = {decimal(t_medido, 2)} s" if t_medido is not None else "Midiendo periodo…"
    texto(
        d, 0.5 * (bx0 + bx1), 0.5 * (by0 + by1),
        txt_t,
        24 if compacto else 27, ORO, "bold", "mm",
    )

    # Soporte en L invertida con el mismo encuadre para l_base y l_doble
    pivot_x = x0 + 0.54 * pw
    pivot_y = y0 + (142 if compacto else 166)
    base_y = y1 - (34 if compacto else 42)
    poste_x = x0 + 0.16 * pw

    # Base, poste vertical y brazo horizontal del soporte
    d.rounded_rectangle((poste_x - 42, base_y - 14, poste_x + 42, base_y + 4), radius=6, fill="#4c5c70", outline=PLATA, width=2)
    d.rectangle((poste_x - 10, pivot_y - 10, poste_x + 10, base_y - 14), fill="#607187", outline=PLATA, width=2)
    d.rounded_rectangle((poste_x - 12, pivot_y - 16, pivot_x + 26, pivot_y + 4), radius=6, fill="#708299", outline=PLATA, width=2)
    d.ellipse((pivot_x - 8, pivot_y - 8, pivot_x + 8, pivot_y + 8), fill=ORO, outline=CLARO, width=1)

    # Escala fija: l_base = 0,994 m -> L_px_base; l_doble = 1,988 m -> 2 * L_px_base
    l_px_base = 136 if compacto else 208
    l_px = l_px_base * (l_actual / L_BASE)

    # Línea de equilibrio vertical θ = 0°
    d.line((pivot_x, pivot_y + 10, pivot_x, pivot_y + l_px + 34), fill="#2b3d54", width=2)

    # Arco discontinuo de trayectoria entre -θ0 y +θ0 con guías sutiles en los extremos
    max_ang = math.radians(THETA0_DEG)
    for ext_ang in (-max_ang, max_ang):
        d.line(
            (pivot_x, pivot_y, pivot_x + l_px * math.sin(ext_ang), pivot_y + l_px * math.cos(ext_ang)),
            fill="#1f2d40", width=2,
        )
    n_seg = 9
    for i in range(n_seg):
        if i % 2 == 0:
            a0 = -max_ang + (2.0 * max_ang) * i / n_seg
            a1 = -max_ang + (2.0 * max_ang) * (i + 1) / n_seg
            p0 = (pivot_x + l_px * math.sin(a0), pivot_y + l_px * math.cos(a0))
            p1 = (pivot_x + l_px * math.sin(a1), pivot_y + l_px * math.cos(a1))
            d.line((p0, p1), fill="#8aa2bd", width=3)

    # Etiqueta del largo del hilo al costado del soporte
    texto(d, poste_x + 28, pivot_y + 0.5 * l_px, f"l = {decimal(l_actual, 3)} m", 22, SUAVE, "bold", "lm")

    # Hilo fino y esfera dorada
    esf_x = pivot_x + l_px * math.sin(th_rad)
    esf_y = pivot_y + l_px * math.cos(th_rad)
    d.line((pivot_x, pivot_y, esf_x, esf_y), fill=PLATA, width=3)

    r_esf = 24 if compacto else 30
    d.ellipse((esf_x - r_esf, esf_y - r_esf, esf_x + r_esf, esf_y + r_esf), fill=ORO_OSC, outline=ORO, width=2)
    d.ellipse(
        (esf_x - r_esf + 3, esf_y - r_esf + 3, esf_x + r_esf - 5, esf_y + r_esf - 5),
        fill=ORO,
    )
    d.ellipse(
        (esf_x - r_esf * 0.45, esf_y - r_esf * 0.55, esf_x + r_esf * 0.1, esf_y - r_esf * 0.05),
        fill=ORO_LUZ,
    )


def dibujar_marca_tiempo(d, caja, t_act, t_win0, t_win1, cruces_res, cruces_pen, titulo_izq="Marca de tiempo común", nota_der=""):
    """Dibuja la barra temporal compartida con los cruces por cero de ambos sistemas."""
    x0, y0, x1, y1 = caja
    d.rounded_rectangle(caja, radius=18, fill=PANEL, outline=BORDE, width=2)

    gx0, gx1 = x0 + 30, x1 - 30
    gy_mid = y0 + round(0.55 * (y1 - y0))

    texto(d, gx0, y0 + 13, titulo_izq, 22, CLARO, "bold", "lt")
    if nota_der:
        texto(d, gx1, y0 + 13, nota_der, 21, ORO, "bold", "rt")

    # Eje común
    d.line((gx0, gy_mid, gx1, gy_mid), fill="#4a5f7a", width=3)
    span = max(1e-6, t_win1 - t_win0)

    def map_t(tv):
        return gx0 + (tv - t_win0) / span * (gx1 - gx0)

    # Marcas de segundos enteros sin solapar el cursor
    t_entero_ini = math.ceil(t_win0)
    t_entero_fin = math.floor(t_win1)
    for sec in range(t_entero_ini, t_entero_fin + 1):
        px = map_t(sec)
        d.line((px, gy_mid - 5, px, gy_mid + 5), fill="#607692", width=2)
        if (sec - t_entero_ini) % 2 == 0 or span <= 6.0:
            lbl = f"{sec - int(t_win0)}s" if abs(t_win0 - 0.0) < 1e-6 and span == 12.0 else f"{sec}s"
            texto(d, px, y1 - 8, lbl, 16, SUAVE, "regular", "mb")

    # Cruces por cero ocurridos hasta t_act: arriba turquesa (resorte), abajo dorado (péndulo)
    for tc in cruces_res:
        if t_win0 <= tc <= t_act:
            px = map_t(tc)
            d.line((px, gy_mid - 14, px, gy_mid - 2), fill=TURQUESA_LUZ, width=4)
    for tc in cruces_pen:
        if t_win0 <= tc <= t_act:
            px = map_t(tc)
            d.line((px, gy_mid + 2, px, gy_mid + 14), fill=ORO, width=4)

    # Cursor temporal actual
    if t_win0 <= t_act <= t_win1:
        px_a = map_t(t_act)
        d.line((px_a, gy_mid - 16, px_a, gy_mid + 16), fill=CLARO, width=3)
        d.ellipse((px_a - 5, gy_mid - 5, px_a + 5, gy_mid + 5), fill=ROJO)


def _cruces_en_tramo(ts, ys):
    """Extrae instantes de cruce por cero en una serie temporal discreta."""
    cruces = []
    dt = ts[1] - ts[0]
    for i in range(len(ys) - 1):
        y0, y1 = ys[i], ys[i + 1]
        if (y0 > 0.0 >= y1) or (y0 < 0.0 <= y1):
            frac = abs(y0) / (abs(y0) + abs(y1) + 1e-12)
            cruces.append(float(ts[i] + frac * dt))
    return cruces


CRUCES_RES_VID = _cruces_en_tramo(SIM.t_video, SIM.x_video)
CRUCES_PEN_VID = _cruces_en_tramo(SIM.t_video, SIM.th_video)
CRUCES_RES_CONTRASTE = SIM.medidas["cruces_resorte_contraste_s"]
CRUCES_PEN_CONTRASTE = SIM.medidas["cruces_pendulo_contraste_s"]


def _crear_tarjeta_codigo():
    """Pre-renderiza la tarjeta fija de 4 líneas clave de periodo_mas.py (sin recortes)."""
    w_c, h_c = 976, 560
    card = Image.new("RGB", (w_c, h_c), PANEL)
    d = ImageDraw.Draw(card)
    d.rounded_rectangle((0, 0, w_c - 1, h_c - 1), radius=24, fill=PANEL, outline=ORO, width=2)
    texto(d, 36, 28, "periodo_mas.py", 30, ORO, "mono_bold", "lt")
    texto(d, w_c - 36, 34, "Ecuaciones y periodos", 24, SUAVE, "bold", "rt")
    d.line((30, 82, w_c - 30, 82), fill=BORDE, width=2)

    tam_mono = 28
    f_mono = fuente(tam_mono, "mono")
    char_w = f_mono.getlength("M")

    codigo_txt = "\n".join(LINEAS_CODIGO)
    tokens_linea = {}
    for tok in tokenize.generate_tokens(io.StringIO(codigo_txt).readline):
        if tok.type in (tokenize.NUMBER, tokenize.NAME, tokenize.OP):
            if tok.type == tokenize.NUMBER:
                col = ORO
            elif tok.string in ("math", "sin", "sqrt", "pi"):
                col = TEAL
            elif tok.string in ("ax", "alpha", "T_resorte", "T_pendulo"):
                col = "#ff7aa8"
            else:
                continue
            tokens_linea.setdefault(tok.start[0], []).append((tok.start[1], tok.end[1], col))

    y0 = 152
    salto = 82
    for i, linea in enumerate(LINEAS_CODIGO):
        y = y0 + i * salto
        assert 40 + f_mono.getlength(linea) <= w_c - 36, f"Línea demasiado ancha: {linea}"
        texto(d, 38, y, linea, tam_mono, CLARO, "mono", "la")
        for ini, fin, col in tokens_linea.get(i + 1, []):
            texto(d, 38 + ini * char_w, y, linea[ini:fin], tam_mono, col, "mono", "la")

    d.line((30, 472, w_c - 30, 472), fill=BORDE, width=2)
    texto(d, 38, 496, "La sincronía inicial y el desfase emergen sin imponerse.", 24, SUAVE, "regular", "lt")
    return card


TARJETA_CODIGO = _crear_tarjeta_codigo()


def fotograma(indice):
    """Compone el fotograma RGB exacto correspondiente al índice (0..1349)."""
    t = indice / FPS
    idx_sim = min(len(SIM.t_video) - 1, round(t * 100))
    img = BASE.copy()
    d = ImageDraw.Draw(img)

    # Reloj discreto en la cabecera junto a la pastilla «Simulado con Python»
    texto(d, 1028, 170, f"t = {decimal(t, 2)} s", 24, ORO, "mono_bold", "rm")

    x_act = float(SIM.x_video[idx_sim])
    th_act = float(SIM.th_video[idx_sim])
    l_act = float(SIM.l_video[idx_sim])
    t_res_vivo, t_pen_vivo = _medir_periodo_en_vivo(t)
    m = SIM.medidas

    if t < 3.0:
        # 0–3 s: Gancho (simulación desde t = 0 s, cero código)
        texto(d, 52, 214, "¿Por qué se mueven igual?", 64, CLARO, "bold", "lt")
        texto(d, 52, 294, "Resorte y péndulo oscilan sincronizados desde el inicio", 28, ORO, "bold", "lt")
        dibujar_resorte(d, (52, 346, 1028, 932), x_act, t_res_vivo)
        dibujar_marca_tiempo(
            d, (52, 948, 1028, 1044), t, 0.0, 10.0,
            CRUCES_RES_VID, CRUCES_PEN_VID,
            "Marca de tiempo común (0 → 10 s)",
            "En fase",
        )
        dibujar_pendulo(d, (52, 1060, 1028, 1732), th_act, l_act, t_pen_vivo)
        d.rounded_rectangle((52, 1752, 1028, 1852), radius=18, fill=PANEL, outline=BORDE, width=2)
        texto(d, 540, 1802, "Misma escala de tiempo  ·  Periodo medido: T = 2,00 s", 26, CLARO, "bold", "mm")

    elif t < 10.0:
        # 3–10 s: Referencia (fórmulas, periodo medido 2,00 s y sincronía por cruces por cero)
        texto(d, 52, 214, "Sincronía inicial · T = 2,00 s", 58, CLARO, "bold", "lt")
        texto(d, 52, 288, "Ambos cruzan el cero al unísono (Δt < 0,02 s en 5 periodos)", 27, TEAL, "bold", "lt")
        dibujar_resorte(d, (52, 346, 1028, 932), x_act, t_res_vivo)
        dibujar_marca_tiempo(
            d, (52, 948, 1028, 1044), t, 0.0, 10.0,
            CRUCES_RES_VID, CRUCES_PEN_VID,
            "Marca de tiempo común (0 → 10 s)",
            "Cruces alineados",
        )
        dibujar_pendulo(d, (52, 1060, 1028, 1732), th_act, l_act, t_pen_vivo)
        d.rounded_rectangle((52, 1752, 1028, 1852), radius=18, fill=PANEL, outline=BORDE, width=2)
        texto(
            d, 540, 1802,
            f"Resorte: {decimal(m['T_resorte_medido_s'], 2)} s   ·   Péndulo (10°): {decimal(m['T_pendulo_base_medido_s'], 2)} s (+0,19 %)",
            25, CLARO, "bold", "mm",
        )

    elif t < 20.0:
        # 10–20 s: Cambio (se duplica l a 1,988 m con el mismo encuadre; medición en vivo del desfase)
        texto(d, 52, 214, "Duplicamos la longitud: l × 2", 56, CLARO, "bold", "lt")
        texto(d, 52, 288, "l = 0,994 m → 1,988 m  ·  el resorte sigue en 2,00 s", 27, ORO, "bold", "lt")
        dibujar_resorte(d, (52, 346, 1028, 932), x_act, t_res_vivo)
        nota = "El péndulo se atrasa" if t > 11.2 else "Empieza el cambio"
        dibujar_marca_tiempo(
            d, (52, 948, 1028, 1044), t, 10.0, 20.0,
            CRUCES_RES_VID, CRUCES_PEN_VID,
            "Marca de tiempo común (10 → 20 s)",
            nota,
        )
        dibujar_pendulo(d, (52, 1060, 1028, 1732), th_act, l_act, t_pen_vivo)
        d.rounded_rectangle((52, 1752, 1028, 1852), radius=18, fill=PANEL, outline=ORO, width=2)
        texto(
            d, 540, 1802,
            "Hilo doble de largo: el desfase emerge directamente de la física",
            25, ORO, "bold", "mm",
        )

    elif t < 24.0:
        # 20–24 s: Fragmento breve de código (fijo, letra grande, con zoom y sin recortes)
        texto(d, 52, 214, "Núcleo de la simulación", 56, CLARO, "bold", "lt")
        texto(d, 52, 288, "Integración RK4 (dt = 0,5 ms) y fórmulas del periodo", 28, SUAVE, "regular", "lt")
        frac = min(1.0, max(0.0, (t - 20.0) / 3.6))
        zoom = 1.0 + 0.06 * frac
        nw = round(TARJETA_CODIGO.width * zoom)
        nh = round(TARJETA_CODIGO.height * zoom)
        tarjeta_z = TARJETA_CODIGO.resize((nw, nh), Image.Resampling.LANCZOS)
        px = (ANCHO - nw) // 2
        py = 420 - (nh - TARJETA_CODIGO.height) // 2
        img.paste(tarjeta_z, (px, py))

        d.rounded_rectangle((52, 1090, 1028, 1790), radius=24, fill=PANEL, outline=BORDE, width=2)
        texto(d, 90, 1134, "¿Cómo medimos el periodo real?", 35, ORO, "bold", "lt")
        items = [
            ("1. Integración sin atajos:", "x'' = -(k/m)x   y   θ'' = -(g/l)sin θ con RK4", TURQUESA_LUZ),
            ("2. Cruces por cero reales:", "T medido promediando ≥ 5 ciclos completos", ORO),
            ("3. Aproximación angular (θ₀ = 10°):", "El periodo real supera 2π√(l/g) en +0,19 %", CLARO),
        ]
        for k, (tit, eq, col) in enumerate(items):
            yy = 1222 + k * 176
            texto(d, 90, yy, tit, 27, SUAVE, "regular", "lt")
            texto(d, 90, yy + 44, eq, 31, col, "bold", "lt")

    elif t < 36.0:
        # 24–36 s: Contraste 2,00 s vs 2,83 s con la misma escala de tiempo y marca común
        tc = t - 24.0
        idx_c = min(len(SIM.t_contraste) - 1, round(tc * 100))
        xc = float(SIM.x_contraste[idx_c])
        thc = float(SIM.th_contraste[idx_c])
        t_res_m = m["T_resorte_medido_s"]
        t_pen_m = m["T_pendulo_doble_medido_s"]

        texto(d, 52, 214, "Contraste · 2,00 s vs 2,83 s", 56, CLARO, "bold", "lt")
        texto(d, 52, 288, "Misma escala de tiempo (0 → 12 s) · arrancan juntos y divergen", 27, ORO, "bold", "lt")
        dibujar_resorte(d, (52, 346, 1028, 932), xc, t_res_m)

        c1_r = m["primer_cruce_contraste_resorte_s"]
        c1_p = m["primer_cruce_contraste_pendulo_s"]
        nota_c = (
            f"1.er cruce: {decimal(c1_r, 2)} s vs {decimal(c1_p, 2)} s"
            if tc >= c1_p
            else "Inicio sincronizado"
        )
        dibujar_marca_tiempo(
            d, (52, 948, 1028, 1054), tc, 0.0, 12.0,
            CRUCES_RES_CONTRASTE, CRUCES_PEN_CONTRASTE,
            "Marca de tiempo común (0 → 12 s)",
            nota_c,
        )
        # Señala el punto exacto donde divergen en el primer cruce
        if tc >= c1_p:
            gx0, gx1 = 82, 998
            gy_mid = 948 + round(0.55 * (1054 - 948))
            px_r = gx0 + (c1_r / 12.0) * (gx1 - gx0)
            px_p = gx0 + (c1_p / 12.0) * (gx1 - gx0)
            d.rounded_rectangle((px_r - 6, gy_mid - 19, px_p + 6, gy_mid + 19), radius=6, outline=ROJO, width=2)

        dibujar_pendulo(d, (52, 1070, 1028, 1732), thc, L_DOBLE, t_pen_m)
        d.rounded_rectangle((52, 1752, 1028, 1852), radius=18, fill=PANEL, outline=ROJO, width=2)
        texto(
            d, 540, 1802,
            f"Divergen desde el primer cruce (Δt = {decimal(c1_p - c1_r, 2)} s)  ·  cociente {decimal(m['cociente_doble_longitud'], 3)}",
            25, CLARO, "bold", "mm",
        )

    elif t < 42.0:
        # 36–42 s: Veredicto («Duplicar la longitud multiplica el periodo por √2»)
        tc = t - 24.0
        idx_c = min(len(SIM.t_contraste) - 1, round(tc * 100)) if tc < len(SIM.t_contraste) / 100 else idx_sim
        xc = float(SIM.x_video[idx_sim])
        thc = float(SIM.th_video[idx_sim])

        texto(d, 52, 212, "Duplicar la longitud", 50, CLARO, "bold", "lt")
        texto(d, 52, 274, "multiplica el periodo por √2", 50, ORO, "bold", "lt")

        dibujar_resorte(d, (52, 344, 1028, 824), xc, m["T_resorte_medido_s"], compacto=True)
        dibujar_marca_tiempo(
            d, (52, 838, 1028, 932), t, 30.0, 42.0,
            CRUCES_RES_VID, CRUCES_PEN_VID,
            "Marca de tiempo común (30 → 42 s)",
            "T_péndulo / T_resorte = 1,414 = √2",
        )
        dibujar_pendulo(d, (52, 946, 1028, 1446), thc, L_DOBLE, m["T_pendulo_doble_medido_s"], compacto=True)

        # Tarjeta inferior con los medidos del contraste principal y segundo contraste
        d.rounded_rectangle((52, 1466, 1028, 1852), radius=24, fill=PANEL, outline=ORO, width=2)
        texto(d, 90, 1502, f"Resorte: T = {decimal(m['T_resorte_medido_s'], 2)} s", 35, TURQUESA_LUZ, "bold", "lt")
        texto(d, 988, 1502, f"Péndulo (2l): T = {decimal(m['T_pendulo_doble_medido_s'], 2)} s", 35, ORO, "bold", "rt")
        texto(
            d, 540, 1576,
            f"Cociente medido = {decimal(m['cociente_doble_longitud'], 3)}  (√2 = {decimal(m['sqrt2_teorico'], 4)})",
            28, CLARO, "bold", "mm",
        )
        d.line((90, 1630, 990, 1630), fill=BORDE, width=2)
        texto(d, 90, 1662, "Segundo contraste · masa ×4 (m = 4,000 kg):", 24, SUAVE, "regular", "lt")
        texto(
            d, 90, 1706,
            f"Resorte T = {decimal(m['T_resorte_4kg_medido_s'], 2)} s (×2)   ·   Péndulo T = {decimal(m['T_pendulo_con_4kg_medido_s'], 2)} s (no cambia)",
            26, CLARO, "bold", "lt",
        )
        texto(
            d, 90, 1766,
            "Cada sistema obedece su propia fórmula sin imponer nada a mano.",
            23, SUAVE, "regular", "lt",
        )

    else:
        # 42–45 s: Resultados medidos + tarjeta final de suscripción (solo al final)
        d.rounded_rectangle((52, 236, 1028, 1046), radius=28, fill=PANEL, outline=BORDE, width=2)
        texto(d, 96, 286, "Resultados medidos", 48, CLARO, "bold", "lt")
        d.line((96, 362, 984, 362), fill=BORDE, width=2)
        filas = [
            (
                "Resorte base (m = 1,000 kg, k = 9,870 N/m)",
                f"T = {decimal(m['T_resorte_medido_s'], 2)} s  (analítico {decimal(m['T_resorte_analitico_s'], 3)} s)",
                TURQUESA_LUZ,
            ),
            (
                "Péndulo base (l = 0,994 m, θ₀ = 10°)",
                f"T = {decimal(m['T_pendulo_base_medido_s'], 2)} s  (+{decimal(m['correccion_10deg_pct'], 2)} % vs ángulos pequeños)",
                ORO,
            ),
            (
                "Péndulo doble (l = 1,988 m)",
                f"T = {decimal(m['T_pendulo_doble_medido_s'], 2)} s  (cociente {decimal(m['cociente_doble_longitud'], 3)} = √2)",
                ORO,
            ),
            (
                "Resorte masa ×4 (m = 4,000 kg)",
                f"T = {decimal(m['T_resorte_4kg_medido_s'], 2)} s  (péndulo sin cambio: {decimal(m['T_pendulo_con_4kg_medido_s'], 2)} s)",
                CLARO,
            ),
            (
                "Sincronía inicial (5 periodos) y deriva energía",
                f"Δt máx = {decimal(m['desfase_max_5p_s'], 3)} s  ·  deriva < 0,0001 %",
                TEAL,
            ),
        ]
        for k, (etq, val, col) in enumerate(filas):
            yy = 402 + k * 124
            texto(d, 96, yy, etq, 25, SUAVE, "regular", "lt")
            texto(d, 96, yy + 38, val, 31, col, "bold", "lt")

        d.rounded_rectangle((52, 1100, 1028, 1740), radius=32, fill="#101a2a", outline=ORO, width=3)
        texto(d, ANCHO // 2, 1245, "Ciencia y tecnología", 60, CLARO, "bold", "mm")
        texto(d, ANCHO // 2, 1328, "sin humo", 60, CLARO, "bold", "mm")
        d.line((180, 1416, 900, 1416), fill=BORDE, width=2)
        texto(d, ANCHO // 2, 1510, "@reoxlab", 56, ORO, "bold", "mm")
        texto(d, ANCHO // 2, 1615, "Suscríbete", 36, SUAVE, "regular", "mm")

    return img


def soundtrack(path):
    """Escribe en path 45 s de música original CC0 1.0 sintetizada en WAV mono a 48 kHz."""
    rate = 48000
    signal = np.zeros(rate * DURACION)
    melody = (52, 59, 64, 67, 55, 59, 62, 66, 50, 57, 62, 64, 47, 54, 59, 62)
    t = np.arange(rate * 2) / rate
    for i in range(88):
        freq = 440.0 * 2.0 ** ((melody[i % len(melody)] - 69) / 12.0)
        env = np.minimum(t * 44.0, 1.0) * np.exp(-3.4 * t) * np.clip((2.0 - t) * 10.0, 0.0, 1.0)
        note = env * (np.sin(2.0 * np.pi * freq * t) + 0.20 * np.sin(4.0 * np.pi * freq * t))
        if i % 2 == 0:
            # Percusión sutil estilo metrónomo grave para física clásica
            golpe = np.sin(2.0 * np.pi * (58.0 * t + 1.5 * (1.0 - np.exp(-30.0 * t)))) * np.exp(-20.0 * t)
            note += 0.26 * golpe
        start = int(rate * 0.50 * i)
        end = min(len(signal), start + len(note))
        signal[start:end] += 0.14 * note[:end - start]
    signal[-rate:] *= np.linspace(1.0, 0.0, rate)
    pico = float(np.max(np.abs(signal))) or 1.0
    if pico > 0.92:
        signal *= 0.92 / pico
    with wave.open(str(path), "wb") as track:
        track.setparams((1, 2, rate, 0, "NONE", "not compressed"))
        track.writeframes((signal * 32767).astype("<i2").tobytes())


def renderizar():
    """Genera audio CC0 1.0, JSON de mediciones y el vídeo MP4 H.264 + AAC."""
    VIDEO.mkdir(exist_ok=True)
    audio_path = VIDEO / "audio-cc0.wav"
    soundtrack(audio_path)
    (VIDEO / "mediciones.json").write_text(json.dumps(SIM.medidas, indent=2) + "\n", encoding="utf-8")

    destino = VIDEO / "periodo-mas-9x16-v100.mp4"
    temporal = VIDEO / "periodo-mas-tmp.mp4"
    cmd = [
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{ANCHO}x{ALTO}", "-r", str(FPS),
        "-i", "pipe:0", "-i", str(audio_path),
        "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-threads", "4",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k",
        "-movflags", "+faststart", str(temporal),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        for i in range(TOTAL_CUADROS):
            proc.stdin.write(fotograma(i).tobytes())
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("Falló la codificación del MP4 con FFmpeg")
    temporal.replace(destino)


if __name__ == "__main__":
    renderizar()
