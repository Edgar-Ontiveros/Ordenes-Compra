# Salida esperada — Factura 343185 (CASO DORADO PRINCIPAL, validado)

Caso **representativo** (lámina, varias partidas, partidas con varias tarimas, y un "Cargo por
Skid" en la proforma que debe excluirse). Resultado **validado con código** contra el XML + la
proforma reales. La suite debe reproducirlo exactamente.

## Encabezado del bloque
- `O.C. ANT` = `21005403`   (Addenda `OrdenCompra`)
- `REMISION` = `5088`       (Addenda `Remision`)
- `FACTURA #` = `343185`    (CFDI `Folio`)

## Renglones (8 partidas)

| CALIBRE | SERIACION | MEDIDA   | CANTIDAD DE PIEZAS | # TARIMAS | TOTAL        | COSTO     |
|---------|-----------|----------|--------------------|-----------|--------------|-----------|
| CAL. 12 | 304 2B    | 4' X 10' | 18                 | 1         | 94862.40     | 5270.13   |
| CAL. 14 | 304 2B    | 4' X 10' | 38                 | 1         | 145673.06    | 3833.50   |
| CAL. 16 | 304 2B    | 4' X 10' | 212                | 4         | 643530.97    | 3035.52   |
| CAL. 18 | 304 2B    | 4' X 10' | 132                | 2         | 332988.59    | 2522.64   |
| CAL. 20 | 304 2B    | 4' X 10' | 59                 | 1         | 107730.94    | 1825.95   |
| CAL. 18 | 430 P3LFC | 3' X 10' | 42                 | 1         | 57005.19     | 1357.27   |
| CAL. 20 | 430 P3LFC | 4' X 10' | 99                 | 1         | 127709.52    | 1290.00   |
| CAL. 18 | 430 P3LFC | 4' X 10' | 171                | 3         | 287369.38    | 1680.52   |
| TOTAL   |           |          | 771                | 14        | 1796870.05   |           |

## Detalle de agrupación (las que suman varias tarimas)

**CAL. 16 / 304 2B / 4' X 10'** — 4 conceptos del XML, 4 líneas de proforma (4 tarimas):
`H272502600 (161088.33, 53pz) + H272522600 (160677.16, 53pz) + H272532600 (161225.38, 53pz) +
H272552600 (160540.10, 53pz)` → TOTAL 643530.97, PIEZAS 212, TARIMAS 4, COSTO 643530.97/212 = 3035.52

**CAL. 18 / 304 2B / 4' X 10'** — 2 tarimas:
`H286122600 (166355.81, 66pz) + H286152600 (166632.78, 66pz)` → 332988.59 / 132 = 2522.64

**CAL. 18 / 430 P3LFC / 4' X 10'** — 3 tarimas:
`H251082600 (102569.81, 61pz) + H251092600 (102473.87, 61pz) + H251102600 (82325.70, 49pz)`
→ 287369.38 / 171 = 1680.52

## Reglas que este caso confirma
1. `COSTO = Σ importe (factura) / Σ piezas (proforma)`; las piezas se **suman** entre tarimas.
2. `# TARIMAS` = número de líneas de proforma del grupo.
3. La línea **"Cargo por Skid Emp."** de la proforma NO trae código de producto (`H\d{9}`) → se
   excluye. (Tampoco las líneas SUBTOTAL/SOBRECARGO/TOTAL.)
4. **Mismo calibre, distinto acero o medida = partidas separadas.** CAL. 18 aparece 3 veces
   (304 4'; 430 3'; 430 4') y CAL. 20 dos veces (304; 430).
5. **SERIACION = `<acero> <acabado><recub>`** (recubrimiento concatenado, sin espacio):
   `304 2B` (sin recub), `430 P3LFC`. Coincide con el Excel histórico.
6. **Cuadre:** Σ importes del bloque = `SubTotal` del CFDI (`1796870.05`). ✔

## Nota de agrupación
La **llave de agrupación** es `(acero, acabado, MEDIDA mostrada)` — es decir
`(acero, acabado, calibre/fracción, ancho_ft, largo_ft)`. El recubrimiento **no** entra en la
llave (regla del usuario), pero sí se muestra en SERIACION. En la práctica el recub correlaciona
con el acabado, así que no altera la agrupación.
