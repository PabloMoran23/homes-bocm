# Gójar — INE 18084

Verificación en vivo: 7 de diciembre de 2026.

## Tablón y alcance

Fuente oficial principal: https://gojar.sedelectronica.es/board/ — HTTP 200.
Es el tablón de la Sede Electrónica municipal de Gójar y sirve filas con título,
expediente, procedimiento, categoría, descripción, fecha de publicación y enlace
de vista previa del documento. Se configura el lector compartido Gestiona para
capturar todos los registros del tablón, sin filtrar por materia, categoría ni
fecha. Los IDs conservan la identidad de sede y UUID documental.

La captura real mediante `municipio.anuncios_runner.update` devolvió **11 avisos**,
11 IDs únicos, cero clics AJAX y `truncated: false` (`complete: true`). El tablón
no expuso enlace de archivo histórico ni un botón de paginación en esta lectura.
Su página actual fue la única página visitada. La prueba determinista recorre dos
páginas AJAX y confirma que se preservan registros de categorías distintas.

Categorías originales observadas: Anuncios, Bandos, Empleo Público y Ordenanzas y
reglamentos. Procedimientos: Nombramientos, Procedimiento Genérico y Selecciones
de Personal y Provisiones de Puestos. Los 11 registros llevan expediente y fecha
explícita de publicación; hubo 9 fechas distintas entre **2026-10-07 y
2026-12-03**. Se conservaron descripciones y enlaces absolutos de vista previa
`https://gojar.sedelectronica.es/preview-document/{UUID}`. El lector devuelve
metadatos como `categoria`, `procedimiento`, `expediente`, `descripcion` y
`fecha_publicacion`; no devuelve una relación de adjuntos separada. No se
dedujeron fechas ni se descargaron documentos en masa.

El portal de transparencia está publicado en
https://gojar.sedelectronica.es/transparency/ (HTTP 200); presenta repositorios
por materia —institucional, normativa, económica, ayudas, patrimonio,
contratación, urbanismo, atención ciudadana y empleo—, no un archivo cronológico
ni otro listado integral de anuncios. El tablón aparece también en la
navegación de la sede. No se encontró un archivo de edictos adicional que sea
una fuente diferenciada del tablón. La web municipal
https://gojar.es/ contiene noticias y documentos publicados individualmente,
pero no se verificó un tablón municipal integral ni un archivo oficial
estructurado separado que permita incorporarlo como feed sin duplicar o filtrar
selectivamente. No se incorpora el BOP general de Granada ni una plataforma
independiente de contratación: no son espejos municipales dedicados.

## Planeamiento y otros feeds

El PGOU y sus publicaciones oficiales acreditan instrumentos de planeamiento,
pero no se encontró un inventario municipal vivo y fiable de actuaciones que
pueda mantenerse como feed de proyectos. Por ello `proyectos.enabled: false`;
esto no afecta a la captura completa del tablón. Licencias y calendario quedan
desactivados; `geocode.jitter_missing: false`.

## Ejecución y evidencia local

- `python -m unittest municipio.test_gojar`: 2 pruebas correctas. Una cubre un
  bando no urbanístico; la otra simula dos páginas AJAX e inspecciona la categoría,
  fecha, URL e identidad estables de ambas.
- Captura ejecutada con el intérprete del lote y `manifest._output_dir` apuntando
  a `evidence/`: `status=ok`, 11 filas, 0 clics, `truncated=false`.
- Evidencia: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.
  El estado confirma 11 filas y lectura completa. Las 11 filas quedan con
  `clase: pendiente` para clasificación posterior.

La sede también presenta una redirección circular al abrir directamente algunas
rutas de navegación (`/info.0` y `/sitemap`); no impide leer el tablón canónico
`/board/`, que respondió correctamente. No se intentó eludir restricciones ni se
realizaron escrituras remotas.
