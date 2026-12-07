# Montesa — INE 46174

Verificado en vivo el 2026-12-06. La salida de anuncios recoge el tablón oficial de la sede electrónica Gestiona. El inventario de planeamiento se conserva por separado.

## Tablón y cobertura de anuncios

- Tablón municipal oficial: https://montesa.sedelectronica.es/board/ — HTTP 200.
- La sede indica «Mostrando: Todos» y expone una tabla Gestiona con columnas Documento, Expediente, Procedimiento, Categoría, Descripción y Fecha de Publicación. La página ofrecía un registro y no mostraba «Mostrar más» ni un archivo/histórico del tablón.
- Captura real con `municipio.anuncios_runner.update`, con `manifest._output_dir` apuntando a `evidence/`: 1 anuncio, 0 clics/páginas AJAX, `complete: true`, `truncated: false`. Evidencia local: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.
- Registro capturado: “BOP-no-97-de-25_05_26-Concesion benestar animal 26”; fecha publicada 2026-07-03; expediente 720/2025; procedimiento original “Subvencions Sol·licitades a Una altra Administració”; categoría “Ayudas y Subvenciones”. La descripción y el enlace oficial de vista previa se preservan. Es una subvención, no un expediente urbanístico, y se incluye porque el tablón no se filtra por tema.
- El documento anuncia una ayuda de la Diputación de Valencia. No se encontró una réplica municipal en el BOP: el tablero Gestiona es la publicación municipal capturada. El BOP general de Valencia y la Plataforma de Contratación del Sector Público son fuentes independientes, no tableros municipales dedicados, por lo que se enlazan como referencias y no se suman al corpus del tablón.

La sede también enlaza el Portal de transparencia: https://montesa.sedelectronica.es/transparency. Su portada agrupa documentos por materias y muestra, entre otras, las categorías “Urbanismo, obras públicas y medio ambiente” (17) e “Información pública” (24). Es una biblioteca de transparencia, no un archivo identificado del tablón; no se mezclaron expedientes/documentos de esas materias con anuncios. Las categorías se expanden con Wicket AJAX y una consulta pública de la categoría de información pública devolvió una respuesta vacía (HTTP 200, un espacio), así que sus filas no se usan como otra lista de anuncios. No hay un archivo público del tablón enlazado desde la página revisada.

## Planeamiento

La página municipal de Urbanisme enlaza el registro autonómico como “Pla General Montesa”:

- Página municipal: https://www.montesa.es/ca/pagina/urbanisme — HTTP 200.
- Registro Autonómico de Instrumentos de Planeamiento Urbanístico de la Generalitat: https://mediambient.gva.es/auto/urbanismo/reg-planeamiento/4%20VALENCIA/46174%20MONTESA/ — índice HTML público.
- El índice tiene la carpeta “1 P. GENERAL”, que lista dos instrumentos. La captura siguió cuatro páginas del registro: índice municipal, categoría, y las dos carpetas de instrumento. Salida: 2 registros, en `evidence/proyectos.jsonl`.
- Instrumentos: PG Montesa, expediente 46174-1000, identificador registral 2018-0257; y Catálogo de bienes y espacios protegidos, expediente 46174-1001, identificador registral 2022-0108. Cada registro conserva su carpeta oficial y un PDF de inscripción registral. No se interpretan los números incluidos en identificadores como fechas de aprobación/publicación.
- El índice no acredita fechas de aprobación o publicación ni proporciona geometrías vinculadas a los expedientes. Se dejan fechas vacías y `publication_ready: false`; no se inventan coordenadas.

## Otras fuentes oficiales revisadas

- Portada municipal: https://www.montesa.es/ — HTTP 200; enlaza Urbanisme, sede, transparencia y perfil del contratante.
- Perfil del contratante enlazado por el Ayuntamiento: https://contrataciondelestado.es/wps/portal/plataforma. Servicio general de contratación, fuera de la captura municipal de anuncios.
- BOP de Valencia: https://bop.dival.es/ — boletín provincial general; fuera del alcance salvo una réplica dedicada a Montesa, que no se identificó.
- DOGV: https://dogv.gva.es/ — boletín autonómico general; no se identificó un archivo dedicado a anuncios de Montesa.

## Validación

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_montesa -v`: 3 pruebas correctas. Cubren un anuncio de empleo no urbanístico, lectura del tablón con más de una página, y extracción/deduplicación de instrumentos con fechas ausentes.
- El lector compartido Gestiona entregó una lectura completa real con 1 fila y 0 clics. El manifest activa `anuncios.enabled`, fija la URL oficial, y apunta `portal.adapter` al adaptador municipal.
- Las licencias y la ejecución programada están desactivadas; `geocode.jitter_missing` es false.
