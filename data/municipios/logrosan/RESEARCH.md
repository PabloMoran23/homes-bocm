# Logrosán: fuentes y cobertura

## Anuncios municipales

Se configuró el lector adaptador porque el municipio publica en dos fuentes
oficiales que deben unirse:

- Tablón vigente de la Sede Electrónica Gestiona:
  <https://logrosan.sedelectronica.es/board/>
- Archivo histórico dedicado del Ayuntamiento:
  <https://www.logrosan.es/tablon-de-anuncios>

El adaptador usa `municipio.gestiona_board.read_board` para el tablón Gestiona,
incluido su botón AJAX «Mostrar más», y recorre la paginación Liferay del archivo
municipal. Lee la ficha de cada entrada del archivo para conservar la fecha de
publicación y los enlaces a documentos adjuntos. Deduplica las dos fuentes por
referencia BOP cuando ambas la publican; los demás registros mantienen IDs
estables con espacio de nombres propio de la sede o del archivo municipal.
No aplica filtros por fecha, tema ni categoría.

El BOP general y las plataformas de contratación independientes no se consultan
como feeds adicionales. Los documentos BOP enlazados desde el archivo municipal
se conservan como adjuntos de las entradas de ese archivo.

## Captura en vivo

El 2026-12-06 se ejecutó `municipio.anuncios_runner.update` con
`manifest._output_dir` en `evidence/`. La captura produjo 859 registros y el
estado `complete: true` (`truncated: false`):

- Gestiona: 13 anuncios en 2 solicitudes de listado (página inicial y una
  solicitud AJAX de continuación).
- Archivo municipal: 86 páginas de listado y 846 fichas individuales; se
  pudieron leer las 846 fichas.
- Resultado deduplicado: 859 avisos. Todos tienen título, URL pública e ID; los
  13 registros Gestiona conservan categoría, procedimiento, descripción y
  expediente cuando figuraban en la tabla. El archivo municipal aporta fecha
  explícita en sus 846 fichas y 695 registros tienen al menos un enlace adjunto.
- Fechas de publicación presentes en los 859 registros, desde `2008-09-10` hasta
  `2026-12-04`. Ninguna fuente mostró fecha de fin.
- No se detectaron páginas repetidas, fallos de lectura ni límites alcanzados.

La tabla Gestiona publica las categorías `Anuncios` (12 registros) y `Bandos`
(1 registro), además de los procedimientos que expone en cada fila. Las fichas
del archivo no exponen categoría o procedimiento en una estructura equivalente;
esos campos se dejan ausentes en esos registros. Todas las capturas quedan con
`clase: pendiente` para clasificación posterior.

Evidencia conservada en `evidence/anuncios.jsonl` y
`evidence/anuncios_state.json`, con las URLs de las listas y de los documentos
capturados.

## Planeamiento

La Junta de Extremadura mantiene fichas oficiales SITEX para Logrosán:

- Plan General Municipal, en trámite:
  <https://sitex.juntaex.es/SITEX/ptofiguras/viewsigcat/37076>
- Modificación puntual de las NN.SS. que afecta al suelo no urbanizable de
  especial protección, vigente:
  <https://sitex.juntaex.es/SITEX/ptofiguras/viewsigcat/35410>

Se conserva el flujo normal `proyectos` habilitado con esas fichas como fuente
de planeamiento, y se marca `publication_ready: false` porque no se verificó
geometría. Las fechas solo se conservan en los procedimientos SITEX cuando la
ficha las muestra expresamente. No se verificó un registro público y exhaustivo
de licencias, así que `licencias.enabled` permanece en `false`.

## Verificación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python
-m unittest municipio.test_logrosan` ejecutó 4 pruebas correctamente. Incluyen
un aviso no urbanístico y la lectura de más de una página, además de los
parsers del archivo municipal y de SITEX.
