# Mazarambroz — INE 45096

## Fuentes de anuncios y captura

Fuente municipal primaria: [Tablón de anuncios y bandos](https://mazarambroz.net/ayuntamiento/administracion-y-gestion/tablon-de-anuncios).
Es un archivo Joomla paginado; se recorrieron las **16 páginas** con sus enlaces
«Siguiente» (15 avances, 5 artículos por página salvo la última) y las **79 páginas
de detalle** de los avisos listados. El archivo anuncia un total de 16 páginas. No se
filtra por tema, categoría ni antigüedad. La web y sus entradas identifican la
categoría original como «Tablón de anuncios y bandos» y publican la fecha de cada
entrada.

La captura local de `municipio.anuncios_runner.update` produjo **79 avisos**;
`evidence/anuncios.jsonl` conserva el título, URL oficial de detalle, URL del
archivo, categoría y fecha de publicación de los 79. Se encontraron fechas entre
2022-01-18 y 2026-07-31; 74 avisos tienen texto descriptivo disponible y 17 enlaces
a adjuntos en 13 avisos. Se conservaron los títulos y categorías originales; la
clasificación quedó `pendiente` para el pipeline compartido. El estado local quedó
completo (`truncated: false`). No se encontraron campos de procedimiento o número
de expediente en estas fichas; no se infieren.

Fuente municipal complementaria: [tablón electrónico Gestiona](https://mazarambroz.sedelectronica.es/board/).
Se leyó con `municipio.gestiona_board.read_board`; la respuesta mostró el estado
explícito de tabla vacía (`emptyTable` y «No se han encontrado elementos»), por lo
que el lector la consideró vacía y completa. El tablón electrónico no aportó filas
en esta lectura. Su enlace de inicio [Sede Electrónica](https://mazarambroz.sedelectronica.es/info.0)
también apunta a esta sede. El archivo web municipal fue capturado como feed
separado y no se descartó por el resultado vacío de Gestiona.

El [Boletín Oficial de la Provincia de Toledo](https://bop.diputoledo.es/) contiene
publicaciones municipales dentro de su boletín general, pero no se halló un tablón
ni archivo de ediciones dedicado exclusivamente a Mazarambroz; el BOP provincial
general queda fuera de esta captura. El perfil de contratante también es un servicio
separado y no se incorporó.

## Planeamiento y otros feeds

Revisadas las secciones municipales [Urbanismo](https://mazarambroz.net/areas-y-servicios/urbanismo)
y [Tablón de anuncios y bandos](https://mazarambroz.net/ayuntamiento/administracion-y-gestion/tablon-de-anuncios),
no se verificó un inventario estructurado, actual y fiable de expedientes de
planeamiento. El tablón sí contiene publicaciones puntuales (incluido «Plan
integral»); esas publicaciones están en la captura general de anuncios. Por ello
`proyectos.enabled: false`. No se verificó un registro público de licencias
concedidas, así que `licencias.enabled: false`; tampoco una fuente para calendario
municipal, así que `schedule.enabled: false`. No se registran coordenadas.

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_mazarambroz`
ejecutó correctamente **2 pruebas**: una conserva un bando no urbanístico con fecha
y adjunto; la otra verifica la paginación entre dos páginas, la unión con Gestiona y
el indicador de captura completa.

La lectura en vivo se ejecutó mediante `municipio.anuncios_runner.update` con
`manifest._output_dir` apuntando a `evidence/`. Resultado: 79 filas, 15 avances de
página del archivo y `truncated: false`. La sede Gestiona no tenía avisos en la
lectura. La captura refleja el contenido público accesible el 2026-12-06.
