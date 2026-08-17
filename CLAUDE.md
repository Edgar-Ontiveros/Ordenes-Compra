# CLAUDE.md — Procesador de Órdenes Outokumpu → formato de captura SAP

> Este archivo es la **especificación autoritativa** del proyecto. Claude Code lo lee en cada
> sesión. Si el código y este archivo difieren, gana este archivo (o pregunta al usuario).

## 1. Propósito

Herramienta interna que recibe los documentos de una compra a **OUTOKUMPU MEXINOX**
(factura CFDI y remisión/proforma), extrae y clasifica el material, calcula el costo por pieza
y produce un **formato tabular** que un operador **captura manualmente** en SAP.

**No hay integración con SAP.** La salida es un artefacto legible (Excel + tabla en pantalla)
para teclear a mano. La meta es eliminar el trabajo manual de leer PDFs, convertir medidas,
agrupar partidas y sacar costos.

## 2. Glosario de dominio

- **Remisión / Proforma**: documento de embarque (`..._PROFORMA.PDF`, dice "Documento sin valor
  fiscal"). Lista las **líneas** físicas enviadas. **Única fuente de PIEZAS y de TARIMAS.**
- **Factura (CFDI)**: comprobante fiscal. Llega como **XML** (preferente) y/o **PDF**. Fuente del
  **IMPORTE** por concepto (ya incluye el sobrecargo de aleación) y de los atributos del material.
- **Partida**: grupo de material con **mismo acero + mismo acabado + misma medida**. Si cualquiera
  de esos tres difiere, es **otra partida**. Cada partida = un renglón en la salida.
- **Tarima**: **una línea de la remisión**. Si varias líneas comparten acero+acabado+medida, cada
  línea cuenta como una tarima dentro de esa partida. (Dato poco relevante, pero va en el formato.)
- **Calibre**: espesor de **lámina** expresado como `CAL. NN`.
- **Lámina vs Placa**: lámina → calibre; placa → fracción de pulgada (`1/4"`, `3/16"`, …).
- **Rollo (bobina)**: material que llega en rollo; el largo no es numérico ("ROLLO"). **Siempre
  se trata como lámina (calibre), nunca fracción.** Poco común.
- **Seriación**: etiqueta `<acero> <acabado><recub>` concatenando el recubrimiento sin espacio
  (p.ej. `304 2B` sin recub, `430 P3LFC`). Coincide con el Excel histórico. **El recubrimiento
  NO entra en la llave de agrupación** (se agrupa por acero+acabado+medida), pero **sí se muestra**
  en la seriación.
- **Sobrecargo**: recargo de aleación. En la proforma aparece como línea aparte (SUBTOTAL +
  SOBRECARGO). **No se usa**: el importe de la factura ya lo incluye.

## 3. Entradas y fuentes preferidas

Por cada **factura** se procesa **una orden** (un bloque de salida). Una remisión puede agrupar
varias facturas → varias órdenes.

| Dato                         | Fuente preferida                        | Respaldo                |
|------------------------------|-----------------------------------------|-------------------------|
| Importe por concepto         | **XML** `cfdi:Concepto/@Importe`        | PDF factura (frágil)    |
| Acero/Acabado/Recub/medidas  | **XML** Addenda `adendaMexinox`         | PDF factura / proforma  |
| Folio, Serie, O.C., Remisión | **XML** atributos + Addenda             | PDF                     |
| **PIEZAS por línea**         | **PROFORMA PDF** (columna PIEZAS)       | — (obligatorio)         |
| **# TARIMAS**                | **PROFORMA PDF** (conteo de líneas)     | —                       |

**Por qué XML y no PDF de la factura:** el CFDI trae todo estructurado, incluida una **Addenda de
Mexinox** con `Acero, Acabado, Recubrimiento, Ancho, Largo, Espesor, Empaque, Importe` por
concepto. Parsear XML es determinista; parsear el PDF es frágil. El XML llega en el mismo correo.
**El sistema acepta XML y/o PDF de la factura y prioriza XML cuando existe.** La proforma solo
existe en PDF (no hay XML), por eso PIEZAS/TARIMAS salen de ahí.

**Llave de unión factura↔proforma:** el **código de producto** (`NoIdentificacion` en el XML =
`EMPAQUE` en la proforma, p.ej. `B030642600`). La proforma y la factura que corresponden entre sí
comparten además el **No. de documento** (= Folio, p.ej. `343186`).

## 4. Algoritmo (preciso)

Para cada factura:

1. **Parsear XML** → lista de conceptos. Por concepto, de la Addenda:
   `{ empaque, acero, acabado, recubrimiento, ancho_mm, largo (num|"ROLLO"), espesor_mm, importe }`.
   Si no hay XML, parsear el PDF de la factura (respaldo).
2. **Parsear PROFORMA PDF** → lista de líneas. Por línea extraer mínimo `{ empaque, piezas }`.
   Conservar duplicados (cada línea = una tarima). Ignorar líneas SUBTOTAL/SOBRECARGO/TOTAL.
3. **Convertir medidas** por concepto (ver §6) → `calibre_o_fraccion`, `ancho_ft`, `largo_ft|ROLLO`,
   `medida_str`, `needs_review`.
4. **Agrupar conceptos en partidas** por llave `(acero, acabado, MEDIDA mostrada)` — es decir
   `(acero, acabado, calibre/fracción, ancho_ft, largo_ft)`. El recubrimiento **no** entra en la
   llave. Dos espesores distintos que convierten al mismo calibre cuentan como la misma medida.
   - `TOTAL` = Σ importe de los conceptos del grupo (de la factura).
   - `SERIACION` = `f"{acero} {acabado}{recub}"` (recub sin espacio; p.ej. `430 P3LFC`, `304 2B`).
   - `CALIBRE` y `MEDIDA` = del concepto (idénticos dentro del grupo).
5. **Piezas y tarimas** desde la proforma, casando por `empaque` (un grupo puede abarcar varios
   códigos si difieren solo en recubrimiento):
   - `PIEZAS` = Σ piezas de las líneas de proforma cuyo `empaque` ∈ códigos del grupo.
   - `TARIMAS` = conteo de esas líneas.
6. **`COSTO` = `TOTAL / PIEZAS`** (con `PIEZAS>0`; si 0 → `needs_review`).
7. **Renglón TOTAL** del bloque: Σ PIEZAS, Σ TARIMAS, Σ TOTAL.
8. **Validaciones** (marcar `needs_review`, nunca abortar):
   - Concepto de factura sin línea de proforma que lo case → no hay piezas.
   - Espesor que no casa en ninguna tabla → revisar.
   - Σ importe del bloque ≠ Subtotal del CFDI → revisar (descuadre).

## 4.1 Versatilidad: SIN catálogo de aceros (requisito clave)

El programa debe agrupar **cualquier** tipo de acero, acabado, recubrimiento y medida que llegue,
**sin depender de ninguna lista predefinida**. Esto YA es así por diseño y no debe romperse:

- **Acero / acabado / recubrimiento son data-driven**: se leen tal cual del XML y se usan como
  cadenas. No hay (ni debe haber) un catálogo de aceros en el código. Un acero nuevo (p.ej. `201`,
  `316L`, `409`, `2205`…) o un acabado nuevo (`BA`, `N4`, `HRAP`…) **funciona sin tocar el código**:
  se agrupa por lo que venga y se muestra en SERIACION como `f"{acero} {acabado}{recub}"`.
- **La agrupación es genérica**: llave `(acero, acabado, MEDIDA mostrada)`. No se asume ningún valor
  concreto; cualquier combinación distinta = partida distinta, cualquier combinación repetida = se
  suma. Probado con 304 y 430 en el mismo documento (se separan/ suman correctamente).
- **Lo único tabulado son las CONVERSIONES de medida** (espesor→calibre/fracción, ancho/largo→pies),
  porque son equivalencias físicas, no un catálogo de productos. Esa tabla:
  - es **independiente del tipo de acero** (un solo cuadro de calibres para todo);
  - cubre anchos/largos arbitrarios vía `round(mm/304.8)` además de la tabla;
  - se **extiende editando solo `conversion_tables.yaml`** (agregar un calibre/fracción = una línea);
  - ante un espesor/medida no reconocido, **marca `needs_review`** (el renglón se muestra con los mm
    crudos para que el operador lo resuelva) — **nunca descarta ni inventa**.

Regla práctica: el código no debe contener `if acero == "304"` ni listas tipo `ACEROS_VALIDOS`. Todo
lo específico de acero/acabado/medida viene de los datos o de `conversion_tables.yaml`.

## 5. Mapeo de campos de salida (encabezado del bloque)

| Campo salida | Origen Outokumpu                         | Ejemplo 343186 |
|--------------|------------------------------------------|----------------|
| `O.C. ANT`   | `OrdenCompra` (Addenda) / PED. CTE       | `21005132`     |
| `REMISION`   | `Remision` (Addenda) / proforma          | `44270`        |
| `FACTURA #`  | `Folio` del CFDI                         | `343186`       |

Columnas de datos (orden canónico, según plantilla EDITABLE; **no** el orden inconsistente de las
hojas reales): `A=CALIBRE | B=SERIACION | C=MEDIDA | D=CANTIDAD DE PIEZAS | E=# TARIMAS | F=TOTAL | G=COSTO`.

## 6. Conversión de medidas

Toda la lógica de tablas vive en **`conversion_tables.yaml`** (cargarlo; no hardcodear).
Resumen operativo:

- **Rollo** (largo no numérico): siempre lámina → `CALIBRE` por tabla; `MEDIDA = "<ancho> X ROLLO"`.
- **Lámina** (espesor casa en `lamina_calibre`, CAL. 7–30): `MEDIDA = "<ancho> X <largo>"` (pies).
- **Placa** (espesor casa en `placa_fraccion`, ≥ 3/16"): la fracción va en la columna CALIBRE/medida
  según convención (`X" X X' X X'`).
- **Sin match** de espesor en ninguna tabla → `needs_review = true`, no interpolar.
- `0.610 mm` → **CAL. 24** (regla fija, nunca `0.024"`).
- Anchos/largos: match por tabla **o** `round(mm/304.8)` dentro de tolerancia.

## 7. Salida

1. **Excel `.xlsx`** que **replica el formato existente** (`Formato_Ordenes.xlsx`): **una hoja por
   factura/orden**, encabezado en fila 1, headers en fila 2, renglones de datos, renglón `TOTAL`.
   `COSTO` como **valor** redondeado a 2 decimales (configurable a fórmula `=F/D` o precisión completa).
   Celdas con `needs_review` resaltadas.
2. **JSON** estructurado para la UI / tabla en pantalla (mismo contenido + banderas de revisión).

## 8. Reglas que NO se deben violar (anti-errores)

- **El importe SIEMPRE sale de la factura/XML**, nunca de la proforma. La proforma solo aporta
  PIEZAS y conteo de tarimas. No reconstruir base + sobrecargo.
- **Rollo nunca usa fracción**, siempre calibre.
- **No adivinar** un calibre/fracción si el espesor no casa: marcar para revisión.
- **Recubrimiento NO agrupa** (se agrupa por acero + acabado + medida) **pero SÍ se muestra** en
  seriación (`430 P3LFC`, `304 2B`).
- En la proforma, **ignorar la línea "Cargo por Skid Emp."** y las líneas SUBTOTAL/SOBRECARGO/
  TOTAL: solo cuentan las líneas con código de producto `H\d{9}` (cada una = una tarima).
- Agrupar es por **mismo acero + acabado + medida**; cualquier diferencia = nueva partida.
- No usar `localStorage` ni nada de almacenamiento del navegador en el frontend.

## 9. Casos de prueba dorados (obligatorios en la suite)

### 9a. Caso PRINCIPAL — Factura 343185 (lámina, multi-partida, multi-tarima). Validado.
Entrada: `samples/1004_B_343185_20260612.xml` + `samples/1004_B_343185_20260612_PROFORMA.PDF`.
Ver `docs/salida_esperada_343185.md`. Encabezado `O.C. ANT=21005403 · REMISION=5088 · FACTURA #=343185`.
8 partidas; TOTAL `771 piezas / 14 tarimas / 1796870.05` (= SubTotal CFDI). Confirma: suma de piezas
entre tarimas, exclusión del "Cargo por Skid", y mismo calibre separado por acero/medida. Ejemplos:
`CAL. 16 / 304 2B / 4' X 10' / 212 / 4 / 643530.97 / 3035.52` (4 tarimas),
`CAL. 18 / 430 P3LFC / 4' X 10' / 171 / 3 / 287369.38 / 1680.52` (3 tarimas).

### 9b. Caso ROLLO (poco común) — Factura 343186.
Entrada: `samples/1004_B_343186_20260612.xml` + `samples/1004_B_343186_20260612_PROFORMA.PDF`.
Ver `docs/salida_esperada_343186.md`. Encabezado `O.C. ANT=21005132 · REMISION=44270 · FACTURA #=343186`.

| CALIBRE | SERIACION  | MEDIDA      | PIEZAS | TARIMAS | TOTAL      | COSTO      |
|---------|------------|-------------|--------|---------|------------|------------|
| CAL. 20 | 430 R3PF4  | 4' X ROLLO  | 1      | 1       | 103855.77  | 103855.77  |
| CAL. 24 | 430 R3PF4  | 3' X ROLLO  | 1      | 1       | 133488.93  | 133488.93  |
| TOTAL   |            |             | 2      | 2       | 237344.70  |            |

## 10. Stack y convenciones

- **Backend Python 3.12**, **FastAPI** + **uvicorn**, **pydantic v2**, **lxml** (XML), **pdfplumber**
  (PROFORMA), **openpyxl** (xlsx), **PyYAML**. Tests **pytest**. Lint **ruff** + **mypy**.
- **Frontend robusto: React 18 + Vite + TypeScript + TailwindCSS** (componentes, estados de carga/
  error/vacío, drag-and-drop con validación, tabla por orden con badges de revisión, descarga).
- Empaquetado **Docker multi-stage** (build del frontend → servir `dist` estático desde FastAPI +
  API en una sola imagen) para montar en **AWS** (App Runner o ECS Fargate).
- Arquitectura de **adaptadores por proveedor** (`parsers/base.py` + `parsers/outokumpu.py`).
- Código **tipado**, funciones puras para conversión y cálculo (testeables sin IO).
- Sin secretos en el repo. Validar uploads (tipo/tamaño). Temporales efímeros + limpieza.
- Logging estructurado. Sin estado/DB en el MVP. Sin auth en el MVP.
