# Movimiento armónico simple: el periodo del resorte contra el del péndulo

Simulación en Python que integra las ecuaciones de movimiento del sistema masa-resorte horizontal y del péndulo simple mediante Runge-Kutta de orden 4 (`dt = 0,5 ms = 0,0005 s`) y mide sus periodos por cruces por cero reales, sin imponer la sincronía inicial ni el desfase a mano.

```text
Resorte:  x'' = -(k/m)·x,     T = 2π√(m/k)
Péndulo:  θ'' = -(g/l)·sin θ, T ≈ 2π√(l/g)  (ángulos pequeños)
```

## Parámetros físicos

| Sistema / Magnitud | Valor |
|---|---:|
| Resorte: masa base `m` | `1,000 kg` |
| Resorte: constante elástica `k` | `9,870 N/m` |
| Resorte: amplitud inicial `x₀` | `0,20 m` (`v₀ = 0 m/s`) |
| Péndulo base: longitud `l` | `0,994 m` |
| Péndulo doble: longitud `2l` | `1,988 m` |
| Gravedad `g` | `9,81 m/s²` |
| Amplitud angular inicial `θ₀` | `10°` (`0,1745 rad`, `ω₀ = 0 rad/s`) |
| Segundo contraste: masa `m₄` | `4,000 kg` (`k = 9,870 N/m`) |

## Aproximación de ángulos pequeños (`θ₀ = 10°`)

Para el péndulo simple se integra la ecuación no lineal exacta `θ'' = -(g/l)·sin θ`, mientras que `T = 2π√(l/g)` corresponde al límite lineal de ángulos pequeños (`sin θ ≈ θ`). A `θ₀ = 10°` (`0,1745 rad`), el desarrollo perturbativo `1 + θ₀²/16 + 11θ₀⁴/3072` predice que el periodo real supera al de ángulos pequeños en `+0,19 %` (medido en simulación: `+0,191 %`, es decir, `2,0039 s` frente a `2,0000 s`).

## Resultados medidos por cruces por cero

| Indicador medido | Resultado |
|---|---:|
| Resorte base (`m = 1,000 kg`, `12` periodos) | `T = 2,00 s` (`1,99996 s`; analítico `2,000 s`) |
| Deriva relativa de energía / amplitud del resorte | `2,32×10⁻¹⁴` / `2,85×10⁻⁷` |
| Péndulo base (`l = 0,994 m`, `θ₀ = 10°`, `12` periodos) | `T = 2,00 s` (`2,00385 s`; `+0,19 %` vs `2,000 s`) |
| Desfase máximo acumulado en los primeros `5` periodos | `0,0185 s` (`< 0,05 s`) |
| Péndulo con longitud duplicada (`l = 1,988 m`, `8` periodos) | `T = 2,83 s` (`2,83388 s`; analítico `2,828 s`) |
| Cociente medido `T(2l) / T(l)` | `1,41421` (`√2 = 1,41421`) |
| Segundo contraste: resorte `m = 4,000 kg` (`6` periodos) | `T = 4,00 s` (`3,99992 s`; cociente `2,000`) |
| Péndulo con masa `m = 4,000 kg` (`l = 0,994 m`) | `T = 2,00 s` (`2,00385 s`, sin cambio) |

## Reproducción y verificación

Requiere Python 3, NumPy, Pillow, las fuentes DejaVu, pytest y FFmpeg con `libx264` y `aac`.

```sh
python3 render.py
python3 -m pytest -v test_periodo_mas.py
```

El audio (`video/audio-cc0.wav`) se sintetiza en `render.py` y se dedica al dominio público bajo [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/legalcode.es).
