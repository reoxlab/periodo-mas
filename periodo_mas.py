"""Simulación del movimiento armónico simple: resorte horizontal vs péndulo simple."""

from dataclasses import dataclass
import math
import numpy as np

# Parámetros físicos del resorte horizontal
MASA_BASE = 1.000      # kg
MASA_4X = 4.000        # kg (segundo contraste)
K_RESORTE = 9.870      # N/m
X0 = 0.20              # m (amplitud inicial desde el reposo, v0 = 0)
V0 = 0.0               # m/s

# Parámetros físicos del péndulo simple
L_BASE = 0.994         # m
L_DOBLE = 1.988        # m (contraste principal: 2 * L_BASE)
G = 9.81               # m/s²
THETA0_DEG = 10.0      # grados (0,1745 rad; régimen de ángulos pequeños, +0,19 % en T)
THETA0_RAD = math.radians(THETA0_DEG)
OMEGA0 = 0.0           # rad/s

# Parámetros de integración RK4
DT = 0.0005            # s (0,5 ms <= 1 ms)
PASO_MUESTRA = 20      # 100 Hz de salida (dt_muestra = 0,01 s)


@dataclass
class SistemaMedido:
    """Trayectoria y métricas medidas por cruces por cero para un oscilador."""

    t: np.ndarray
    pos: np.ndarray
    vel: np.ndarray
    energia: np.ndarray
    deriva_energia_rel: float
    deriva_amplitud_rel: float
    cruces_bajada: np.ndarray
    cruces_todos: np.ndarray
    periodos: np.ndarray
    periodo_medido: float
    periodo_std: float
    periodo_analitico: float


@dataclass
class SimulacionMAS:
    """Resultados completos de las corridas independientes y de la línea temporal del vídeo."""

    resorte_base: SistemaMedido
    pendulo_base: SistemaMedido
    pendulo_doble: SistemaMedido
    resorte_4kg: SistemaMedido
    pendulo_con_4kg: SistemaMedido
    t_video: np.ndarray
    x_video: np.ndarray
    th_video: np.ndarray
    l_video: np.ndarray
    t_contraste: np.ndarray
    x_contraste: np.ndarray
    th_contraste: np.ndarray
    medidas: dict


def _rk4_paso_resorte(x, v, k, m, dt):
    """Avanza un paso dt de x'' = -(k/m)*x con Runge-Kutta de orden 4."""
    w2 = k / m
    k1x, k1v = v, -w2 * x
    k2x, k2v = v + 0.5 * dt * k1v, -w2 * (x + 0.5 * dt * k1x)
    k3x, k3v = v + 0.5 * dt * k2v, -w2 * (x + 0.5 * dt * k2x)
    k4x, k4v = v + dt * k3v, -w2 * (x + dt * k3x)
    return (
        x + (dt / 6.0) * (k1x + 2.0 * k2x + 2.0 * k3x + k4x),
        v + (dt / 6.0) * (k1v + 2.0 * k2v + 2.0 * k3v + k4v),
    )


def _rk4_paso_pendulo(th, om, g, l, dt):
    """Avanza un paso dt de th'' = -(g/l)*sin(th) con Runge-Kutta de orden 4."""
    gl = g / l
    k1t, k1o = om, -gl * math.sin(th)
    k2t, k2o = om + 0.5 * dt * k1o, -gl * math.sin(th + 0.5 * dt * k1t)
    k3t, k3o = om + 0.5 * dt * k2o, -gl * math.sin(th + 0.5 * dt * k2t)
    k4t, k4o = om + dt * k3o, -gl * math.sin(th + dt * k3t)
    return (
        th + (dt / 6.0) * (k1t + 2.0 * k2t + 2.0 * k3t + k4t),
        om + (dt / 6.0) * (k1o + 2.0 * k2o + 2.0 * k3o + k4o),
    )


def _cruces_cero(t, y, dt):
    """Detecta cruces por cero con interpolación lineal exacta en paso dt."""
    bajada = []
    todos = []
    for i in range(len(y) - 1):
        y0, y1 = y[i], y[i + 1]
        if y0 > 0.0 >= y1:
            frac = y0 / (y0 - y1)
            tc = t[i] + frac * dt
            bajada.append(tc)
            todos.append(tc)
        elif y0 < 0.0 <= y1:
            frac = -y0 / (y1 - y0)
            tc = t[i] + frac * dt
            todos.append(tc)
    return np.array(bajada, dtype=float), np.array(todos, dtype=float)


def _medir_amplitud_picos(pos, amp0):
    """Calcula la deriva relativa de los máximos locales positivos respecto a amp0."""
    picos = [
        float(pos[i])
        for i in range(1, len(pos) - 1)
        if pos[i] >= pos[i - 1] and pos[i] > pos[i + 1] and pos[i] > 0.0
    ]
    if not picos:
        return 0.0
    return max(abs(p - amp0) for p in picos) / abs(amp0)


def integrar_resorte(m=MASA_BASE, k=K_RESORTE, x0=X0, v0=V0, duracion=25.0, dt=DT):
    """Integra x'' = -(k/m)*x y mide su periodo por cruces por cero."""
    pasos = round(duracion / dt)
    x, v = x0, v0
    ts_all = np.empty(pasos + 1, dtype=float)
    xs_all = np.empty(pasos + 1, dtype=float)
    vs_all = np.empty(pasos + 1, dtype=float)
    es_all = np.empty(pasos + 1, dtype=float)

    for i in range(pasos + 1):
        ts_all[i] = i * dt
        xs_all[i] = x
        vs_all[i] = v
        es_all[i] = 0.5 * m * v * v + 0.5 * k * x * x
        if i < pasos:
            x, v = _rk4_paso_resorte(x, v, k, m, dt)

    bajada, todos = _cruces_cero(ts_all, xs_all, dt)
    periodos = np.diff(bajada)
    e0 = es_all[0]
    deriva_e = float(np.max(np.abs(es_all - e0)) / abs(e0))
    deriva_a = _medir_amplitud_picos(xs_all, x0)
    t_analitico = 2.0 * math.pi * math.sqrt(m / k)

    sl = slice(None, None, PASO_MUESTRA)
    return SistemaMedido(
        t=ts_all[sl],
        pos=xs_all[sl],
        vel=vs_all[sl],
        energia=es_all[sl],
        deriva_energia_rel=deriva_e,
        deriva_amplitud_rel=deriva_a,
        cruces_bajada=bajada,
        cruces_todos=todos,
        periodos=periodos,
        periodo_medido=float(np.mean(periodos)),
        periodo_std=float(np.std(periodos)),
        periodo_analitico=t_analitico,
    )


def integrar_pendulo(l=L_BASE, g=G, th0_rad=THETA0_RAD, om0=OMEGA0, duracion=25.0, dt=DT, masa=MASA_BASE):
    """Integra th'' = -(g/l)*sin(th) y mide su periodo por cruces por cero."""
    pasos = round(duracion / dt)
    th, om = th0_rad, om0
    ts_all = np.empty(pasos + 1, dtype=float)
    ths_all = np.empty(pasos + 1, dtype=float)
    oms_all = np.empty(pasos + 1, dtype=float)
    es_all = np.empty(pasos + 1, dtype=float)

    for i in range(pasos + 1):
        ts_all[i] = i * dt
        ths_all[i] = th
        oms_all[i] = om
        es_all[i] = 0.5 * masa * (l * om) ** 2 + masa * g * l * (1.0 - math.cos(th))
        if i < pasos:
            th, om = _rk4_paso_pendulo(th, om, g, l, dt)

    bajada, todos = _cruces_cero(ts_all, ths_all, dt)
    periodos = np.diff(bajada)
    e0 = es_all[0]
    deriva_e = float(np.max(np.abs(es_all - e0)) / abs(e0))
    deriva_a = _medir_amplitud_picos(ths_all, th0_rad)
    t_analitico = 2.0 * math.pi * math.sqrt(l / g)

    sl = slice(None, None, PASO_MUESTRA)
    return SistemaMedido(
        t=ts_all[sl],
        pos=ths_all[sl],
        vel=oms_all[sl],
        energia=es_all[sl],
        deriva_energia_rel=deriva_e,
        deriva_amplitud_rel=deriva_a,
        cruces_bajada=bajada,
        cruces_todos=todos,
        periodos=periodos,
        periodo_medido=float(np.mean(periodos)),
        periodo_std=float(np.std(periodos)),
        periodo_analitico=t_analitico,
    )


def resumen_ecuaciones(x, th, m, k, l, g):
    """Calcula aceleraciones instantáneas y periodos analíticos de ambos sistemas."""
    # --- INICIO FRAGMENTO CODIGO ---
    ax = -(k / m) * x
    alpha = -(g / l) * math.sin(th)
    T_resorte = 2.0 * math.pi * math.sqrt(m / k)
    T_pendulo = 2.0 * math.pi * math.sqrt(l / g)
    # --- FIN FRAGMENTO CODIGO ---
    return ax, alpha, T_resorte, T_pendulo


def extraer_fragmento_codigo():
    """Devuelve las líneas exactas del bloque clave de periodo_mas.py."""
    lineas = open(__file__, encoding="utf-8").read().splitlines()
    i0 = next(i for i, l in enumerate(lineas) if "INICIO FRAGMENTO CODIGO" in l) + 1
    i1 = next(i for i, l in enumerate(lineas) if "FIN FRAGMENTO CODIGO" in l)
    return [l.lstrip() for l in lineas[i0:i1]]


def _integrar_linea_continua_video(duracion=45.0, dt=DT):
    """Integra los 45 s continuos del vídeo (en t = 10,0 s cambia l de 0,994 a 1,988 m)."""
    pasos = round(duracion / dt)
    paso_cambio = round(10.0 / dt)
    x, v = X0, V0
    th, om = THETA0_RAD, OMEGA0

    n_out = pasos // PASO_MUESTRA + 1
    ts = np.empty(n_out, dtype=float)
    xs = np.empty(n_out, dtype=float)
    ths = np.empty(n_out, dtype=float)
    ls = np.empty(n_out, dtype=float)

    for i in range(pasos + 1):
        l_actual = L_BASE if i < paso_cambio else L_DOBLE
        if i % PASO_MUESTRA == 0:
            idx = i // PASO_MUESTRA
            ts[idx] = i * dt
            xs[idx] = x
            ths[idx] = th
            ls[idx] = l_actual
        if i < pasos:
            x, v = _rk4_paso_resorte(x, v, K_RESORTE, MASA_BASE, dt)
            th, om = _rk4_paso_pendulo(th, om, G, l_actual, dt)

    return ts, xs, ths, ls


def simular():
    """Ejecuta todas las simulaciones, mide los periodos por cruces por cero y empaqueta métricas."""
    # 25 s garantiza >= 11 periodos en T=2,00 s, >= 8 periodos en T=2,83 s y >= 5 en T=4,00 s
    res_base = integrar_resorte(MASA_BASE, K_RESORTE, X0, V0, duracion=25.0)
    pen_base = integrar_pendulo(L_BASE, G, THETA0_RAD, OMEGA0, duracion=25.0)
    pen_doble = integrar_pendulo(L_DOBLE, G, THETA0_RAD, OMEGA0, duracion=25.0)
    res_4kg = integrar_resorte(MASA_4X, K_RESORTE, X0, V0, duracion=26.0)
    pen_4kg = integrar_pendulo(L_BASE, G, THETA0_RAD, OMEGA0, duracion=25.0, masa=MASA_4X)

    t_vid, x_vid, th_vid, l_vid = _integrar_linea_continua_video(duracion=45.0)

    # Corrida sincronizada de contraste (12 s para la ventana 24-36 s) con T=2,00 s vs T=2,83 s
    res_c = integrar_resorte(MASA_BASE, K_RESORTE, X0, V0, duracion=12.5)
    pen_c = integrar_pendulo(L_DOBLE, G, THETA0_RAD, OMEGA0, duracion=12.5)

    # Diferencia acumulada de cruces por cero en los primeros 5 periodos (10 cruces totales)
    cruces_res_5p = res_base.cruces_todos[:10]
    cruces_pen_5p = pen_base.cruces_todos[:10]
    diffs_5p = np.abs(cruces_pen_5p - cruces_res_5p)
    desfase_max_5p = float(np.max(diffs_5p))
    desfase_5to_periodo = float(abs(pen_base.cruces_bajada[4] - res_base.cruces_bajada[4]))

    cociente_doble = pen_doble.periodo_medido / pen_base.periodo_medido
    cociente_4kg = res_4kg.periodo_medido / res_base.periodo_medido
    correccion_no_lineal_pct = (pen_base.periodo_medido / pen_base.periodo_analitico - 1.0) * 100.0

    # Primeros cruces del contraste (l = 1,988 m vs resorte)
    cruce1_res_c = float(res_c.cruces_todos[0])
    cruce1_pen_c = float(pen_c.cruces_todos[0])

    medidas = {
        "dt_s": DT,
        "resorte_m_kg": MASA_BASE,
        "resorte_k_N_m": K_RESORTE,
        "resorte_x0_m": X0,
        "pendulo_l_base_m": L_BASE,
        "pendulo_l_doble_m": L_DOBLE,
        "g_m_s2": G,
        "theta0_deg": THETA0_DEG,
        "theta0_rad": THETA0_RAD,
        "T_resorte_analitico_s": res_base.periodo_analitico,
        "T_resorte_medido_s": res_base.periodo_medido,
        "n_periodos_resorte_base": int(len(res_base.periodos)),
        "deriva_energia_resorte_rel": res_base.deriva_energia_rel,
        "deriva_amplitud_resorte_rel": res_base.deriva_amplitud_rel,
        "T_pendulo_base_analitico_s": pen_base.periodo_analitico,
        "T_pendulo_base_medido_s": pen_base.periodo_medido,
        "n_periodos_pendulo_base": int(len(pen_base.periodos)),
        "correccion_10deg_pct": correccion_no_lineal_pct,
        "desfase_max_5p_s": desfase_max_5p,
        "desfase_5to_periodo_s": desfase_5to_periodo,
        "T_pendulo_doble_analitico_s": pen_doble.periodo_analitico,
        "T_pendulo_doble_medido_s": pen_doble.periodo_medido,
        "n_periodos_pendulo_doble": int(len(pen_doble.periodos)),
        "cociente_doble_longitud": cociente_doble,
        "sqrt2_teorico": math.sqrt(2.0),
        "resorte_m_4kg": MASA_4X,
        "T_resorte_4kg_analitico_s": res_4kg.periodo_analitico,
        "T_resorte_4kg_medido_s": res_4kg.periodo_medido,
        "n_periodos_resorte_4kg": int(len(res_4kg.periodos)),
        "cociente_resorte_4kg": cociente_4kg,
        "T_pendulo_con_4kg_medido_s": pen_4kg.periodo_medido,
        "primer_cruce_contraste_resorte_s": cruce1_res_c,
        "primer_cruce_contraste_pendulo_s": cruce1_pen_c,
        "cruces_resorte_contraste_s": [float(c) for c in res_c.cruces_todos if c <= 12.0],
        "cruces_pendulo_contraste_s": [float(c) for c in pen_c.cruces_todos if c <= 12.0],
    }

    return SimulacionMAS(
        resorte_base=res_base,
        pendulo_base=pen_base,
        pendulo_doble=pen_doble,
        resorte_4kg=res_4kg,
        pendulo_con_4kg=pen_4kg,
        t_video=t_vid,
        x_video=x_vid,
        th_video=th_vid,
        l_video=l_vid,
        t_contraste=res_c.t,
        x_contraste=res_c.pos,
        th_contraste=pen_c.pos,
        medidas=medidas,
    )


if __name__ == "__main__":
    import json

    sim = simular()
    print(json.dumps(sim.medidas, indent=2))
    print("Fragmento:")
    for linea in extraer_fragmento_codigo():
        print(" ", linea)
