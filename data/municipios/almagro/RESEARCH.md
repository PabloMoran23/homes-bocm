# Almagro: fuentes y captura

## Fuentes oficiales comprobadas

- La [sede electrónica municipal](https://www.almagro.es/sede-electronica/informacion/tablon-de-edictos-electronico) identifica el Tablón de Edictos Electrónico y enlaza a la plataforma de la Diputación Provincial de Ciudad Real. La lista dedicada de Almagro es el [eTablón, entidad 060](https://etablon.dipucr.es:4443/eTablon/tablon.jsf?entidad=060). Es un espejo oficial municipal alojado por la Diputación.
- El sitio municipal mantiene además el archivo público [Anuncio en Transparencia](https://www.almagro.es/transparencia/index.php/anuncio), separado del eTablón. Se recorrieron todas las páginas enlazadas (`start=0, 40, 80, 120, 160`), sin filtros por tema ni fecha.
- La sección municipal de [Urbanismo](https://www.almagro.es/urbanismo/index.html) publica un inventario de planeamiento: Normas Subsidiarias, modificación puntual 1/2016, documentación del avance del POM, planos de suelo rústico y catálogos de elementos protegidos. Se conserva como la fuente independiente de `proyectos`; los documentos no acreditan fechas de publicación ni geometrías para las entradas del inventario.

No se captura el BOP provincial general ni un servicio independiente de contratación. Son fuentes distintas del tablón y del archivo municipal.

## Implementación y captura local

- El adaptador consulta el listado eTablón de Almagro y recorre el archivo municipal paginado. Conserva todos los títulos, categorías originales presentes, fechas explícitas, descripciones, identificadores de archivo y enlaces públicos a documentos. En eTablón los documentos se descargan mediante el formulario oficial JSF; se conserva el nombre publicado y se señala el método POST en el enlace de origen.
- Captura ejecutada con `municipio.anuncios_runner.update`, con `manifest._output_dir = evidence/`.
- Resultado del 2026-12-07: **167 anuncios** escritos en `evidence/anuncios.jsonl`; estado en `evidence/anuncios_state.json`.
- Páginas visitadas: primera página del eTablón, un postback de «Ver Histórico» y cinco páginas del archivo municipal. El archivo municipal aportó 165 filas (40, 40, 40, 40 y 5); el eTablón mostró dos filas actuales distintas. Tras deduplicar, la unión contiene 167 filas.
- Fechas: las 167 filas tienen fecha de publicación documentada. El archivo municipal abarca del 2015-10-08 al 2026-12-03. Las dos publicaciones eTablón documentan además vigencia hasta 2026-12-19 y 2026-12-18.
- Metadatos: las dos filas del eTablón conservan descripción, categoría original (`Oposiciones y Concursos`, `Otros/Varios`), origen de publicación, vigencia e identificadores `38912.pdf` y `33502.pdf`. Las 165 entradas del archivo conservan categoría de sección `Anuncio` y sus enlaces de documentos disponibles. No se asignan fechas no publicadas.
- La captura está marcada `truncated: true` / `complete: false`: el eTablón ofrece «Ver Histórico», pero el postback público devolvió las mismas dos filas actuales y no permitió verificar ni recorrer el archivo histórico del eTablón. Las 165 entradas del archivo municipal se incorporan igualmente; no prueban que ese archivo replique todos los edictos históricos de la sede.

## Cobertura de planeamiento

La lectura del inventario de Urbanismo encontró seis enlaces de documentos municipales relacionados con planeamiento. `proyectos.enabled` permanece activo para entregar ese inventario. No se fabrican fechas, expedientes, estado de tramitación ni coordenadas a partir de los documentos. Licencias y calendario quedan desactivados; `geocode.jitter_missing` es `false`.

## Validación

- `python -m unittest municipio.test_almagro`: cinco pruebas correctas con el intérprete solicitado.
- Las pruebas cubren una publicación de empleo (no urbanismo), paginación RichFaces del eTablón, paginación/deduplicación, el límite de páginas y la paginación del archivo municipal con fechas y adjuntos.
- Estado operativo: captura útil disponible pero **cobertura parcial** por el histórico de eTablón no verificable; requiere revisión cuando ese postback/archivo pueda consultarse públicamente.
