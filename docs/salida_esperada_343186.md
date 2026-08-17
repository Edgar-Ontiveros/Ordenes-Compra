# Salida esperada — Factura 343186 (caso dorado)

Fixture de regresión. La suite **debe** reproducir esto exactamente a partir de
`samples/1004_B_343186_20260612.xml` + `samples/1004_B_343186_20260612_PROFORMA.PDF`.

## Encabezado del bloque
- `O.C. ANT` = `21005132`   (Addenda `OrdenCompra`)
- `REMISION` = `44270`      (Addenda `Remision`)
- `FACTURA #` = `343186`    (CFDI `Folio`)

## Renglones

| # | CALIBRE | SERIACION | MEDIDA      | CANTIDAD DE PIEZAS | # TARIMAS | TOTAL      | COSTO      |
|---|---------|-----------|-------------|--------------------|-----------|------------|------------|
| 1 | CAL. 20 | 430 R3PF4 | 4' X ROLLO  | 1                  | 1         | 103855.77  | 103855.77  |
| 2 | CAL. 24 | 430 R3PF4 | 3' X ROLLO  | 1                  | 1         | 133488.93  | 133488.93  |
|   | TOTAL   |           |             | 2                  | 2         | 237344.70  |            |

## Trazabilidad de cada valor

**Renglón 1** — concepto `B030642600`, descripción `BP430R3PF40.892X1219.2`
- espesor `0.892 mm` → **CAL. 20** (tabla lámina)
- ancho `1219.20 mm` → **4'**
- largo `ROLLO` → rollo ⇒ `MEDIDA = "4' X ROLLO"`, fuerza lámina/calibre
- acero `430` + acabado `R3` + recub `PF4` → `SERIACION = "430 R3PF4"` (recub concatenado, estilo histórico)
- `TOTAL = 103855.77` (XML `Concepto/@Importe`; ya incluye sobrecargo: 73,416.95 + 30,438.82)
- proforma línea de `B030642600`: PIEZAS `1` ⇒ `PIEZAS=1`, `TARIMAS=1`
- `COSTO = 103855.77 / 1 = 103855.77`

**Renglón 2** — concepto `B043922600`, descripción `BP430R3PF40.610X0914.4`
- espesor `0.610 mm` → **CAL. 24** (regla fija; nunca `0.024"`)
- ancho `914.40 mm` → **3'**
- largo `ROLLO` ⇒ `MEDIDA = "3' X ROLLO"`
- `SERIACION = "430 R3PF4"`
- `TOTAL = 133488.93` (101,410.88 + 32,078.05)
- proforma `B043922600`: PIEZAS `1` ⇒ `PIEZAS=1`, `TARIMAS=1`
- `COSTO = 133488.93`

## Por qué dos renglones y no uno

Ambos conceptos comparten acero `430` y acabado `R3`, **pero la medida difiere**
(espesor/ancho distintos): `0.892/1219.2` vs `0.610/914.4`. Distinta medida ⇒ **distinta
partida** ⇒ dos renglones. No se suman.

## Cuadre de control
`Σ TOTAL del bloque = 237,344.70` debe ser igual al `SubTotal` del CFDI (`237344.70`). ✔
