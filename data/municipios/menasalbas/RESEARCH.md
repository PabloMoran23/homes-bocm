# Menasalbas — INE 45098

Verificación de fuentes y captura en vivo: 2026-12-06.

## Fuentes de anuncios

La captura une tres listas oficiales, sin filtros por materia, categoría ni
fecha. El lector local consulta el tablón con la función compartida
`municipio.gestiona_board.read_board` y añade las páginas municipales específicas
de bandos y empleo. Los ID de cada origen son estables y se deduplican por ID.

1. Tablón oficial Gestiona: https://menasalbas.sedelectronica.es/board/ — HTTP
   200. La portada de sede https://menasalbas.sedelectronica.es/info.0 enlaza el
   tablón. La lectura devolvió **13 avisos**, 0 clics «Mostrar más», sin
   paginación pendiente. Cada fila aportó título, URL de previsualización, UUID
   documental, expediente, procedimiento, categoría, descripción y fecha de
   publicación. Fechas observadas: 2026-11-05 a 2026-12-03. Las filas no
   expusieron fin de vigencia ni adjuntos por separado.
2. Galería oficial «Bandos Municipales» de la portada:
   https://www.menasalbas.es/ — HTTP 200. Se recorrieron todas las imágenes de
   alta resolución del bloque `#bandos`, no solo las miniaturas inicialmente
   visibles. **33 bandos/avisos/notas** con enlace documental directo y pie
   publicado; fechas explícitas entre 2016-01-14 y 2023-04-10. Cuatro pies no
   incluyen una fecha completa y se dejaron sin fecha. Los títulos/tipos
   originales («Bando Municipal», «Aviso Municipal», «Nota Informativa») y los
   pies se conservan; el pie «En vigor» no se convierte en fecha final.
3. Archivo municipal de ofertas de empleo público:
   https://www.menasalbas.es/area-de-empleo-y-desarrollo-ofertas-empleo-publico.html
   — HTTP 200. Lista de una página, **10 anuncios**, fechas de publicación entre
   2026-02-03 y 2026-10-16. Se conservan título, descripción, fecha publicada y
   enlaces a bases, instancias y resolución cuando la lista los expone. No se
   infieren fechas de fin del plazo a partir del texto descriptivo.

La instantánea consolidada tiene **56 registros**: 13 tablón, 33 bandos y 10
empleo. Se visitaron las tres páginas fuente; no hubo clics de paginación,
errores de descarga ni límites detectados. **52** registros tienen fecha
explícita de publicación; cuatro bandos no la exponen. El intervalo total es
2016-01-14 a 2026-12-03. Todos los registros tienen título, URL y descripción;
13 filas del tablón incluyen expediente y procedimiento. Los 56 conservan su
categoría de fuente: las 33 imágenes tienen su enlace como adjunto y la lista de
empleo expone adjuntos en sus 10 entradas. No se vieron fechas finales
documentadas. Las capturas nuevas quedan como pendientes de clasificación.

## Otras fuentes oficiales revisadas

- Plenos: https://www.menasalbas.es/plenos-municipales.html — actas de sesiones,
  no listado de anuncios. El enlace «Ver + Plenos» lleva al archivo de actas.
- Perfil del contratante: https://www.menasalbas.es/perfil-del-contratante.html
  — dirige al perfil de la Plataforma de Contratación del Sector Público, un
  servicio de contratación separado. No se incorpora a esta captura municipal.
- El BOP de Toledo es el boletín provincial general y no se incluye como feed
  municipal. No se descubrió un archivo dedicado a Menasalbas alojado por la
  Diputación.

## Planeamiento, licencias y programación

La sede ofrece la sección de servicio «Urbanismo y Actividades» en
https://menasalbas.sedelectronica.es/citizen-service/03e0c001-6f36-474f-a469-80aa2914c8e3,
que presenta trámites, no un registro público fiable de proyectos o instrumentos
de planeamiento. La portada municipal dirige a «Urbanismo y Fomento Empresarial»
(https://www.menasalbas.es/fomento-empresarial.html), sin inventario verificable
de planeamiento. Por eso `proyectos.enabled: false`; la cobertura de proyectos no
se afirma. No se verificó un registro público de licencias concedidas, así que
`licencias.enabled: false`. La programación está deshabilitada y no hay
coordenadas que completar (`geocode.jitter_missing: false`).

## Validación y evidencia

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python
  -m unittest municipio.test_menasalbas`: 4 pruebas correctas. Cubren avisos no
  urbanísticos, paginación Gestiona con dos páginas, fechas explícitas en los
  bandos y fechas/adjuntos en empleo.
- Captura en vivo mediante `municipio.anuncios_runner.update` con
  `manifest._output_dir` apuntando a `evidence/`: `status: ok`, 56 filas,
  `truncated: false`, 0 clics y estado completo. La evidencia está en
  `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.
- Las páginas fuente respondieron públicamente; no hay bloqueo de acceso ni
  fallos de páginas reportados. No se encontró un archivo histórico del tablón
  Gestiona. Se incorporan los dos archivos municipales expuestos (bandos y
  empleo) para cubrir publicaciones oficiales que permanecen accesibles fuera
  de la vista vigente del tablón.
