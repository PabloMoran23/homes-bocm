# Medina de Pomar — INE 09209

Verificado el 2026-12-07. Captura de anuncios públicos municipales con el lector
compartido de Gestiona.

## Tablón municipal

- Fuente principal, enlazada como «Tablón de anuncios» desde la web oficial:
  https://medinadepomar.sedelectronica.es/board/
- Web municipal y navegación de referencia:
  https://www.medinadepomar.net/
- La página del tablón respondió HTTP 200. El listado de Gestiona muestra diez
  filas por carga y se amplía con «Mostrar más» (AJAX); se recorrieron diez
  cargas adicionales, hasta que el control dejó de ofrecer otra página.
- Captura en directo mediante `municipio.anuncios_runner.update`: **98 avisos**,
  **10 clics de paginación**, `truncated: false` y `complete: true`. Evidencia
  local: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.
- Fechas de publicación expresas: 98/98, entre **2015-02-10** y **2026-12-02**.
  La fuente no mostró fecha de fin en ninguno de los 98 registros. Los 98
  conservan título, URL de previsualización, expediente, procedimiento,
  categoría y descripción.
- Categorías originales: Ordenanzas y reglamentos (54), Anuncios (31), Ayudas y
  Subvenciones (8), Empleo Público (4) y Presupuesto (1). No se filtraron temas.
  La captura incluye, entre otros, empleo, tributos, normativa y anuncios de
  exposición pública.
- Cada URL de registro es la previsualización oficial en
  `https://medinadepomar.sedelectronica.es/preview-document/<UUID>`. Se
  conservaron los IDs estables creados por el lector compartido a partir del
  host y la identidad del documento.

La web municipal enlaza el tablón de la sede, no un segundo índice o réplica
municipal de anuncios. Se revisó la navegación pública del tablón y no se
encontró una sección separada de archivo histórico. La lectura cubre los 98
registros que la propia lista pública expuso; las páginas históricas que no se
ofrezcan desde esta lista no se pueden inferir ni se inventan. La sede tiene
servicios separados de transparencia y perfil del contratante. El perfil de
contratante es un servicio de contratación independiente y queda fuera de esta
captura; el Boletín Oficial de la Provincia de Burgos general también queda
fuera. Los documentos del BOP publicados además en el tablón municipal sí se
capturan como avisos del tablón.

Enlaces útiles para consulta, fuera de la captura del tablón: portal municipal
https://www.medinadepomar.net/; sede electrónica
https://medinadepomar.sedelectronica.es/; perfil de contratante
https://medinadepomar.sedelectronica.es/contractor-profile-list; archivo
autonómico oficial de planeamiento PLAU
https://servicios.jcyl.es/PlanPublica/default_plau.do.

## Planeamiento y otros feeds

El registro PLAU de Castilla y León permite consultar planeamiento aprobado, pero
no se verificó un inventario municipal utilizable como feed de proyectos activos.
La web municipal publica noticias sobre la elaboración del PGOU/PECH, pero no
un listado completo y paginado de expedientes de planeamiento. Por eso
`proyectos.enabled: false`. Esto no afecta a los anuncios de urbanismo que ya
aparecen en el tablón y se capturan sin filtrar. No se verificó un registro
público de licencias concedidas; licencias y agenda quedan deshabilitadas.

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python
-m unittest municipio.test_medina_de_pomar` — 2 pruebas pasan. La prueba de
lectura simula dos páginas, comprueba el clic/página adicional, una convocatoria
de empleo no urbanística, la fecha ISO, la categoría y URL; la segunda prueba
comprueba la estabilidad del ID. La captura en directo produjo avisos, sin
fallos de página ni truncamiento.
