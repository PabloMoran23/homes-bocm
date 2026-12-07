# Hontanares de Eresma — INE 40101

Verificación y captura en vivo: 2026-12-06.

## Tablón municipal

Fuente oficial: [Tablón de anuncios de la sede electrónica](https://hontanaresdeeresma.sedelectronica.es/board/).
La sede usa Gestiona; el manifest configura `anuncios.enabled: true` y esa URL,
y el paso de captura usa `municipio.gestiona_board.read_board` sin filtros por
tema, categoría o fecha. La portada [Inicio de la sede](https://hontanaresdeeresma.sedelectronica.es/info.0)
expone también el tablón y muestra sus avisos recientes.

Captura real mediante `municipio.anuncios_runner.update`: **8 avisos**, un
listado/página, **0 clics de paginación**, `truncated: false`, `complete: true`.
La respuesta del tablón fue HTTP 200. No apareció control «Mostrar más» en el
listado; tampoco se encontró un archivo histórico público enlazado desde la
sede. El tablero de la sede es el único listado oficial dedicado identificado.

Registros capturados, todos con categoría original `Anuncios`, procedimiento,
expediente y fecha de publicación documentados por la sede:

- 2026-12-03: anuncio de celebración del Pleno 5/2026, `PLN/2026/5`,
  procedimiento «Convocatoria de El Pleno».
- 2026-12-03: anuncio de celebración de la Comisión Especial de Cuentas 4/2026,
  `CEC/2026/4`, procedimiento «Convocatoria de La Comisión Especial de Cuentas».
- 2026-12-02: cinco documentos asociados al expediente `703/2026`, procedimiento
  «Contrataciones»: Anexo I, Anexo II, anuncio de licitación, pliego de cláusulas
  administrativas particulares y pliego de prescripciones técnicas. La
  descripción de la sede los agrupa bajo la licitación del bar de las piscinas.
- 2025-08-14: plan económico-financiero 2025-2026, `494/2025`, procedimiento
  «Planificación Presupuestaria».

Los documentos usan URL oficial de vista previa y UUID Gestiona; el lector forma
IDs deterministas con el host y el UUID. La fuente no dio fecha fin para las ocho
filas. Fechas indicadas son fechas de publicación, no fechas inferidas de los
títulos. Los archivos adjuntos que figuran como filas del propio tablón se
conservan como registros separados.

## Otras fuentes y alcance

- La sede enlaza el [Perfil de contratante](https://contrataciondelestado.es/wps/portal/!ut/p/b0/DcexCoAgEADQr2k-oaEIHKypuSBzO1DjSE8LK-jr620PDGgwjDdtWCgxhv-rdS4H4r3L7vQUhsTlxIJcHCxgwJDtM6z3NQq1UXs0nqc06_qtRPMoKSHHqD6hVcvN/),
  un servicio de contratación separado. No se suma a la captura del tablón.
- La [sede de la Diputación de Segovia](https://sede.dipsegovia.es/info.0)
  enlaza el BOP provincial general. No se encontró un archivo dedicado a
  Hontanares de Eresma en ese enlace; queda fuera del conjunto municipal.
- [Hontanares de Eresma Informa (Bandomóvil)](https://hontanaresdeeresma.bandomovil.com/)
  es un canal de comunicaciones municipales. No se identificó como archivo
  oficial de edictos ni tablón legal, por lo que se anota como enlace útil y no
  como feed sustituto.

No se encontró un inventario municipal fiable de proyectos urbanísticos. Las
publicaciones individuales que pudieran aparecer en boletines generales no
forman un feed municipal de proyectos verificable; por ello
`proyectos.enabled: false`. Licencias y calendario también quedan desactivados,
y `geocode.jitter_missing: false`.

## Evidencia y validación

La salida local del runner está en `evidence/anuncios.jsonl` y
`evidence/anuncios_state.json`. Conserva los títulos, categoría, expediente,
procedimiento, descripciones, fechas explícitas y enlaces del documento oficial.

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_hontanares_de_eresma -v`:
2 pruebas correctas. Cubren un aviso de empleo (no urbanístico), metadatos de
origen y lectura/deduplicación de páginas múltiples mediante el lector compartido.
