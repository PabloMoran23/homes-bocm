# Castellar de Santiago — INE 13033

## Fuentes y cobertura

- [Tablón oficial de la Sede Electrónica](https://castellardesantiago.sedelectronica.es/board/) — HTTP 200; plataforma esPublico Gestiona. Se utiliza el lector compartido `municipio.gestiona_board.read_board`, sin filtros de texto, categoría o fecha. La página cargada el 2026-12-06 muestra nueve avisos y no expone botón de paginación en esta lectura. El lector devuelve `clicks: 0`, `truncated: false` y el estado de captura queda completo.
- [Inicio municipal](https://castellardesantiago.com/es/) — HTTP 200; muestra una selección de avisos y enlaza al tablón oficial. El panel no presenta un listado completo separado. El enlace histórico «Archivo de portada 2014-2022» corresponde a noticias de portada, no a un archivo oficial del tablón.
- La sede también enlaza al [Perfil de contratante](https://castellardesantiago.sedelectronica.es/contractor-profile-list), servicio separado de contratación, fuera de esta captura. Las publicaciones del [Boletín Oficial de la Provincia de Ciudad Real](https://bop.dipucr.es/) son del BOP general, sin un archivo dedicado exclusivamente al municipio identificado en la investigación; se excluyen conforme al alcance solicitado.

La captura real encontró **9 avisos**, de categorías originales diversas: Anuncios, Urbanismo, Presupuesto y Empleo Público. Las fechas explícitas de publicación van del **2026-01-07** al **2026-12-01**. Se conserva para cada registro la categoría, el procedimiento, el expediente, la descripción, la fecha explícita, el UUID del documento y su enlace oficial de previsualización. El tablón permite descargar una copia del documento desde su página de previsualización; el enlace público de previsualización queda como URL de fuente. No se asignan fechas de fin ausentes.

No se encontró un inventario o archivo de planeamiento separado con expedientes/proyectos verificables. El tablón general incluye avisos de urbanismo, pero no equivale a un feed de proyectos; por ello `proyectos.enabled: false`. No se verificó un registro público de licencias concedidas (`licencias.enabled: false`). Se mantienen `schedule.enabled: false` y `geocode.jitter_missing: false`.

## Pruebas y evidencia

- `python -m unittest municipio.test_castellar_de_santiago`: 2 pruebas correctas. Cubren la captura de un aviso de empleo (no urbanismo), normalización ISO de fecha y recorrido de una segunda página Gestiona simulada.
- Captura en vivo mediante `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`: `status: ok`, 9 filas, 0 clics, `truncated: false`, 9 clases `pendiente`. La evidencia está en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.
- El tablón no estaba vacío ni inaccesible. No se usaron sesiones autenticadas ni se escribieron sitios externos.
