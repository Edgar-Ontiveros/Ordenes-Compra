# Reglas de conversión de medidas (Outokumpu)

> La versión **ejecutable** de estas tablas está en `conversion_tables.yaml` (eso carga el código).
> Este documento explica la lógica y los casos borde para humanos y para Claude Code.

## Estructura de entrada
Las medidas llegan como `espesor * ancho * largo`, en mm (con variantes: `X`/`x`, comas de millar,
ceros extra, espacios, precisión decimal variable). El parser debe normalizar todo eso.

Ejemplos: `3.43*1219.20*3048`, `1.220X1219.2X3048.0`, `.892*914.40*ROLLO`.

## Decisión Lámina / Placa / Rollo / Revisión
1. **Rollo**: si el largo no es numérico (`ROLLO`) ⇒ **siempre lámina** (calibre). Nunca fracción.
2. **Lámina**: el espesor casa (±0.03 mm) en la tabla de calibres (CAL. 7 a CAL. 30).
3. **Placa**: el espesor casa en la tabla de fracciones (3/16" en adelante, **sin límite**).
4. **Sin match**: el espesor no casa en ninguna tabla ⇒ **marcar para revisión** (no interpolar,
   no adivinar el calibre/fracción más cercano).

No hay solapamiento: el calibre más grueso (CAL. 7 = 4.55 mm) es menor que la placa más delgada
(3/16" = 4.762 mm). El rango intermedio 3.43–4.55 mm queda cubierto por CAL. 7/8/9; cualquier
espesor entre 4.55 y 4.762 mm (raro) cae en "sin match" → revisión.

## Formatos finales
- **Lámina**: `CAL. NN X X' X X'`  (p.ej. `CAL. 10 X 4' X 10'`)
- **Placa** : `X" X X' X X'`        (p.ej. `1/4" X 4' X 10'`)
- **Rollo** : `CAL. NN` + `X' X ROLLO` (p.ej. `CAL. 20`, medida `4' X ROLLO`)

## Tabla de calibres (LÁMINA) — espesor mm → calibre
4.55→7 · 4.18→8 · 3.80→9 · 3.43/3.42→10 · 3.05/3.04→11 · 2.67/2.66→12 · 2.28/2.27→13 ·
1.90→14 · 1.52→16 · 1.22/1.21→18 · **0.892/0.890/0.91→20** · 0.740/0.76→22 · **0.610→24** ·
0.510→25 · 0.455→26 · 0.410→27 · 0.385→28 · 0.330→29 · 0.255→30

> Regla fija pactada: **0.610 mm = CAL. 24** (aunque comercialmente sería 0.024").

## Tabla de fracciones (PLACA) — espesor mm → pulgada comercial
4.762/4.760→3/16" · 6.350→1/4" · 7.938/7.940→5/16" · 9.525/9.530→3/8" · 11.112→7/16" ·
12.70→1/2" · 14.288→9/16" · 15.875→5/8" · 17.462→11/16" · 19.05→3/4" · 20.638→13/16" ·
25.40→1" · 44.45→1 3/4" · 50.80→2" · 76.20→3" · 120.65→4 3/4"  *(continúa sin límite)*

## Tabla de pies — ancho/largo mm → pies
914.4→3' · 1219/1219.2→4' · 1524→5' · 1828.8→6' · 2133.6→7' · 2438/2438.4→8' · 3048→10' ·
3658/3657.6→12' · 6096→20'

> Además del match por tabla, se acepta `round(mm/304.8)` si cae dentro de ±3 mm de un entero de
> pies (cubre anchos no listados).

## Casos borde
- **Falta una dimensión** (solo 2 valores): convertir lo que se pueda y marcar incompleto.
- **Dimensión en cero**: tomar literal (`0 mm → 0'`).
- **Espesor ambiguo / no listado**: marcar para revisión.

## Versatilidad: aceros y medidas sin catálogo
- **Tipos de acero, acabado y recubrimiento NO requieren lista.** Se leen del XML y se agrupan
  dinámicamente. Un acero o acabado nuevo funciona sin cambios; solo se muestra en SERIACION.
- **Estas tablas de conversión son lo único fijo**, porque son equivalencias físicas (no un
  catálogo de productos) e independientes del tipo de acero. Para soportar un calibre/fracción/pie
  nuevo: agregar una línea en `conversion_tables.yaml`. Un valor no reconocido se marca para
  revisión (no se descarta).

## Decidido
- **Seriación = `<acero> <acabado><recub>`** (recub pegado, sin espacio): `304 2B`, `430 P3LFC`.
  Coincide con el Excel histórico. (Confirmar solo si se prefiere con espacio o sin recubrimiento.)

## Pendiente menor
- **Frontera fina 3.43–4.762 mm**: confirmar si 3.80/4.18/4.55 (CAL. 9/8/7) son siempre lámina.
  Hoy: si casa en la tabla de calibres → lámina; si no casa en ninguna tabla → revisión.
