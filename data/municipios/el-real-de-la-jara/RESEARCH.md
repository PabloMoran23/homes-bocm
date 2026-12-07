# El Real de la Jara — 41080

Investigación y captura: 6 de diciembre de 2026.

## Anuncios oficiales

La web municipal enlaza su Sede Electrónica y, desde ella, el **Tablón Electrónico de Edictos** oficial: [tablón municipal](https://sede.elrealdelajara.es/tablon-1.0/do/entradaPublica?ine=41080). Está alojado por Diputación de Sevilla, identifica la entidad como `REAL DE LA JARA (EL)` y filtra por el código INE `41080`; es la réplica dedicada del tablón municipal. El adaptador consulta el listado público completo sin filtros y sigue sus enlaces de paginación. Los documentos se sirven desde el propio dominio oficial de la sede.

La portada del tablón ofrece dos páginas numeradas. La captura recorrió ambas y obtuvo **18 avisos**; la segunda página enlaza de vuelta a la primera y no ofrece otra página. La fuente no mostró una vista ni enlace de archivo histórico. Por ello, la lectura se considera completa respecto del tablón público expuesto, pero no recupera anuncios ya retirados del tablero.

| Categoría publicada | Avisos |
| --- | ---: |
| Bandos | 9 |
| EDICTO | 7 |
| Empleo | 1 |
| Contratación | 1 |

Los 18 avisos conservan su categoría y origen/procedimiento, referencia, título/extracto, URL del edicto, URL permanente y las fechas explícitas de publicación y caducidad. La fecha de publicación observada va de **2025-01-02** a **2026-11-23**; la caducidad, de **2026-12-23** a **2027-12-31**. En esta lectura las 18 filas incluyen ambas fechas. Se capturaron avisos de empleo, contratación y bandos junto con el resto, sin filtros temáticos.

No se encontró un archivo histórico del tablón. El portal municipal publica además noticias y documentos de actualidad, pero no los identifica como un listado alternativo del tablón oficial; no se mezclan esos contenidos con los edictos. La sede enlaza también el [BOP de Sevilla](https://bopsevilla.dipusevilla.es), el BOJA y contratación electrónica provincial. El BOP general y el servicio de contratación son canales separados, no espejos dedicados del tablón municipal, y quedan fuera de esta captura.

## Planeamiento municipal

El portal de transparencia municipal mantiene una ficha de [planeamiento y documentos del PBOM](https://transparencia.elrealdelajara.es/es/transparencia/indicadores-de-transparencia/indicador/Plan-General-de-Ordenacion-Urbana-PGOU-y-los-mapas-y-planos-que-lo-detallan-00059/). Publica el Plan Básico de Ordenación Municipal, expediente **92/2023**, con el anuncio de aprobación inicial y 14 documentos enlazados (memorias, normativa, planos, catálogo y anexos). El acuerdo de aprobación inicial indica la fecha **2026-09-03**. El adaptador emite un registro de planeamiento y conserva el inventario documental enlazado; no afirma vigencia definitiva ni deriva geometría de los documentos. También enlaza el planeamiento anterior y la adaptación de 2016, pero no se reconstruyen expedientes a partir de referencias generales.

La ficha de transparencia es un feed municipal verificable de planeamiento, así que `proyectos.enabled` permanece activo. No se verificó un registro público de licencias concedidas; `licencias.enabled` está desactivado. No se publica calendario oficial de ejecuciones municipales; `schedule.enabled` queda desactivado y `geocode.jitter_missing` permanece desactivado.

## Validación y evidencia

- `python -m unittest municipio.test_el_real_de_la_jara`: **3 tests correctos** con el intérprete `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python`. Incluyen un aviso no urbanístico, recorrido de dos páginas y parseo del feed PBOM.
- Captura en vivo mediante `municipio.anuncios_runner.update`, con `manifest._output_dir` apuntando a `evidence/`: `status=ok`, `rows=18`, `clicks=1`, `truncated=false`, estado completo.
- La evidencia local de anuncios está en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`; la salida local del feed urbanístico está en `evidence/proyectos.jsonl`.

## Fuentes

- [Web oficial del Ayuntamiento](https://www.elrealdelajara.es/)
- [Sede Electrónica](https://sede.elrealdelajara.es/)
- [Tablón de edictos municipal](https://sede.elrealdelajara.es/tablon-1.0/do/entradaPublica?ine=41080)
- [Portal municipal de transparencia: PBOM y planeamiento](https://transparencia.elrealdelajara.es/es/transparencia/indicadores-de-transparencia/indicador/Plan-General-de-Ordenacion-Urbana-PGOU-y-los-mapas-y-planos-que-lo-detallan-00059/)
- [BOP de Sevilla](https://bopsevilla.dipusevilla.es) y [contratación electrónica provincial](https://sedeelectronicadipusevilla.es/LicytalSede/jsp/index.faces?cif=P4108000C): enlaces útiles de la sede, fuera del alcance del tablón municipal.
