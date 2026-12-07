# Pegalajar: fuentes y cobertura

Consulta en directo: 2026-12-06. Código INE `23067`, provincia de Jaén, Andalucía.

## Tablón municipal

- Fuente principal: [Tablón de anuncios de la sede electrónica de Pegalajar](https://pegalajar.sedelectronica.es/board/), plataforma Gestiona (`pegalajar.sedelectronica.es`). Se configuró `anuncios.enabled: true` y esa URL oficial como `anuncios.board_url`. El adaptador usa el lector compartido `municipio.gestiona_board.read_board`; después resuelve el PDF mostrado en la vista previa de cada anuncio.
- Página de presentación de la sede: [Inicio](https://pegalajar.sedelectronica.es/info.0). Muestra tres avisos recientes, duplicados dentro del tablón completo. No se trató como una fuente independiente.
- El control de listado ofrece «Mostrando: Todos» y el lector siguió «Mostrar más» hasta que el componente de paginación indicó fin. No se encontró una pestaña o archivo histórico separado en la sede. El tablón pudo leerse sin autenticación.
- Captura de `municipio.anuncios_runner.update`: 26 avisos, dos peticiones AJAX de paginación, `truncated: false`, `complete: true`. Se guardaron la página inicial y las dos respuestas AJAX en `evidence/board-page-01.html` a `evidence/board-page-03.html`, además de `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.
- Los 26 avisos tienen título, URL de vista previa y URL de PDF; los 26 muestran expediente, procedimiento, categoría, descripción y fecha de publicación. La categoría publicada es `Anuncios` en los 26; el procedimiento conserva el texto original de Gestiona. Hay fechas de publicación entre `2025-01-03` y `2026-12-04`; el tablón no mostró fecha de fin en ninguno. Las capturas nuevas quedan con `clase: pendiente`.
- La muestra incluye empleo, subvenciones, edictos catastrales, presupuesto y otros asuntos. No se aplicaron filtros por tema, categoría o fecha.

## Fuentes próximas que no se incorporan al tablón

- El [BOP de Jaén](https://bop.dipujaen.es/) es el boletín provincial general, no un archivo municipal dedicado; queda fuera del conjunto de anuncios, según el alcance solicitado. Publica edictos de Pegalajar y es útil como referencia complementaria. Un ejemplo es el [edicto 2026/2062](https://bop.dipujaen.es/descargarws.dip?anioExpedienteEdicto=2026&boletinSuplemento=0&ejercicioBop=2026&fechaBoletin=2026-05-18&numeroEdicto=2062&tipo=bop), que remite a la transparencia de la sede para documentos municipales.
- El [perfil de contratante](https://pegalajar.sedelectronica.es/contractor-profile-list) es un servicio de contratación separado, no el tablón. No se combina con los anuncios. La sede enlaza también el portal de transparencia; no se encontró dentro de él otro tablón municipal o archivo dedicado que amplíe el listado Gestiona.

## Planeamiento y proyectos

- La Diputación Provincial de Jaén mantiene un [registro municipal de desarrollo urbanístico](https://www.dipujaen.es/export/sites/default/galerias/galeriaDescargas/diputacion/dipujaen/infraestructuras-municipales/Urbanismo/documentacion/DESARROLLO-ACTUAL_JUNIO-25.pdf). La sección `067. PEGALAJAR` identifica NN.SS. como figura vigente y publica una tabla de actualizaciones con fecha impresa `2026-04-08`. Se guardó la fuente en `evidence/planning-register.pdf`.
- El adaptador de proyectos conserva 12 expedientes enumerados en el resumen de actualizaciones de 2022–2025. Preserva las fechas BOP y de acuerdo expresamente impresas, los títulos de la fuente y el enlace oficial al registro. El PDF también contiene un registro histórico más extenso de NN.SS.; la salida de proyectos cubre la tabla de actualizaciones recientes, no toda la historia urbanística. No se inventan coordenadas y `publication_ready` queda en `false`.
- Como referencia contextual, el [registro de planeamiento de la Junta de Andalucía](https://www.juntadeandalucia.es/boja/2006/84/19) confirma la aprobación de las NN.SS. de Pegalajar en 1994. No es un tablón municipal.

## Cobertura restante

La captura del tablón fue completa según la paginación pública observada y los PDF de los avisos fueron accesibles para los 26 registros. No se detectó una réplica municipal adicional ni un archivo histórico independiente. El BOP provincial general y la contratación independiente se documentan como enlaces útiles, pero no son fuentes del tablón municipal para este encargo. Licencias y calendario quedan desactivados; `geocode.jitter_missing` es `false`.
