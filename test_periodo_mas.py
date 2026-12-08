"""Suite de 10 verificaciones del proyecto periodo-mas v1.0.0."""

import json
import math
from pathlib import Path
import subprocess
import wave

import numpy as np

from periodo_mas import (
    G,
    K_RESORTE,
    L_BASE,
    L_DOBLE,
    MASA_4X,
    MASA_BASE,
    extraer_fragmento_codigo,
)
from render import (
    ANCHO,
    ALTO,
    DURACION,
    FPS,
    LINEAS_CODIGO,
    RAIZ,
    SIM,
    TARJETA_CODIGO,
    VIDEO,
    decimal,
    fotograma,
    fuente,
)

ARCHIVO_MP4 = VIDEO / "periodo-mas-9x16-v100.mp4"
ARCHIVO_WAV = VIDEO / "audio-cc0.wav"
PUB_LOCAL = RAIZ / "periodo-mas-texto-publicacion.md"
PUB_EXTERNO = Path("/home/rixuko/workspace/reoxlab/periodo-mas-texto-publicacion.md")

PROHIBIDOS = ("borrador", "phyjeeics", "61551806461286", "2402550790499808", "avangard", "lonown")


def _leer_cuadro_mp4(indice):
    """Extrae un fotograma RGB24 exacto del MP4 mediante FFmpeg."""
    rgb = subprocess.check_output(
        [
            "ffmpeg", "-v", "error", "-ss", f"{indice / FPS:.8f}",
            "-i", str(ARCHIVO_MP4), "-frames:v", "1", "-pix_fmt", "rgb24",
            "-f", "rawvideo", "-",
        ]
    )
    return np.frombuffer(rgb, dtype="uint8").reshape((ALTO, ANCHO, 3))


def test_01_integracion_resorte_energia_y_amplitud():
    """1. Energía mecánica conservada dentro del 0,1 % en >= 10 periodos y sin deriva de amplitud."""
    res = SIM.resorte_base
    assert len(res.periodos) >= 10
    assert res.deriva_energia_rel < 0.001
    assert res.deriva_amplitud_rel < 0.001


def test_02_periodo_resorte_cruces_cero():
    """2. Periodo del resorte medido por cruces por cero = 2,00 s ± 0,5 % (analítico 2,000 s)."""
    res = SIM.resorte_base
    assert len(res.periodos) >= 5
    t_ana = 2.0 * math.pi * math.sqrt(MASA_BASE / K_RESORTE)
    assert math.isclose(t_ana, 2.000, abs_tol=1e-3)
    assert abs(res.periodo_medido - t_ana) / t_ana < 0.005


def test_03_periodo_pendulo_cruces_cero():
    """3. Periodo del péndulo base = 2,00 s ± 0,5 % (a θ0 = 10° la corrección real es ~0,19 %)."""
    pen = SIM.pendulo_base
    assert len(pen.periodos) >= 5
    t_ana = 2.0 * math.pi * math.sqrt(L_BASE / G)
    assert math.isclose(t_ana, 2.000, abs_tol=1e-3)
    assert abs(pen.periodo_medido - t_ana) / t_ana < 0.005
    corr_pct = SIM.medidas["correccion_10deg_pct"]
    assert 0.15 < corr_pct < 0.25


def test_04_pendulo_doble_longitud_y_cociente():
    """4. Péndulo l = 1,988 m: T = 2,83 s ± 0,5 % y cociente 1,414 ± 0,01 (√2)."""
    pen2 = SIM.pendulo_doble
    assert len(pen2.periodos) >= 5
    t_ana = 2.0 * math.pi * math.sqrt(L_DOBLE / G)
    assert math.isclose(t_ana, 2.8284, abs_tol=1e-3)
    assert abs(pen2.periodo_medido - t_ana) / t_ana < 0.005
    assert abs(SIM.medidas["cociente_doble_longitud"] - math.sqrt(2.0)) < 0.01


def test_05_sincronia_inicial_5_periodos():
    """5. En los primeros 5 periodos ambos sistemas cruzan el cero con < 0,05 s acumulados."""
    assert SIM.medidas["desfase_max_5p_s"] < 0.05
    assert SIM.medidas["desfase_5to_periodo_s"] < 0.05


def test_06_segundo_contraste_masa_4kg():
    """6. m = 4,000 kg -> T del resorte = 4,00 s ± 0,5 %; péndulo sin cambio medible."""
    res4 = SIM.resorte_4kg
    assert len(res4.periodos) >= 5
    t_ana_4 = 2.0 * math.pi * math.sqrt(MASA_4X / K_RESORTE)
    assert abs(res4.periodo_medido - t_ana_4) / t_ana_4 < 0.005
    assert abs(SIM.medidas["cociente_resorte_4kg"] - 2.0) < 0.005
    assert abs(SIM.medidas["T_pendulo_con_4kg_medido_s"] - SIM.medidas["T_pendulo_base_medido_s"]) < 1e-9


def test_07_formulas_contadores_y_marca_comun_en_fotogramas():
    """7. Fórmulas junto a cada sistema, contadores medidos legibles y marca de tiempo común."""
    for idx in (45, 180, 450, 810):
        fr = _leer_cuadro_mp4(idx)
        # Bloque turquesa y resorte de cobre en mitad superior
        mitad_sup = fr[346:932, 52:1028]
        turquesa = (mitad_sup[:, :, 0] < 100) & (mitad_sup[:, :, 1] > 180) & (mitad_sup[:, :, 2] > 170)
        cobre = (mitad_sup[:, :, 0] > 180) & (mitad_sup[:, :, 1] > 100) & (mitad_sup[:, :, 2] < 140)
        assert turquesa.sum() > 2500
        assert cobre.sum() > 1500
        # Fórmula + contador medido en esquina superior derecha de ambos paneles
        assert fr[360:470, 680:1010].max() > 180
        assert fr[1074:1184, 680:1010].max() > 180
        # Esfera dorada en mitad inferior
        mitad_inf = fr[1060:1732, 52:1028]
        oro = (mitad_inf[:, :, 0] > 210) & (mitad_inf[:, :, 1] > 170) & (mitad_inf[:, :, 2] < 130)
        assert oro.sum() > 800
        # Marca de tiempo común en el divisor central
        barra = fr[948:1054, 52:1028]
        assert barra.std() > 15.0

    # En contraste (t = 27 s -> idx = 810): caja roja de divergencia en la marca común
    f_con = _leer_cuadro_mp4(810)
    barra_c = f_con[948:1054, 52:1028]
    rojos = (barra_c[:, :, 0] > 200) & (barra_c[:, :, 1] < 120) & (barra_c[:, :, 2] < 130)
    assert rojos.sum() > 80


def test_08_fragmento_codigo_fijo_sin_recortes():
    """8. Fragmento 20–24 s: 1–6 líneas fijas, letra grande, zoom y sin recortes a la derecha."""
    assert 1 <= len(LINEAS_CODIGO) <= 6
    assert LINEAS_CODIGO == extraer_fragmento_codigo()
    f_mono = fuente(28, "mono")
    assert max(f_mono.getlength(linea) for linea in LINEAS_CODIGO) < TARJETA_CODIGO.width - 70

    f_ini = _leer_cuadro_mp4(20 * FPS + 5)
    f_fin = _leer_cuadro_mp4(23 * FPS + 20)
    assert f_ini[420:1020, :12].std(axis=(0, 1)).max() < 2.0
    assert f_ini[420:1020, -12:].std(axis=(0, 1)).max() < 2.0
    assert f_fin[400:1040, :12].std(axis=(0, 1)).max() < 2.0
    assert f_fin[400:1040, -12:].std(axis=(0, 1)).max() < 2.0
    tarjeta_arr = np.asarray(TARJETA_CODIGO)
    assert tarjeta_arr[110:460, -28:-4].std(axis=(0, 1)).max() < 2.0
    assert np.abs(f_fin.astype(int) - f_ini.astype(int)).mean() > 1.5


def test_09_video_formato_audio_logo_pastilla_tarjeta():
    """9. Vídeo 45 s 1080×1920 30 fps con audio real, logo v2, pastilla y tarjeta solo al final."""
    assert ARCHIVO_MP4.is_file() and ARCHIVO_WAV.is_file()
    datos = json.loads(
        subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(ARCHIVO_MP4)]
        )
    )
    v, a = datos["streams"]
    assert (v["codec_name"], v["width"], v["height"], v["r_frame_rate"], v["nb_frames"]) == (
        "h264", 1080, 1920, "30/1", str(DURACION * FPS),
    )
    assert a["codec_name"] == "aac"
    assert abs(float(datos["format"]["duration"]) - 45.0) < 0.05

    pcm = subprocess.check_output(["ffmpeg", "-v", "error", "-i", str(ARCHIVO_MP4), "-vn", "-f", "s16le", "-"])
    muestras = np.frombuffer(pcm, dtype="<i2").astype(float)
    assert np.sqrt(np.mean(muestras**2)) > 500.0
    with wave.open(str(ARCHIVO_WAV)) as wav:
        assert wav.getnframes() == DURACION * wav.getframerate()

    for idx in (0, 180, 450, 660, 810, 1140, 1300):
        leido = _leer_cuadro_mp4(idx).astype(np.int16)
        ref = np.asarray(fotograma(idx), dtype=np.int16)
        assert np.abs(leido - ref).mean() < 4.5
        assert leido[34:118, 52:136].std() > 12.0   # logo v2
        assert leido[152:188, 60:384].max() > 140  # pastilla «Simulado con Python»

    # Tarjeta de suscripción solo en 42–45 s
    f_final = _leer_cuadro_mp4(43 * FPS)
    assert f_final[1100:1740, 52:1028].std() > 25.0
    f_inicio = _leer_cuadro_mp4(15)
    assert np.abs(f_final[1100:1740, 52:1028].astype(int) - f_inicio[1100:1740, 52:1028].astype(int)).mean() > 20.0

    for ruta in (RAIZ / "periodo_mas.py", RAIZ / "render.py", RAIZ / "README.md"):
        txt = ruta.read_text(encoding="utf-8").lower()
        assert not any(p in txt for p in PROHIBIDOS[1:])


def test_10_texto_publicacion_actualizado():
    """10. Texto de publicación actualizado con medidos, sin BORRADOR ni crédito."""
    local = PUB_LOCAL.read_text(encoding="utf-8")
    externo = PUB_EXTERNO.read_text(encoding="utf-8")
    assert local == externo
    bloque_x = local.split("## X\n")[1].split("## Fechas")[0].strip()
    assert len(bloque_x) <= 280

    m = SIM.medidas
    esperados = (
        decimal(m["T_resorte_medido_s"], 2),
        decimal(m["T_pendulo_base_medido_s"], 2),
        decimal(m["T_pendulo_doble_medido_s"], 2),
        decimal(m["cociente_doble_longitud"], 3),
        decimal(m["T_resorte_4kg_medido_s"], 2),
        decimal(m["correccion_10deg_pct"], 2),
    )
    assert all(val in local for val in esperados), esperados
    assert not any(p in local.lower() for p in PROHIBIDOS)
