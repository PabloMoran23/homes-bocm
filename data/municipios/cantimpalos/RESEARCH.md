# Cantimpalos: fuentes y cobertura

Consulta en directo: 2026-12-06. La captura es de solo lectura y guarda evidencia local en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

## Anuncios municipales

- Tablón oficial: [https://cantimpalos.sedelectronica.es/board/](https://cantimpalos.sedelectronica.es/board/), publicado por la sede electrónica municipal esPublico Gestiona. Se utiliza el lector compartido `municipio.gestiona_board.read_board` y se conserva la categoría, el procedimiento y los demás campos de cada fila.
- Páginas: 2 listados (página inicial y 1 respuesta AJAX de «Mostrar más»); 12 avisos únicos; `clicks=1`, `truncated=false`. La captura cubrió todos los avisos que el tablón ofreció en esta lectura.
- Fechas de publicación expresas: 12/12 avisos, entre `2019-01-24` y `2026-11-03`. Fechas de fin: 0/12. Expediente, procedimiento, categoría, descripción y enlace de documento: 12/12. Los enlaces `preview-document` son documentos oficiales de la sede.
- La página contiene avisos de varios tipos: bandos, padrón, calendario fiscal y una información pública ambiental/urbanística, entre otros. No se aplica filtro por tema ni fecha; las capturas quedan pendientes de clasificación.
- La sede muestra además [trámites](https://cantimpalos.sedelectronica.es/info.0), [perfil de contratante](https://cantimpalos.sedelectronica.es/contractor-profile-list) y [órganos colegiados](https://cantimpalos.sedelectronica.es/). No se encontraron otros tablones o espejos municipales oficiales separados. La plataforma general de contratación y el BOP provincial no se incorporan como fuentes de anuncios: son servicios independientes, no un archivo dedicado del tablón municipal.

## Planeamiento / proyectos

- Feed oficial verificado: [Archivo de Planeamiento Urbanístico y Ordenación del Territorio de Castilla y León (PLAU)](https://servicios.jcyl.es/PlanPublica/default_plau.do). Se seleccionó Segovia y Cantimpalos (código INE `40041`) en su consulta oficial de documentos. [Mapa PLAU de Cantimpalos](https://idecyl.jcyl.es/siur/index.html?id=40041).
- La consulta oficial anunció 27 documentos en páginas de 15 y 12 filas. Se recorrieron 2 páginas y se capturaron 27 registros; cuatro filas no tienen un enlace a documento digital, aunque tres aportan un identificador de registro oficial. Los enlaces disponibles van al índice oficial PLAU.
- Fechas de publicación explícitas: 26/27, desde `1986-02-21` hasta `2017-12-27`; una fila de agrupación («PP ZONA SURESTE») no ofrece fecha. Las fechas de acuerdo se mantienen donde aparecen en el archivo. Se conserva el libro y el instrumento originales. La cobertura refleja el archivo municipal registrado en PLAU, no geometrías ni expedientes en tramitación que no estén publicados allí.
- El documento de 2024 publicado en la [sede de contratación de Cantimpalos](https://contrataciondelestado.es/wps/wcm/connect/PLACE_es/Site/area/docAccCmpnt?DocumentIdParam=48f88315-e78d-4021-851b-929cf46e6d9e&cmpntname=GetDocumentsById&source=library&srv=cmpnt) acredita que el Ayuntamiento inició una contratación para redactar nuevas normas urbanísticas. Es útil como referencia del procedimiento, pero no es el feed de planeamiento; la publicación en el tablón se captura si aparece allí.

## Otras fuentes y alcance

La sede electrónica es la fuente municipal de anuncios. El BOP de Segovia y la Plataforma de Contratación del Sector Público pueden contener publicaciones relacionadas, pero sus feeds generales no son parte de esta captura por no ser tablones o archivos dedicados de Cantimpalos. Los avisos del tablón conservan, en cambio, sus enlaces oficiales a documentos y boletines cuando la fila los proporciona.

No se detectaron páginas fallidas, límites, bucles ni truncamiento durante estas lecturas. El tablón refleja los avisos visibles en la fecha de consulta; PLAU refleja los documentos que el archivo oficial registra para Cantimpalos.
