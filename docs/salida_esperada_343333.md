# Salida esperada — Factura 343333 (regresión: línea de proforma perdida)

Caso de **regresión** del bug del parser de proforma. Una línea de producto
(`H271152600`) vivía en un renglón cuyos caracteres quedaban a **2.45 pt** de un
renglón-bandera casi vacío (solo espacios + una `N` de estatus) que el PDF coloca
justo encima. `pdfplumber.extract_text()` (con `y_tolerance=3`) fusionaba ambos
renglones e intercalaba los espacios **dentro** del código de producto
(`H271152600` → `H 27 1 15 2 60 0`). El regex `[A-Z]{1,2}\d{9}` ya no casaba y la
línea se descartaba **en silencio**: el importe (de la factura) sí entraba, pero las
14 piezas no, inflando el costo por pieza de la partida CAL. 14.

**Causa raíz:** agrupamiento de caracteres por coordenada vertical roto por un
fragmento en coordenada intermedia.

**Corrección:** la proforma reconstruye sus renglones a partir de los caracteres
crudos (`page.chars`), agrupando por `top` con tolerancia menor a la separación
entre renglones. El fragmento-bandera cae en su propio grupo y, al no casar el
patrón de línea de producto, se ignora sin contaminar la línea válida vecina.

## Encabezado del bloque
- `O.C. ANT` = `21005403`   (Addenda `OrdenCompra`)
- `REMISION` = `5110`       (Addenda `Remision`)
- `FACTURA #` = `343333`    (CFDI `Folio`)

## Renglones (3 partidas)

| CALIBRE | SERIACION | MEDIDA   | CANTIDAD DE PIEZAS | # TARIMAS | TOTAL       | COSTO    |
|---------|-----------|----------|--------------------|-----------|-------------|----------|
| CAL. 24 | 304 2B    | 4' X 10' | 136                | 2         | 191565.76   | 1408.57  |
| CAL. 14 | 304 2B    | 4' X 10' | 175                | 6         | 660632.70   | 3775.04  |
| CAL. 16 | 304 2B    | 4' X 10' | 53                 | 1         | 159392.20   | 3007.40  |
| TOTAL   |           |          | 364                | 9         | 1011590.66  |          |

## Detalle de la partida afectada

**CAL. 14 / 304 2B / 4' X 10'** — 6 conceptos del XML, 6 líneas de proforma:
`H245442600 (38pz) + H270882600 (38pz) + H271122600 (36pz) + H271142600 (36pz) +
H271152600 (14pz) + H273362600 (13pz)` → PIEZAS **175** (no 161), TARIMAS **6**
(no 5), TOTAL 660632.70, COSTO 660632.70 / 175 = **3775.04** (antes, erróneo:
660632.70 / 161 = 4103.31).

## Reconciliación (red de seguridad)

Cuadres contra los totales de control del propio comprobante; si alguno falla, la
orden se marca `needs_review` con un aviso, en vez de entregar un número incorrecto
en silencio:

1. **Importe:** Σ importes del bloque = `SubTotal` del CFDI (`1011590.66`). ✔
2. **Peso:** Σ `Cantidad` (TN) de los conceptos = `TotalTN` de la addenda
   (`14.548`). ✔
3. **Conteo/cruce:** los 9 conceptos del CFDI tienen su línea en la proforma
   (9 líneas leídas). ✔

Para 343333 las tres cuadran y la orden sale **sin avisos** ni revisión.
