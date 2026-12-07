# Rosselló: fuentes y captura

## Tablón oficial

- La web municipal identifica el enlace **Tauler d'Edictes** como tablón electrónico oficial y remite a `https://rossello.eadministracio.cat/board/`: [Seu Electrònica municipal](https://www.rossello.cat/seu-electronica).
- La página de transparencia de [Seu-e.cat, Tauler d'edictes i anuncis](https://seu-e.cat/ca/web/rossello/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis) también enlaza al mismo tablón. Es una página intermediaria, no otra fuente con un listado independiente.
- El tablón responde de forma pública y contiene marcado eSPublico Gestiona (`<meta name="author" content="espublico gestiona">`), sus filas documentales y enlaces `preview-document`. Se configura el lector compartido Gestiona en el adaptador para recorrer «Mostrar más» cuando aparezca. El adaptador consulta las fichas públicas de cada anuncio y recoge URL PDF y descarga cuando están expuestas.
- La comprobación del 2026-12-05 mostró 4 anuncios y no mostró control «Mostrar más», selector o enlace de archivo histórico. No se encontró un archivo histórico del tablón en los enlaces oficiales consultados; por tanto, captura el listado vigente accesible, sin afirmar que el tablón ofrezca anuncios retirados.
- El BOP de Lleida y el Perfil del Contractant de la Generalitat son fuentes oficiales útiles para buscar publicaciones municipales en sus respectivos ámbitos, pero son un boletín provincial general y una plataforma de contratación separada. No se incorporan a esta captura municipal.

## Captura de evidencia (2026-12-05)

Ejecución de `municipio.anuncios_runner.update` con `manifest._output_dir` establecido en `evidence/`:

- Estado: `ok`; 4 filas; 0 clics de paginación; `truncated=false`, `complete=true`.
- Páginas consultadas: listado `/board/` y las 4 páginas `/preview-document/<uuid>` para obtener metadatos/adjuntos. El listado observado no tenía más páginas. La regresión automatizada simula la respuesta Wicket de una segunda página.
- Fechas de publicación expresas: tres anuncios con `2026-12-01` y uno con `2025-01-23`. Ninguna fila expuso fecha de fin.
- Metadatos de fila presentes: título, expediente, procedimiento, categoría, descripción, UUID de documento y URL oficial; las fichas expusieron vista PDF y enlace de descarga. IDs estables basados en host Gestiona y UUID.
- Conteo de categorías originales: 2 «Anuncis» y 2 «Ocupació pública». La clasificación Radar resultó `otros` para las cuatro filas; no se usa como filtro.
- Los JSONL y el estado reproducibles de esta lectura están en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

## Planeamiento y cobertura

La sede enlaza «Gestió Urbanística», pero la consulta pública verificada no expuso una relación fiable de expedientes de planeamiento; la página de transparencia señala que las páginas relacionadas cargan datos dinámicamente y no aporta un feed municipal aparte. Se deja `proyectos.enabled: false` y no se inventan registros a partir de anuncios. Licencias y calendario también quedan desactivados. No se han consultado áreas autenticadas ni se han realizado escrituras remotas.

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_rossello -v` pasó. La prueba incluye un anuncio de empleo no urbanístico y confirma que se leen dos páginas con la paginación Wicket. El entorno no tiene instalado `pytest`; se ejecutó la prueba con `unittest` usando el intérprete solicitado.
