# Villatorres: fuentes y captura

## Tablón municipal

- Tablón vigente de la Sede Electrónica Gestiona: <https://villatorres.sedelectronica.es/board/>.
- La web oficial del Ayuntamiento enlaza este tablón en «Documentos en Exposición Pública»: <https://villatorres.es/transparencia/info-juridica/documentos-en-exposicion-publica/>.
- La página inicial de la sede también identifica la sección como «Tablón de anuncios»: <https://villatorres.sedelectronica.es/info.0>.
- La página municipal mantiene un enlace «Antiguo Tablón de Anuncios» a MOAD: <https://pst.villatorres.es/moad/Gtablon_web-moad/bandejaAnuncios.htm?cid=15897>. En la consulta pública, esa URL redirigió a <https://villatorres.sedelectronica.es/info.0>; no ofreció una lista ni un archivo independiente. Por tanto no se añadió como segundo feed.

## Captura de anuncios

Lectura de fecha 2026-12-07 mediante `municipio.anuncios_runner.update`, con `_output_dir` dirigido a `evidence/`. Se visitó `https://villatorres.sedelectronica.es/board/` y se hicieron dos peticiones Wicket «Mostrar más» al endpoint AJAX con token de sesión (3 páginas lógicas en total). El resultado fue 20 anuncios y `truncated: false`; no se aplicaron filtros de fecha, materia o categoría. El estado local se conserva en `evidence/anuncios_state.json` y las filas en `evidence/anuncios.jsonl`.

Los 20 registros tienen URL de vista previa del documento, título, expediente, procedimiento, categoría, descripción y fecha de publicación; los IDs son únicos. La fecha de fin no figuraba en ninguno. Rango de fechas de publicación observado: 2024-12-23 a 2026-12-03. Las categorías presentes en esta lectura fueron «Anuncios», «Ayudas y Subvenciones» y «Empleo Público». Los campos originales se conservan; el pipeline deja `clase: pendiente`.

## Cobertura y fuentes relacionadas

El tablón vigente es el feed municipal de avisos y contiene anuncios de todos los asuntos, incluidos empleo, subvenciones, normas y exposiciones urbanísticas cuando se publican allí. No se encontró un inventario municipal independiente y mantenido de proyectos urbanísticos, por lo que `proyectos.enabled` queda desactivado; la información urbanística publicada como aviso permanece dentro de esta captura general. También quedan desactivadas licencias y calendario, y no se aplica jitter a coordenadas ausentes.

La web municipal presenta como herramienta separada su perfil de contratante (<https://pst.villatorres.es/perfil/index.php/villatorres>). Se mantiene como enlace útil, pero no se agrega: es el servicio independiente de contratación, no un tablón municipal ni un archivo dedicado de avisos. El Boletín Oficial de la Provincia de Jaén (<https://bop.dipujaen.es/>) es un boletín provincial general y tampoco forma parte de este feed. La sede ofrece además acceso al tablón general de la Diputación (<https://sede.dipujaen.es/>), que no es un espejo dedicado de Villatorres.

## Verificación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_villatorres` ejecutó 2 pruebas correctamente. Las pruebas verifican la conservación de un aviso de empleo (no urbanístico) y la lectura de más de una página, además de la delegación al lector Gestiona compartido.
