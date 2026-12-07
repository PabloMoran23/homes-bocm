# Investigación: Santo Domingo de la Calzada

Captura verificada el 2026-12-07 mediante acceso público de solo lectura.

## Anuncios oficiales

- Fuente principal: [Tablón de anuncios de la sede electrónica](https://santodomingodelacalzada.sedelectronica.es/board/), plataforma Gestiona. La [portada oficial de la sede](https://santodomingodelacalzada.sedelectronica.es/info.0) enlaza al tablón y muestra sus avisos recientes. La web municipal oficial también enlaza a esta sede: [Ayuntamiento de Santo Domingo de la Calzada](https://www.santodomingodelacalzada.org/).
- Se configuró `anuncios.enabled: true` y la URL oficial en `anuncios.board_url`. El manifest selecciona el adaptador municipal; al ser Gestiona, el runner usa `municipio.gestiona_board.read_board` compartido.
- Lectura real: 13 anuncios, una página inicial y un clic «Mostrar más» (segunda página), 13 IDs únicos, `truncated: false` y `complete: true`. No se aplicaron filtros por materia, categoría ni fecha. La captura incluye bandos, anuncios tributarios, convocatorias y extractos de órganos de gobierno, entre otros. Cada fila conserva título, expediente, procedimiento, categoría, descripción, fecha publicada, enlace al documento y el ID Gestiona estable. No se informaron fechas de fin ni adjuntos aparte del enlace de vista previa del documento.
- Fechas de publicación expresas capturadas: 2025-01-09; 2026-11-04, 2026-11-09, 2026-11-11, 2026-11-12, 2026-11-13, 2026-11-18, 2026-11-20 (dos avisos), 2026-11-25, 2026-11-27, 2026-12-01 y 2026-12-04. Reparto original de categorías: «Órganos de gobierno» (6), «Anuncios» (5), «Bandos» (2). El documento de 2025 estaba aún expuesto por la fuente y se conservó.
- Archivo: el tablón ofrece paginación «Mostrar más», que se siguió hasta que el lector compartido detectó el final. No se encontró un archivo público de anuncios separado en las páginas municipales/sede consultadas; el enlace «Archivo» del menú de la sede lleva a identificación electrónica, no a un archivo público de avisos. Por tanto no se configura otra fuente histórica separada. No se encontró una réplica oficial del tablón en una diputación.
- Fuera de alcance de esta captura: el [Boletín Oficial de La Rioja](https://web.larioja.org/bor-portada/boranuncio) general y el [Perfil del contratante](https://santodomingodelacalzada.sedelectronica.es/info.1) / servicio de contratación. Son fuentes oficiales útiles para otras consultas, pero no son una réplica dedicada del tablón municipal y no se usan para declarar incompleto el tablón.
- Evidencia reproducible de la lectura solicitada: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json` (salida del runner local, con `manifest._output_dir` establecido en `evidence/`).

## Planeamiento y proyectos

- El [Sistema de Información Urbanística de La Rioja (SIU)](https://www.larioja.org/territorio/es/ordenacion-territorio-urbanismo/siu-sistema-informacion-urbanistica) es una fuente oficial regional y declara mostrar planeamiento municipal vigente, modificaciones, desarrollos, expedientes y documentos de normativa/planos. Su [aplicación](https://siu.larioja.org/) incluye consulta municipal y es útil como referencia urbanística.
- En la verificación desde el entorno, la aplicación pública respondió HTTP 403 con un desafío anti-bot tanto en la portada como en la ruta municipal consultada (`https://siu.larioja.org/mapa_municipio.php?cod_ine=079`). No fue posible verificar ni descargar un registro municipal utilizable por lectura automatizada. No se halló un inventario municipal alternativo con expedientes y publicaciones actuales verificables. En consecuencia `proyectos.enabled: false`; no se generan proyectos con datos parciales o inferidos. La sección de ordenanzas del [sitio municipal](https://www.santodomingodelacalzada.org/ayuntamiento/ordenanzas-y-reglamentos/) no constituye un feed de expedientes de planeamiento.

## Configuración y validación

- Identidad: INE `26138`, provincia `La Rioja`, comunidad autónoma `la-rioja`.
- `licencias.enabled: false`; no se verificó un registro público fiable de licencias concedidas.
- `schedule.enabled: false`; no se verificó una fuente municipal fiable de ejecución/programación.
- `geocode.jitter_missing: false`.
- `python -m unittest municipio.test_santo_domingo_de_la_calzada`: 2 pruebas correctas. Cubren la captura de un aviso no urbanístico con categoría/fecha originales y la paginación de dos páginas mediante el lector compartido.
- Captura local: `municipio.anuncios_runner.update` terminó con `status: ok`, 13 filas, 1 clic, sin truncamiento.
