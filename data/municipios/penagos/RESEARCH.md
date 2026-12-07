# Penagos — INE 39048

Investigación y captura: 6 de diciembre de 2026.

## Tablón municipal

Fuente oficial: [Tablón de anuncios de la sede electrónica de Penagos](https://penagos.sedelectronica.es/board/). La sede enlaza desde la [página municipal](https://aytopenagos.com/) y usa Gestiona; el manifest configura el lector compartido con `anuncios.enabled: true` y esa URL oficial.

La captura real con `municipio.anuncios_runner.update` visitó la portada del tablón, encontró los tres avisos en la primera página y no encontró control de paginación. Resultado: **3 avisos, 0 clics, `truncated: false`, `complete: true`**. No hubo error, límite ni páginas fallidas. El listado conserva todos los temas: dos registros de categoría «Anuncios» y uno de «Empleo Público».

| Fecha publicada | Título | Categoría | Expediente | Procedimiento |
| --- | --- | --- | --- | --- |
| 2026-11-30 | Anuncio de la convocatoria | Anuncios | PLN/2026/6 | Convocatoria de El Pleno |
| 2026-02-18 | ANUNCIO PUBLICADO BOC | Empleo Público | 63/2026 | Selecciones de Personal y Provisiones de Puestos |
| 2025-12-18 | Aprobación definitiva de la Ordenanza Fiscal reguladora de la Tasa por Prestación del Servicio de Recogida de Residuos | Anuncios | 455/2025 | Aprobación o Modificación de Ordenanza Fiscal Reguladora |

La sede muestra un enlace «Archivo» en el catálogo de trámites, pero al abrirlo conduce a `https://penagos.sedelectronica.es/dossier.1` (catálogo de trámites; ofrece «Solicitud de Consulta de Fondos del Archivo»), no a un archivo histórico del tablón. La página municipal muestra el resumen de avisos y «Más publicaciones», que enlaza al tablón; no se encontró otro tablón municipal ni un archivo público específico de avisos. La captura comprende el listado público que expone la sede.

El Ayuntamiento enlaza también el [perfil del contratante en la Plataforma de Contratación del Sector Público](https://contrataciondelestado.es/). Es un servicio de contratación separado y no un tablón municipal. El [Boletín Oficial de Cantabria](https://boc.cantabria.es/) es un boletín provincial general; no se ha agregado como feed municipal independiente. El aviso laboral citado como «ANUNCIO PUBLICADO BOC» permanece capturado desde su publicación en el tablón de Penagos.

## Planeamiento municipal

El manifest conserva el flujo de proyectos habilitado porque se verificó un inventario oficial. La aplicación [AUCAN — Archivo de Planeamiento Urbanístico de Cantabria](https://www.territoriodecantabria.es/urbanismo/aucan) declara como objeto reunir y difundir planeamiento municipal, y enlaza su [aplicación pública](https://aplicacionesweb.cantabria.es/aucan/public/home). Sin iniciar sesión, se visitaron `/aucan/public/home`, la búsqueda municipal `POST /aucan/public/busqueda`, la ficha resultante `https://aplicacionesweb.cantabria.es/aucan/public/zona/paspisuena/penagos` y el árbol JSON público `https://aplicacionesweb.cantabria.es/aucan/public/planes?idMunicipio=48`. El adaptador consulta ese árbol y genera un registro por archivo descargable.

La captura verificó **55 documentos**: **53** bajo «Actual» y **2** bajo «No Vigente», que se conservan y mantienen el estado en su jerarquía original. Son archivos de la Delimitación de Suelo Urbano de 1985, sus modificaciones y otros documentos urbanísticos municipales. Cada registro retiene el nombre documental, ruta/categoría original, ID AUCAN, URL absoluta de descarga y ruta al árbol consultado. Hay fechas BOC explícitas para 53 documentos: 28 con 1985-11-25, 10 con 1995-12-22, 9 con 1995-12-19, 3 con 2001-09-12, 2 con 2003-04-14 y 1 con 2013-06-14. Los dos restantes no reciben fecha. No se asignan coordenadas ni geometría.

AUCAN advierte que su información es informativa, puede contener errores y no sustituye a los originales. El feed cubre los documentos visibles en el árbol público de Penagos en la fecha de captura; el adaptador falla ante una respuesta vacía o municipio/árbol inesperado. No descarga masivamente los PDF durante la captura: los registros enlazan a los originales públicos.

## Evidencia y validación

La captura local se guardó en `evidence/anuncios.jsonl`, `evidence/anuncios_state.json` y `evidence/proyectos.jsonl`. Se conservaron también las respuestas públicas consultadas: `evidence/penagos-board.html`, `evidence/aucan-home.html`, `evidence/aucan-penagos.html` y `evidence/aucan-penagos-tree.json`.

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_penagos -v`: **3 tests correctos**. Cubren un aviso de empleo no urbanístico, la lectura de dos páginas con el lector Gestiona compartido y el parseo del árbol oficial AUCAN.

Licencias desactivadas: no se ha verificado un registro público de licencias concedidas. Agenda desactivada; `geocode.jitter_missing` permanece en `false`.
