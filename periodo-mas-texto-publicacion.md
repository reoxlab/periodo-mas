# periodo-mas — texto de publicación (vie 19 feb 2027 19:00 CST)

## Instagram

¿Por qué un resorte y un péndulo pueden moverse al mismo ritmo y dejar de hacerlo al cambiar un solo dato?

Al inicio ambos comparten periodo: el resorte (`m = 1,000 kg`, `k = 9,870 N/m`, `x₀ = 0,20 m`) mide `T = 2,00 s` y el péndulo (`l = 0,994 m`, `θ₀ = 10°`) mide `T = 2,00 s` (con `+0,19 %` sobre `2π√(l/g)` por la amplitud finita). En los primeros 5 periodos cruzan el cero casi juntos (`Δt máx = 0,018 s`).

Al duplicar la longitud del péndulo (`l = 1,988 m`), su periodo medido sube a `2,83 s`: el cociente es `1,414` (`√2`), mientras el resorte sigue en `2,00 s`. Si cuadruplicamos la masa del resorte (`4,000 kg`), su periodo pasa a `4,00 s` y el del péndulo no cambia.

Simulado con Python (RK4, `dt = 0,5 ms`, medido por cruces por cero). Código: `periodo_mas.py` en @reoxlab.

#ReoxLab #CienciaSinHumo #Fisica #MovimientoArmonico #Pendulo #Resorte #Python

## Threads

Un resorte (`m = 1,000 kg`, `k = 9,870 N/m`) y un péndulo (`l = 0,994 m`, `θ₀ = 10°`) arrancan en sincronía con `T = 2,00 s` medido (`+0,19 %` por amplitud finita en el péndulo).

Al duplicar `l` a `1,988 m`, el periodo del péndulo sube a `2,83 s` (`×1,414 = √2`) y el resorte sigue en `2,00 s`. Con `m = 4,000 kg`, el resorte sube a `4,00 s`. Simulado con Python.

## Facebook

¿Por qué un resorte y un péndulo pueden oscilar sincronizados y de pronto desfasarse?

Cada uno obedece su propia ecuación diferencial: el resorte depende de masa y rigidez (`T = 2π√(m/k)`), mientras el péndulo simple depende de longitud y gravedad (`T ≈ 2π√(l/g)` en ángulos pequeños).

En nuestra simulación en Python con RK4 (`dt = 0,5 ms`), midiendo los periodos reales por cruces por cero sin imponer nada a mano:
- Arranque sincronizado: resorte (`m = 1,000 kg`, `k = 9,870 N/m`, `x₀ = 0,20 m`) mide `T = 2,00 s`; péndulo (`l = 0,994 m`, `g = 9,81 m/s²`, `θ₀ = 10°`) mide `T = 2,00 s` (`+0,19 %` sobre la fórmula lineal por su amplitud de `10°`), con diferencia máxima de `0,018 s` en 5 periodos.
- Contraste principal (`l × 2`): al duplicar la longitud a `1,988 m`, el periodo del péndulo sube a `2,83 s` (cociente `1,414 = √2`) y diverge desde el primer cruce (`0,50 s` vs `0,71 s`), mientras el resorte sigue en `2,00 s`.
- Segundo contraste (`m × 4`): con `m = 4,000 kg`, el resorte mide `4,00 s` (doble) y el péndulo no cambia.

Archivo completo: `periodo_mas.py`. Simulado con Python. Música original CC0 1.0.

## YouTube

Título: «El periodo del resorte contra el del péndulo: simulado en Python»

Descripción: Simulación en Python con RK4 (`dt = 0,5 ms`) que integra `x'' = -(k/m)x` y `θ'' = -(g/l)sin θ` y mide los periodos por cruces por cero. Con `m = 1,000 kg`, `k = 9,870 N/m` y `l = 0,994 m` (`θ₀ = 10°`), ambos miden `T = 2,00 s` (`+0,19 %` por amplitud finita en el péndulo) y cruzan el cero con `< 0,02 s` de diferencia en 5 periodos. Al duplicar `l` a `1,988 m`, el péndulo sube a `2,83 s` (cociente `1,414 = √2`); con `m = 4,000 kg`, el resorte sube a `4,00 s` y el péndulo no cambia. Código: `periodo_mas.py`. Simulado con Python.

## X

Resorte (m=1 kg, k=9,87 N/m) y péndulo (l=0,994 m, 10°, +0,19 %) miden T=2,00 s en sincronía. Al duplicar l a 1,988 m, el péndulo sube a 2,83 s (×1,414=√2) y el resorte sigue en 2,00 s. Con m=4,000 kg, el resorte mide 4,00 s. #ReoxLab

## Fechas de publicación
- Vie 19 feb 2027 19:00 CST: Facebook, Instagram, Threads, YouTube, X.
