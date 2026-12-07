# Soraluze-Placencia de las Armas — INE 20065

Verificación y captura en vivo: 2026-12-07.

## Anuncios oficiales

El sitio municipal oficial ([Ayuntamiento](https://www.soraluze.eus/es/ayuntamiento)) no
expone en su navegación pública un tablón unificado de anuncios ni un archivo dedicado
de anuncios. Se revisó también su página de inicio, las secciones de Noticias,
Trámites, Normativa municipal y Organización del territorio. Las noticias generales,
los formularios y documentos sueltos no se consideran un tablón legal completo.

Fuente de captura: [archivo oficial del Boletín Oficial de Gipuzkoa (BOG)](https://egoitza.gipuzkoa.eus/es/bog)
con búsqueda avanzada por emisor `AYUNTAMIENTO DE SORALUZE-PLACENCIA DE LAS ARMAS`
(identificador del catálogo BOG `106`). El BOG declara que también publica actos y
disposiciones de entidades locales; su ayuda oficial describe el filtro por órgano
emisor ([búsqueda de textos](https://egoitza.gipuzkoa.eus/es/bog/informacion-normativa/buscar-textos)).
La consulta captura solo publicaciones del ayuntamiento en este archivo municipal
dedicado. No captura el tablón general de la Diputación, el BOG de otros emisores ni
la plataforma independiente de contratación.

La búsqueda oficial se recorrió sin filtro de fechas, contenido o categoría. El
archivo presentó 107 páginas; se visitaron las 107 (106 clics de paginación) y se
capturaron **1.067 avisos únicos**, con fecha de publicación documentada entre
2014-07-18 y 2026-11-26. La captura local quedó en
`evidence/anuncios.jsonl` y `evidence/anuncios_state.json`; estado `complete: true`,
`rows: 1067`, `clicks: 106`. Todos los resultados incluyen título, enlace canónico
al texto oficial, enlace al PDF oficial, fecha BOG, número de boletín y página.
El listado no entrega en cada fila una categoría, expediente o procedimiento
normalizados ni descripción aparte; esos campos se dejan vacíos. Los textos y PDF
oficiales se enlazan para conservar acceso a la fuente completa. No se filtraron
anuncios de empleo, tributos, notificaciones, urbanismo ni ninguna otra materia.

La sede electrónica compartida en `udal.egoitza.gipuzkoa.eus` es un catálogo de
trámites y notificaciones autenticadas, no un tablón de anuncios público observado.
El tablón general de la Diputación Foral de Gipuzkoa se refiere a anuncios de esa
administración y queda fuera de esta captura municipal. Gipuzkoairekia aporta
transparencia y conjuntos de datos, no un tablero municipal de publicaciones.

## Planeamiento, licencias y alcance

La página municipal de [Organización del territorio](https://www.soraluze.eus/es/servicios/organizacion-del-territorio)
y la [Normativa Municipal](https://www.soraluze.eus/es/ayuntamiento/normativa-municipal)
enlazan documentos del PGOU y del Plan Especial Olaldea. Son documentos normativos
de referencia, no un registro o feed fiable de expedientes/proyectos urbanísticos
publicados que pueda mantenerse como salida normal de proyectos. Por ello
`proyectos.enabled: false`; no se generan proyectos sintéticos a partir de PDFs.
No se verificó un registro público de licencias concedidas (`licencias.enabled:
false`). `schedule.enabled: false` y `geocode.jitter_missing: false`.

La fuente actual no acreditó publicaciones posteriores al 2026-11-26 en la captura
del 2026-12-07; el BOG puede tener días sin anuncios municipales. Las páginas
publicadas en el sitio municipal fuera del archivo BOG no se consideran cubiertas
por la ausencia de un tablón municipal visible y deberían revisarse si el
Ayuntamiento habilita un índice/archivo oficial nuevo.

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m
unittest municipio.test_soraluze_placencia_de_las_armas`: 3 pruebas correctas,
incluyendo una convocatoria de empleo ajena a urbanismo, seguimiento de una
segunda página y el control del marcador JavaScript de fin de paginación.

Captura real ejecutada con `municipio.anuncios_runner.update` y
`manifest._output_dir = evidence/`: 1.067 filas, 106 páginas adicionales, sin
truncamiento. Todas las fechas y URL del BOG/PDF se extrajeron de las filas
oficiales; no se usó la fecha de captura como fecha de publicación.
