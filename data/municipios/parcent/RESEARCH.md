# Parcent — INE 03100

## Fuentes de anuncios y captura

- Archivo municipal de edictos: https://www.parcent.es/category/edicto/ . Es una
  sección oficial del Ayuntamiento y enlaza las fichas y documentos publicados
  en su web. Se recorrió la primera página, la segunda página y se intentó la
  siguiente página enlazada. Las dos primeras devolvieron 10 avisos cada una;
  `/category/edicto/page/3/` devolvió HTTP 404. El resultado conserva **20 avisos**
  y queda marcado `complete: false` / `truncated: true`; no se interpreta el 404
  como fin del archivo.
- Tablón anunciado en la sede electrónica: https://parcent.sedelectronica.es/board/ .
  La lectura pública respondió HTTP 200 con la página “Sede Electrónica
  Indeterminada” (413 bytes), no con un tablón. No se usaron credenciales ni se
  intentó eludir el fallo. El archivo municipal de edictos es la alternativa
  oficial pública comprobada, aunque no cubre el tramo archivístico que devuelve
  404.
- No se añadió el BOP de Alicante general ni la Plataforma de Contratación como
  fuentes del tablón municipal. Los documentos BOP enlazados desde fichas
  municipales se conservan como adjuntos cuando aparecen en ellas.

La captura ejecutada con `municipio.anuncios_runner.update` escribió evidencia
local en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`: 20 filas,
20 con fecha publicada explícita, y 43 enlaces de adjuntos. Las fechas
publicadas cubren 2024-03-15 a 2026-11-23. Las fichas y páginas de archivo
exponen título, enlace, fecha del CMS, extracto cuando está presente, categorías
de WordPress y enlaces documentales. No exponen de forma uniforme expediente,
procedimiento ni una fecha formal distinta de publicación; esos campos no se
inventan. Los títulos incluyen avisos de distintas materias, por ejemplo una
convocatoria de empleo público y subvenciones, sin filtro temático. Los IDs se
derivan del ID estable de entrada WordPress, con URL como respaldo.

Categorías almacenadas son las categorías originales visibles en las clases de
la ficha (por ejemplo `elayuntamiento`, `elmunicipio`, `noticias`, `parcent`,
`pgou` y `uncategorized`); la ruta de captura es el archivo “Edicto”. Los
registros quedan `clase: pendiente` para clasificación posterior.

## Planeamiento, proyectos y licencias

- Planeamiento vigente: https://www.parcent.es/transparencia/planejament/ . El
  portal de transparencia expone cuatro grupos/tablas y 40 documentos del Plan
  General estructural y materiales asociados. Es un archivo documental de
  instrumentos aprobados, no un registro de actuaciones o expedientes de obra
  con feed estructurado y geometría verificable.
- Planeamiento en tramitación:
  https://www.parcent.es/transparencia/planejament-tramitacio/ . La página
  consultada no expuso tablas ni registros de instrumentos en tramitación.
- Urbanismo: https://www.parcent.es/urbanismo/ . Ofrece información y enlaces
  documentales, sin un feed verificable de proyectos con delimitación espacial.

Por ello `proyectos.enabled: false`: no se convierte un listado de documentos
del plan vigente en proyectos de obra, y no se encontró un feed municipal fiable
de proyectos urbanísticos con registros delimitados. Hay anuncios urbanísticos
publicados en el archivo de edictos y se capturan allí como anuncios. Licencias y
agenda también quedan desactivadas; no se verificó un registro público de
licencias concedidas ni agenda de ejecución. `geocode.jitter_missing: false`.

## Validación

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_parcent`: 2 pruebas correctas. Cubren un aviso de empleo no urbanístico, fechas/categoría original y recorrido/deduplicación de páginas.
- Captura real con `municipio.anuncios_runner.update` y `manifest._output_dir` dirigido a `evidence/`: `status: ok`, 20 filas, 2 transiciones de paginación y `truncated: true` por el fallo de la página 3.
- La captura parcial no se marca como completa. La evidencia está en el directorio indicado en el contexto de ejecución local y no se sincronizó con servicios externos.
