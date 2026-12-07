# Santisteban del Puerto: fuentes y captura

## Tablón municipal

- Portal municipal: <https://www.santistebandelpuerto.es/>. Su enlace «Tablón de Edictos» conduce al tablón de la sede electrónica.
- Fuente capturada: <https://santistebandelpuerto.sedelectronica.es/board/> (sede Gestiona oficial del Ayuntamiento).
- La sede también enlaza un <https://santistebandelpuerto.sedelectronica.es/transparency> Portal de transparencia con índices por materias. Es un catálogo de documentos de transparencia, no un tablón ni un archivo de edictos identificado como espejo del tablón; se deja como enlace útil y no se suma como fuente de anuncios.
- El tablón indica «Mostrando: Todos», ofrece búsqueda por documento, expediente, procedimiento, categoría, descripción y fecha de publicación, y pagina con «Más publicaciones». Se siguieron todas las páginas accesibles mediante el lector Gestiona compartido. No se encontró opción de archivo histórico separada: la captura corresponde a los anuncios mostrados como vigentes en la consulta.
- El BOP de Jaén (<https://bop.dipujaen.es/>) es un boletín provincial general, no un espejo municipal dedicado. No se incorpora. Tampoco se incorporan feeds independientes de contratación.
- También se comprobó el <https://sede.dipujaen.es/tablon> de la Diputación: sus publicaciones se identifican como propias de la Diputación y sus organismos; no se encontró allí un tablón municipal dedicado a Santisteban del Puerto. No se incorpora como fuente municipal.

## Captura de anuncios

Lectura local en `evidence/` el 2026-12-07 mediante `municipio.anuncios_runner.update` y `municipio.gestiona_board.read_board`:

- Resultado: 50 anuncios; 5 peticiones «Más publicaciones» después de la página inicial (6 páginas en total); `truncated: false`, `complete: true`.
- Categorías originales: «Anuncios» (37) y «Ayudas y Subvenciones» (13). Se mantuvieron todas las categorías, sin filtrar por materia o fecha, y los 50 registros quedaron `clase: pendiente`.
- Fechas de publicación expresas presentes: 2025-01-08 a 2026-11-25. Se normalizaron a ISO 8601. Los registros también incluyen título, URL oficial del documento, expediente, procedimiento, descripción e ID Gestiona basado en host e identificador estable del documento cuando esos datos aparecen.
- Evidencia conservada: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.
- El contenido alcanzable desde la lista es la página oficial `preview-document` de cada documento, donde la sede presenta el PDF. La captura conserva ese enlace de documento.

## Planeamiento y licencias

- Página municipal de Urbanismo: <https://www.santistebandelpuerto.es/ayuntamiento/urbanismo/>. En la consulta indica «No hay publicaciones de Urbanismo»; no ofrece un feed ni un inventario de planeamiento verificable. Por ello `proyectos.enabled: false`.
- No se verificó un registro público municipal de licencias; `licencias.enabled: false`.
- No se inventaron fechas ni geometrías. `schedule.enabled` y `geocode.jitter_missing` permanecen desactivados.

## Pruebas

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_santisteban_del_puerto` ejecutó dos pruebas: metadatos de un aviso de empleo (no urbanismo) y paginación con unión de registros.
