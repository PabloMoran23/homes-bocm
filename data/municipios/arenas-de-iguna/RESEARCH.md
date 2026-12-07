# Arenas de Iguña — INE 39004

Verificación y captura pública: 2026-12-06.

## Tablón municipal y cobertura

- [Tablón oficial de la sede electrónica](https://arenasdeiguna.sedelectronica.es/board/) — HTTP 200, Gestiona. Se configura el lector compartido `municipio.gestiona_board`; el tablón no ofrece paginación con «Mostrar más» en la lectura comprobada.
- [Inicio de la sede electrónica](https://arenasdeiguna.sedelectronica.es/info.0) — expone una selección de avisos recientes que enlaza a los mismos documentos del tablón. No es un listado adicional.
- [Web oficial del Ayuntamiento](https://aytoarenasdeiguna.org/) — su portada y navegación remiten a la sede para trámites; las páginas [Ordenanzas municipales](https://aytoarenasdeiguna.org/ordenanzas-municipales/) y [Documentos](https://aytoarenasdeiguna.org/documentos/) no presentan otro índice general de anuncios.

El tablón devuelve **8 avisos** en una sola página, todos preservados sin filtrar por materia. Hay avisos bajo las categorías originales `Anuncios` y `Bandos`; se conservan también los procedimientos originales `Padrón Fiscal`, `Concesión de Subvenciones`, `Aprobación o Modificación de Ordenanza Fiscal Reguladora` y `Procedimiento Genérico`. La fecha de publicación documentada más antigua es **2024-12-18** y la más reciente **2026-12-03**. La fuente facilita título, expediente, procedimiento, categoría, descripción, fecha de publicación e hipervínculo de previsualización documental. No aporta fecha de fin en los registros capturados.

La portada de la sede muestra tres avisos recientes y no es una fuente extra: sus documentos aparecen en el tablón. En la página del tablón comprobada no se encontró acceso a un archivo histórico ni otro listado municipal de anuncios; los ocho registros observados incluyen avisos de 2024 y 2025 además de los recientes. No se afirma que el tablón sea un archivo histórico exhaustivo.

El [Boletín Oficial de Cantabria](https://boc.cantabria.es/) publica anuncios generales de muchas entidades y ofrece búsquedas por entidad, pero no se verificó un espejo o archivo dedicado exclusivamente al Ayuntamiento de Arenas de Iguña. Es una referencia útil para localizar publicaciones oficiales, pero no se mezcla aquí con el tablón municipal. Los servicios generales de contratación también quedan fuera del alcance de este tablón.

## Planeamiento y licencias

La web municipal consultada no ofrece un feed estructurado y fiable de expedientes de planeamiento. La página de ordenanzas es una página informativa sin inventario legible de proyectos, y los documentos patrimoniales publicados no constituyen una fuente de expedientes de planeamiento. Por ello `proyectos.enabled: false`; no se fabrican proyectos ni coordenadas. No se verificó un registro público de licencias concedidas, así que `licencias.enabled: false`. También `schedule.enabled: false` y `geocode.jitter_missing: false`.

## Extracción y evidencia

Captura en vivo mediante `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`: **8 registros, 0 clics de paginación, `truncated: false`, `complete: true`**. La lectura directa de la página devuelve los mismos ocho registros. Los IDs son los generados por el lector compartido a partir del host de sede y el UUID del documento. Los avisos nuevos permanecen con `clase: pendiente` para clasificación posterior.

La respuesta HTML original de la página oficial y los archivos `anuncios.jsonl` y `anuncios_state.json` se conservan en el directorio `evidence/` de la ejecución local.

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_arenas_de_iguna` — 2 pruebas correctas. Cubren un aviso no urbanístico con sus metadatos y la paginación Wicket hasta el marcador final del lector Gestiona.
