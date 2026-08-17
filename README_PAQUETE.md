# Paquete de arranque — Procesador de Órdenes Outokumpu

Este es el **contexto y los datos de prueba** para construir el proyecto con Claude Code.
Todavía **no contiene el código** del programa: ese lo genera Claude Code a partir de aquí.

## Qué hay en la carpeta

| Archivo | Para qué sirve |
|---|---|
| `PROMPT_CONSTRUCCION.md` | **El prompt que pegas en Claude Code** como primer mensaje. |
| `CLAUDE.md` | Especificación autoritativa. Claude Code la lee sola en cada sesión. |
| `conversion_tables.yaml` | Fuente única de verdad de las conversiones (calibre/fracción/pies). |
| `docs/reglas_conversion.md` | Explicación humana de la lógica de conversión y casos borde. |
| `docs/salida_esperada_343185.md` | Caso dorado **principal** (lámina, multi-partida). Validado. |
| `docs/salida_esperada_343186.md` | Caso dorado **rollo** (poco común). |
| `samples/` | Documentos reales (factura PDF + XML + PROFORMA) de 343185 y 343186 + `Formato_Ordenes.xlsx`. |

## Cómo usarlo

1. Copia **toda esta carpeta** a donde tienes corriendo Claude Code.
2. Abre Claude Code en la terminal dentro de esa carpeta.
3. Pega como **primer mensaje** el contenido completo de `PROMPT_CONSTRUCCION.md`.
4. Claude Code leerá `CLAUDE.md`, `conversion_tables.yaml` y los `docs/`, inspeccionará `samples/`
   y construirá por milestones (M1 conversiones → M7 Docker/AWS) con tests en cada paso.

La build se considera terminada cuando `test_golden_343185` reproduce exactamente su tabla
(**771 piezas / 14 tarimas / 1,796,870.05**, igual al SubTotal del CFDI).

## Notas de diseño (resumen)
- Backend **FastAPI**; frontend **React + Vite + TS + Tailwind**; **Docker multi-stage** para **AWS**.
- Agrupa **cualquier** acero/acabado/medida **sin catálogo** (data-driven). Ver `CLAUDE.md` §4.1.
- Importe de la **factura**; piezas y tarimas de la **proforma**. Carga a SAP **manual**.
