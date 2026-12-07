# Investigación municipal: Laza

## Fuentes de anuncios

- [Taboleiro de anuncios de la sede electrónica](https://laza.sedelectronica.gal/board/): tablón oficial Gestiona. Se utiliza `municipio.gestiona_board.read_board` desde el adaptador para conservar la paginación Wicket y sus metadatos de expediente.
- [Archivo municipal «Anuncios»](http://www.laza.es/index.php/concello-principal/anuncios): sección propia de la web oficial del Concello. Es una lista histórica paginada y complementa el tablón de la sede; se recorren sus enlaces de paginación y las fichas individuales. La web municipal respondió en HTTP; no se usó acceso autenticado ni escritura.
- [Inicio de la sede](https://laza.sedelectronica.gal/info.0) enlaza al tablón. No expone un enlace separado a un archivo histórico del propio tablón; el archivo histórico municipal accesible es la sección «Anuncios» de la web.

La captura une ambas fuentes y elimina coincidencias por título normalizado. Se conserva el identificador de Gestiona o el identificador numérico estable del artículo Joomla. Los documentos del tablón enlazan a su ficha oficial `preview-document`; las fichas del archivo municipal incluyen las URLs públicas de los adjuntos PDF y de oficina detectados. No se asignan fechas de fin cuando no aparecen en la fuente.

## Captura verificada

Captura local de 2026-12-06, escrita en `evidence/` mediante `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a esa carpeta:

- Resultado: 117 anuncios, todos `clase: pendiente`; `anuncios_state.json` informa `complete: true`, sin páginas fallidas, bucles ni topes alcanzados.
- Tablón de sede: 23 avisos en tres estados de listado (la página inicial y dos respuestas de «Máis»). En los 23 constan título/etiqueta documental, descripción, expediente, procedimiento, categoría original, URL de documento y fecha de publicación. Categorías originales: Emprego Público (20), Anuncios (2) y Orzamento (1).
- Archivo municipal: 94 fichas en siete páginas de índice (`start=0, 15, 30, 45, 60, 75, 90`) y 94 fichas de detalle. Se conserva la categoría original de la sección, «Anuncios»; el listado proporciona fecha de publicación y las fichas proporcionan descripción y adjuntos cuando existen. Hay 339 enlaces de adjuntos en 85 fichas; una ficha no expone texto descriptivo aparte del título.
- Unión: 117 registros (23 de sede y 94 del archivo), con fechas explícitas entre `2014-04-24` y `2026-12-03`. No hay fechas de fin documentadas. La sede aporta expediente y procedimiento; la web no los expone en su índice.
- `evidence/anuncios.jsonl` y `evidence/anuncios_state.json` preservan la captura. El estado registra 102 solicitudes adicionales a la inicial: dos páginas Wicket siguientes, seis índices siguientes y 94 fichas de detalle del archivo.

## Planeamiento y proyectos

La web municipal publica dos inventarios verificables:

- [P.X.O.M. de Laza](http://www.laza.es/index.php/concello-principal/p-x-o-m): 17 PDFs únicos enlazados, con documentación gráfica rural y urbana.
- [Modificación puntual del P.X.O.M.](http://www.laza.es/index.php/concello-principal/modificacion-puntual-do-p-x-o-m): 37 PDFs únicos de documentación administrativa y técnica de la modificación puntual nº 1.

`proyectos.enabled` permanece activado. El adaptador publica un registro por cada inventario con los documentos oficiales como adjuntos. Los sellos de fecha mostrados por el gestor de archivos no se interpretan como fechas de publicación del instrumento. No se atribuyen geometrías ni coordenadas; los registros llevan `publication_ready: false` y `geometry_status: unavailable`. La salida local verificada está en `evidence/proyectos.jsonl`.

No se verificó un registro público fiable de licencias. Se mantienen `licencias.enabled: false`, `schedule.enabled: false` y `geocode.jitter_missing: false`.

## Fuentes relacionadas fuera de la captura

- El [Perfil de contratante](https://laza.sedelectronica.gal/contractor-profile-list) es un servicio separado de contratación, no un tablón municipal ni un archivo dedicado de este. No se incorpora a la captura de anuncios.
- El [BOP de Ourense](https://bop.depourense.es) es un boletín provincial general. Queda fuera del alcance municipal de esta captura; su exclusión no se considera una carencia del tablón de Laza.

## Validación

Ejecutado con `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_laza`: 4 pruebas, correctas. Cubren avisos no urbanísticos, campos y fecha ISO, paginación multi-página del lector compartido, el archivo municipal y URLs estables del inventario de planeamiento.
