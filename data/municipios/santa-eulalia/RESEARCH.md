# Santa Eulalia: fuentes y cobertura

## Tablón oficial

- Tablón municipal Gestiona: <https://santaeulaliadelcampo.sedelectronica.es/board/>
- Sede electrónica municipal: <https://santaeulaliadelcampo.sedelectronica.es/info.0>
- Se utiliza el lector compartido `municipio.gestiona_board.read_board`; el manifest fija `anuncios.enabled: true` y la URL oficial del tablón.
- Captura en vivo mediante `municipio.anuncios_runner.update`: 15 avisos, una página inicial visitada, cero clics de paginación, `truncated: false` y estado completo. La respuesta oficial no mostró un control «Mostrar más» en esta lectura.
- La captura está preservada en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json` del lote. Cada registro conserva título, expediente cuando se publica, procedimiento, categoría original, descripción, fecha de publicación documentada, UUID y enlace oficial al documento.
- En esta lectura las fechas de publicación abarcan del 2026-06-01 al 2026-12-04; ninguna fila proporcionó fecha de fin. Hubo categorías `Anuncios` (13), `Empleo Público` (1) y `Presupuesto` (1), con procedimientos `Contrataciones` (6), `Contrataciones Patrimoniales` (2), `Elecciones` (2), `Procedimiento Genérico` (2), `Subvenciones Solicitadas a Otra Administración` (1), `Padrón Fiscal` (1) y `Planificación Presupuestaria` (1). No se filtraron anuncios por materia.
- El tablón Gestiona expone los documentos con enlaces preview; la captura mantiene esos enlaces como `url`. No se verificó un archivo histórico público adicional dentro de la sede.

## Fuentes relacionadas y límites

- El Boletín Oficial de la Provincia de Teruel está disponible en <https://www.boa.aragon.es/>. Es un boletín provincial general, no un espejo municipal dedicado, por lo que queda fuera de esta captura.
- La Plataforma de Contratación del Sector Público está en <https://contrataciondelestado.es/>. Es un servicio de contratación separado; los anuncios municipales que ya figuran en el tablón se capturan allí, sin añadir el feed general de contratación.
- La sede indica que los avisos accesibles en esta lectura corresponden al tablón vigente. El lector compartido sigue la paginación Gestiona «Mostrar más», identifica documentos por UUID y declara truncamiento ante límites o páginas fallidas. La lectura concreta terminó sin paginación ni fallos.
- No se localizó un feed municipal fiable de planeamiento ni un archivo oficial de expedientes urbanísticos verificables; `proyectos.enabled: false`. `licencias.enabled`, `schedule.enabled` y `geocode.jitter_missing` permanecen desactivados/false.

## Validación

- `python -m unittest municipio.test_santa_eulalia`: 2 pruebas correctas. Incluye un aviso general no urbanístico, fechas ISO, enlace/ID estable y recorrido de una segunda página.
- Captura en vivo: 15 avisos, completa; los nuevos registros quedan `pendiente` para clasificación posterior.
