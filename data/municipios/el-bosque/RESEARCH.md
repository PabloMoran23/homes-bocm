# El Bosque (Cádiz)

## Anuncios oficiales

- Fuente capturada: [tablón de anuncios de la sede electrónica municipal](https://elbosque.sedelectronica.es/board/), plataforma Gestiona. Se utiliza `municipio.gestiona_board.read_board` con `anuncios.enabled: true`; no hay filtros por tema, categoría o fecha.
- La web municipal enlaza a esta misma sede desde su entrada [Sede Electrónica](https://www.ayto-elbosque.es/). La sede presenta el tablón con «Mostrar más»; no aparece un archivo histórico ni un acceso a otro listado municipal en las páginas públicas revisadas. El lector llegó al final de las publicaciones actualmente expuestas. Esto cubre las publicaciones activas mostradas por el tablón, no un histórico que la fuente no ofrece.
- No se añadió el [BOP de Cádiz](https://www.bopcadiz.es/) como fuente: es el boletín provincial general, separado del tablón municipal. El [Tablón electrónico de anuncios y edictos de Diputación](https://sede.dipucadiz.es/web/sede/tablon-electronico-de-anuncios-y-edictos) declara que contiene actos y comunicaciones emitidos por la Diputación; no es una réplica dedicada al Ayuntamiento de El Bosque. El portal también enlaza el [Perfil del Contratante](https://www3.dipucadiz.es/) provincial, servicio de contratación independiente. Ninguno se incorpora al conjunto del tablón municipal.

## Captura y campos

- Captura en vivo mediante `municipio.anuncios_runner.update`, con `manifest._output_dir` apuntando a `evidence/`, el 2026-12-06. Resultado: 13 anuncios, una pulsación de «Mostrar más», dos páginas HTTP consultadas y `truncated: false` (`complete: true`). Evidencia conservada en `evidence/anuncios.jsonl`, `evidence/anuncios_state.json`, `evidence/board-page-01.html` y `evidence/board-page-02.html`.
- Los 13 registros tienen título, URL de previsualización, expediente, descripción, categoría y procedimiento originales, y fecha de publicación documentada. Fechas disponibles: 2024-12-20 a 2026-12-04; las 13 carecen de fecha explícita de fin. Las URL de previsualización son enlaces públicos absolutos al documento; el tablón no ofrece un campo separado de adjuntos en sus filas.
- Categorías originales: Anuncios (10), Ayudas y Subvenciones (1), Presupuesto (1), Empleo Público (1). Los procedimientos originales se conservan en `anuncios.jsonl`, incluidos Disposiciones Normativas, Concesión de Subvenciones, Contrataciones., Convenios, Selecciones de Personal y Provisiones de Puestos, Elaboración y Aprobación del Presupuesto, Acceso a la Información Pública, Planificación y Ordenación de Personal, Padrón Fiscal y Elecciones. Las capturas quedan como `pendiente` para clasificación posterior.
- Cobertura: son los anuncios actualmente expuestos que devuelve el tablón público; el sitio no documenta un archivo público de anuncios retirados. La sede respondió correctamente, se siguió la paginación y no hubo páginas fallidas ni límite alcanzado.

## Planeamiento, licencias y enlaces relacionados

- La web municipal enlaza el portal [PBOM de El Bosque en Diputación](https://www.dipucadiz.es/asistencia-a-municipios/asistencia-tecnica/planeamiento-urbanistico/ayuntamientos/el-bosque/pbom/). La página identifica las NN.SS. de 2000, adaptadas parcialmente a LOUA, como planeamiento vigente, y señala que puede consultarse en [SITU@ de la Junta de Andalucía](https://ws132.juntadeandalucia.es/situadifusion/pages/search.jsf). El repositorio del PBOM está en fase de actos preparatorios y los documentos y cartografía aparecen como pendientes; además, la propia página advierte que su material no es documentación oficial. Por ello no se registró un feed fiable de expedientes de planeamiento: `proyectos.enabled: false`. Se puede volver a evaluar el portal cuando haya documentos oficiales verificables.
- `licencias.enabled: false`: no se verificó un registro público fiable de licencias concedidas. `schedule.enabled: false`; `geocode.jitter_missing: false`.

## Validación

- `python -m unittest municipio.test_el_bosque`: 2 pruebas correctas. Comprueban la delegación al lector compartido y una lectura paginada que conserva un anuncio de empleo no urbanístico, categoría, procedimiento, fecha ISO y URL de documento.
- Captura real: 13 registros y estado completo, según los archivos de evidencia citados arriba.
