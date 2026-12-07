# Ramales de la Victoria — INE 39057

## Fuentes oficiales y alcance

- Tablón municipal oficial, sede electrónica Gestiona: https://ramalesdelavictoria.sedelectronica.es/board/
- Inicio de la sede, con acceso al tablón: https://ramalesdelavictoria.sedelectronica.es/info.0
- Web del Ayuntamiento: https://aytoramales.org/
- La página municipal «Normativa y anuncios» solo indica «Próximamente»: https://aytoramales.org/normativa-y-anuncios/
- Archivo municipal en la sede (catálogo de trámites, no tablón de publicaciones): https://ramalesdelavictoria.sedelectronica.es/.

La sede electrónica expone el tablón público Gestiona y es la fuente de captura para anuncios de todas las materias. Se configuró `anuncios.enabled: true` y la URL oficial en el manifest; el lector compartido Gestiona conserva sus páginas adicionales y deja la clasificación como `pendiente`. No se encontró una opción pública de archivo histórico del tablón en la sede revisada. Por tanto, esta captura representa los anuncios que el tablón expone actualmente y no acredita un histórico completo de publicaciones retiradas.

Se revisaron además los apartados de obras/urbanismo y noticias del Ayuntamiento. Son páginas de información municipal, no un registro normativo o inventario documental de planeamiento: https://aytoramales.org/category/obras-urbanismo/ y https://aytoramales.org/noticias/. La sección específica de normativa y anuncios está vacía (“Próximamente”). No se verificó un feed fiable de instrumentos o expedientes urbanísticos, por lo que `proyectos.enabled: false`. Licencias y calendario también quedan desactivados. La sede ofrece enlaces generales a contratación y transparencia, pero no se incorporaron feeds independientes de contratación o el BOC general; no son el tablón municipal solicitado. El BOC puede enlazar anuncios de Ramales, por ejemplo https://boc.cantabria.es/boces/verAnuncioAction.do?idAnuBlob=422660, como referencia útil y no como feed adicional.

## Captura real

Ejecución el 2026-12-05 mediante `municipio.anuncios_runner.update`, con `manifest._output_dir` apuntando a `evidence/`. Estado: `ok`, **21 anuncios**, una pulsación de «Mostrar más», `truncated: false`, `complete: true`. Se recorrieron la página inicial y la página adicional de Gestiona; no se aplicó ningún filtro por materia, categoría ni fecha. Evidencia conservada en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

Las categorías originales observadas incluyen `Anuncios`, `Ordenanzas y reglamentos`, `Urbanismo` y `Órganos de gobierno`. La fecha de publicación explícita está disponible en 10 de los 21 registros; las fechas ISO observadas son 2012-05-30, 2012-07-16, 2013-01-15, 2013-03-05, 2013-05-15, 2025-12-10, 2026-10-10, 2026-10-30, 2026-11-12 y 2026-12-03. Las fechas ausentes no se completan. Según el anuncio, los registros conservan título, URL de documento/vista previa, UUID, expediente, descripción, procedimiento y categoría cuando la sede los ofrece; no todos tienen todos esos campos.

La captura incluye documentos de materias diversas: actas del pleno, calendario fiscal y anuncios sobre bienes patrimoniales, entre otros. Los 21 quedan marcados `clase: pendiente` para clasificación posterior. No se encontró un archivo público de anuncios retirados; esta limitación no afecta la lectura completa de las páginas que componen el tablón público vigente.

## Comprobación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_ramales_de_la_victoria`: correcto (1 test). La prueba usa páginas de Gestiona deterministas e incluye una convocatoria plenaria no urbanística y el recorrido de una página adicional.
