# Usansolo: fuentes municipales

## Tablón de anuncios

- Lista oficial en castellano: https://www.usansolo.eu/es-ES/ayuntamiento/tablon-anuncios/Paginas/default.aspx
- Espejo oficial en euskera: https://www.usansolo.eu/eu-ES/udala/iragarki-taula/Orriak/default.aspx
- Adaptador: `municipio.adapters.usansolo:UsansoloAyuntamientoAdapter`.
- Cobertura de captura en vivo (2026-12-07): se visitaron ambas páginas, se leyeron 32 documentos enlazados en castellano y 3 documentos adicionales del espejo en euskera, y se conservaron 35 avisos tras deduplicar por nombre de documento. El lector sigue enlaces explícitos de paginación si la lista los incorpora; en la captura observada no apareció un enlace siguiente ni un botón de carga adicional. El estado local quedó `complete: true`, `rows: 35`, `clicks: 0`.
- Los avisos cubren materias diversas: bandos, ordenanzas, padrones tributarios, empleo/tribunales, subvenciones, censo/jurados, terrazas, aparcamientos y otros documentos municipales. No hay filtros por categoría o fecha. Cada registro conserva título, URL oficial del PDF, nombre del documento como identificador de origen y URL de la página fuente. La lista no expone expediente, categoría, procedimiento, fecha de publicación ni fecha de fin; por eso esas fechas quedan vacías. Los prefijos de fecha que aparecen en algunos nombres de archivo se conservan como parte del identificador y no se interpretan como fecha de publicación.
- Los PDFs se enlazan directamente desde la lista; no se extrajo ni se almacena una copia local de sus contenidos. La captura resultante está en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.
- El Boletín Oficial de Bizkaia es una gaceta provincial general y la Plataforma de Contratación de Euskadi es un servicio separado. No se incorporan sus feeds generales a este tablón municipal. El ayuntamiento también publica avisos en el BOB, por ejemplo en https://www.bizkaia.eus/lehendakaritza/Bao_bob/2026/02/09/II-523_cas.pdf; se deja como enlace de consulta y no se reporta esa fuente fuera de alcance como un fallo del tablón. No se encontró un espejo provincial dedicado al tablón de Usansolo.

## Planeamiento y licencias

- No se identificó un inventario municipal independiente y verificable de expedientes de planeamiento; `proyectos.enabled: false`. Los avisos urbanísticos que aparezcan en el tablón sí se capturan dentro de anuncios, junto con todas las demás materias. No se infieren proyectos ni coordenadas a partir de títulos.
- `licencias.enabled: false`: no se verificó un registro público de licencias concedidas.
- `schedule.enabled: false`; `geocode.jitter_missing: false`.

## Validación

- `python -m unittest municipio.test_usansolo`: 2 pruebas correctas.
- Captura ejecutada mediante `municipio.anuncios_runner.update` con `manifest._output_dir = evidence/`: 35 registros, sin truncamiento.
