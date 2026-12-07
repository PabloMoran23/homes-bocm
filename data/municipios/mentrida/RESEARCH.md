# Méntrida — INE 45099

## Fuentes oficiales de anuncios

- [Tablón de anuncios y Bandos municipal](https://www.mentrida.es/ayuntamiento/tabl%C3%B3n-de-anuncios-y-bandos) es el sitio oficial municipal. Sus páginas de detalle identifican publicaciones con títulos, fecha de publicación y texto; algunas incluyen documentos adjuntos. El listado tiene paginación Joomla mediante `?start=N` y conserva el archivo público.
- [Tablón de la Sede Electrónica de Méntrida](https://mentrida.sedelectronica.es/board/) es un segundo tablón oficial, servido por Gestiona. Se integra con el lector común, que recorre «Mostrar más» cuando está disponible.
- [Perfil del contratante](https://mentrida.sedelectronica.es/) se ofrece como servicio separado. No se agregó como feed independiente de contratación. Tampoco se incorporó el BOP general de Toledo; los edictos municipales que el Ayuntamiento publica en su tablón sí quedan dentro de la captura.

La captura de ambas fuentes es la unión deduplicada por identificador estable. No se filtra por tema, palabra, categoría o antigüedad. La web municipal publica una categoría común («Tablón de anuncios y Bandos»); se conservan las categorías y procedimientos que sí entrega Gestiona. No se encontró un espejo adicional dedicado a Méntrida alojado por la Diputación.

## Captura real y cobertura

Ejecución el 2026-12-07 mediante `municipio.anuncios_runner.update`, con `manifest._output_dir` apuntando a `evidence/`.

- **143 anuncios**: 141 del tablón municipal y 2 de Gestiona; 143 identificadores únicos.
- El listado municipal visitó **16 páginas**: 15 con publicaciones y la página terminal vacía. Se siguieron los enlaces de detalle de las 141 publicaciones. La sede Gestiona respondió con sus 2 filas, sin clicks adicionales de paginación.
- Fechas de publicación expresas presentes en los 143 registros: **2010-11-25 a 2026-11-24**. No se asignaron fechas a partir del momento de captura.
- Categoría original disponible: «Tablón de anuncios y Bandos» en las 141 publicaciones municipales; «Ordenanzas y reglamentos» en las 2 filas de Gestiona. En Gestiona el procedimiento expuesto es «Otros».
- Se conservaron 74 enlaces a adjuntos en 51 anuncios municipales. Los otros anuncios no exponen adjuntos enlazados en su página.
- Estado de captura: `complete: true`, `truncated: false`. El lector llegó a una página vacía al final del archivo y las dos fuentes respondieron. No se identificaron fallos, límites ni ciclos.

Los datos capturados quedan en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`. El ID municipal deriva de la URL estable del artículo; los IDs de Gestiona los genera el lector común a partir de la sede y el documento. El pipeline marca todos los registros nuevos como `pendiente`.

## Planeamiento, licencias y calendario

Se revisaron la navegación municipal de Urbanismo y el portal de transparencia. No se verificó un inventario municipal fiable de instrumentos o expedientes urbanísticos que funcione como feed. Por ello `proyectos.enabled: false`; no se generan proyectos desde avisos que ya están cubiertos por el tablón. No se verificó un registro público de licencias concedidas (`licencias.enabled: false`). El calendario de publicaciones está desactivado y `geocode.jitter_missing: false`; no se inventan coordenadas.

## Pruebas

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_mentrida` — 2 pruebas correctas. Cubren un aviso de empleo no urbanístico, el recorrido de varias páginas y la terminación de archivo.
