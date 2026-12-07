# La Llosa — fuentes municipales

## Tablón oficial

- Fuente consultada: [Tablón de anuncios de la sede electrónica](https://lallosa.sedelectronica.es/board/).
- Plataforma: Gestiona (`lallosa.sedelectronica.es`). El manifest fija `anuncios.enabled: true` y `anuncios.board_url`; `LaLlosaAyuntamientoAdapter` delega en el lector compartido `municipio.gestiona_board.read_board`.
- Captura en vivo: 2026-12-06. La primera página del tablón y una página adicional cargada por «Más publicaciones» devolvieron 14 filas en total. El lector hizo 1 clic, no detectó repetición ni error, y marcó `complete: true` (`truncated: false`). Los JSONL y el estado de la captura están en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.
- Todas las categorías se conservaron, sin filtros: 3 avisos de «Empleo Público», 2 de «Urbanismo», 5 de «Anuncios» y 4 de «Órganos de gobierno». Procedimientos originales: 8 «Subvenciones Solicitadas a Otra Administración», 2 «Planeamiento General» y 4 «Elecciones».
- Las fechas explícitas de publicación capturadas van del 2023-07-06 al 2026-11-26; también aparecen 2026-10-08 y 2026-10-29. Cada fila conserva título, expediente, procedimiento, categoría, descripción, fecha cuando la sede la muestra, UUID y enlace absoluto de vista previa del documento. No se asignaron fechas no presentes en el listado.
- La sede muestra sus documentos mediante enlaces `preview-document` en el mismo tablón. No se encontró un enlace oficial a un archivo histórico independiente; la página visitada contiene también avisos con fecha de 2023. La captura es completa respecto de las publicaciones que devuelve actualmente ese listado paginado; no demuestra que incluya publicaciones retiradas o ya no visibles.
- La página inicial de la sede (`https://lallosa.sedelectronica.es/`) y su ruta informativa indexada (`https://lallosa.sedelectronica.es/info.0`) no se usaron como fuentes adicionales: la raíz entra en una redirección circular en el cliente de captura y la página `info.0` no se pudo abrir directamente. El tablón oficial sí respondió por HTTPS y su paginación fue leída. No se encontró un espejo municipal oficial del tablón.

## Fuentes oficiales relacionadas, fuera de esta captura

- [Ayuntamiento de La Llosa](https://www.lallosa.es/es): web municipal. Su sección de actualidad y su etiqueta «Obras» son noticias institucionales, no un segundo tablón oficial de edictos ni un inventario verificable de expedientes de planeamiento.
- [Boletín Oficial de la Provincia de Castellón](https://bop.dipcas.es/PortalBOP/informacion/): boletín provincial general alojado por la Diputación; se excluye por no ser un archivo dedicado al tablón municipal.
- La sede también enlaza el perfil de contratante. Es un servicio de contratación separado, por lo que queda fuera de esta captura municipal del tablón.

## Proyectos, licencias y programación

El tablón contiene publicaciones urbanísticas, entre ellas «Información pública de la Modificación Puntual nº 6 del PG.O.U de La Llosa» (publicada el 2026-10-29, procedimiento «Planeamiento General») y documentación del Plan Especial de minimización de impactos territoriales (2026-10-08). Esos registros ya quedan incluidos como anuncios. No se verificó un feed municipal de planeamiento o proyectos independiente y estructurado; por ello `proyectos.enabled: false`. No se encontró un registro público fiable de licencias concedidas (`licencias.enabled: false`). `schedule.enabled` y `geocode.jitter_missing` permanecen desactivados.

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_la_llosa` pasa. Las pruebas verifican que se conserva un anuncio de empleo (no urbanismo), que la paginación agrega una segunda página y que el adaptador usa el lector común.
