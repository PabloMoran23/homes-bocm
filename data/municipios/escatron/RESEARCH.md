# Escatrón — INE 50101

## Fuentes y alcance

- Tablón municipal oficial: https://escatron.sedelectronica.es/board/ — HTTP 200.
  Es la lista pública de anuncios de la sede electrónica Gestiona. Se configura
  el lector compartido, sin filtro de materias, categorías ni fechas.
- Sede electrónica: https://escatron.sedelectronica.es/ — el enlace visible
  «Tablón de anuncios» conduce a la lista anterior. La portada redirigió en
  bucle en la comprobación directa, pero el tablón público respondió normalmente.
- Web municipal: https://escatron.es/ — incluye un enlace al Portal de
  Transparencia, no otro listado municipal de anuncios.
- Portal de Transparencia municipal: https://escatron.cumpletransparencia.es/
  — su portada enlaza apartados de transparencia institucional, jurídica,
  económica, política y territorial. No presenta una segunda lista de anuncios
  ni un archivo del tablón.

El tablón no mostró enlace de archivo, paginador ni control «Mostrar más» en la
captura. No se encontró un archivo histórico público dedicado al tablón. Por
tanto, la lectura cubre la lista pública actual que la sede expone; no afirma
recuperar anuncios retirados que no aparezcan en un archivo. El Boletín Oficial
de la Provincia de Zaragoza (https://bop.dpz.es/) es un boletín provincial
general, no un espejo o archivo dedicado de Escatrón, y queda fuera de esta
captura. Puede servir para consultar publicaciones provinciales relacionadas.
La plataforma estatal de contratación es igualmente un servicio separado.

## Captura y campos

Lectura real del 2026-12-06 mediante `municipio.anuncios_runner.update`, con
`manifest._output_dir` apuntando a `evidence/`. La página visitada fue
https://escatron.sedelectronica.es/board/ (una página HTML, HTTP 200, 39,904
bytes); al presentar todos los resultados en esa respuesta, se hicieron cero
llamadas de paginación. El estado de captura informa `complete: true`,
`truncated: false`, 9 filas y 0 clics. La respuesta fuente se conserva en
`evidence/escatron-board-page-1.html`; los resultados y el estado están en
`evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

Se capturaron 9 anuncios, con fecha de publicación indicada entre 2025-11-26 y
2026-12-02. El tablón proporciona título, expediente, procedimiento, categoría,
descripción, fecha y URL oficial `preview-document` en cada fila. Categorías
originales observadas: «Anuncios» y «Urbanismo». Procedimientos originales
observados: «Autorizaciones», «Disposiciones Normativas», «Modificaciones
Presupuestarias», «Procedimiento Genérico» y «Planeamiento de Desarrollo».
La fila de Urbanismo corresponde al estudio de detalle del Sector SUD Industrial
5.2; el resto incluye autorizaciones públicas, modificación normativa,
modificación presupuestaria, establecimiento de un precio público y festivos
laborales. Esto confirma captura transversal a materias. La fuente no mostró
fecha de fin para estas filas. Se conservan por separado las filas y sus UUID
de documento; las URL del documento son públicas y estables en la sede.

No se eliminó por temática ninguno de los nueve registros. La clasificación de
captura queda pendiente para el pipeline común.

## Planeamiento, licencias y validación

El tablón contiene un anuncio de planeamiento, pero no se verificó un inventario
municipal estructurado y separado de proyectos o planeamiento. Por ello,
`proyectos.enabled: false`; la publicación urbanística capturada en el tablón
permanece incluida como anuncio. No se verificó un registro público fiable de
licencias concedidas, así que `licencias.enabled: false`. `schedule.enabled` y
`geocode.jitter_missing` quedan en `false`; no se inventan coordenadas.

Validación determinista con
`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python`:
`python -m unittest municipio.test_escatron -v` pasó 2 pruebas. Cubren metadatos
de un aviso de empleo (no urbanismo) y paginación con avisos de más de una página.
La captura de producción terminó con `status: ok`, 9 filas, completa y sin
truncamiento. El adapter de portal está configurado como
`municipio.adapters.escatron:EscatronAyuntamientoAdapter` y delega anuncios en
el lector compartido Gestiona.
