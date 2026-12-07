# Laguardia — fuentes municipales

## Anuncios públicos

Fuentes oficiales capturadas:

- Tablón de anuncios de la sede electrónica Gestiona: <https://laguardia.egoitzaelektronikoa.eus/board>. El manifest señala expresamente esta URL y el adaptador usa `municipio.gestiona_board.read_board`, que conserva la sesión y recorre la paginación Wicket. La lista expone título/documento, expediente, procedimiento, categoría, descripción y fecha de publicación; cada documento enlaza a su vista previa oficial.
- Archivo municipal Avisos/Bandos: <https://www.laguardiaparticipa.eus/index.php/es/avisos.html>. El sitio municipal enlaza “Bandos” a este archivo. Se siguieron los enlaces de páginas (`start=N`) hasta el final visible; no se filtra por tema, antigüedad ni tipo de aviso. Se conservan las fichas y los adjuntos/enlaces públicos de cada aviso.

Los dos listados se combinan por ID estable basado en la fuente y el URL del documento. Los registros que entren por una página común no se duplican. La categoría publicada del archivo de bandos es “Avisos”; la sede conserva las categorías y procedimientos que muestra, sin reclasificarlos. Todos los avisos nuevos quedan `pendiente` para clasificación posterior.

## Captura en vivo

El 2026-12-06, `municipio.anuncios_runner.update` se ejecutó con `manifest._output_dir` apuntando a `evidence/`. Resultado: 1.516 anuncios, `complete: true`, 150 pasos de continuación. La unión contiene 9 documentos del tablón Gestiona y 1.507 entradas del archivo Avisos/Bandos. La captura está guardada en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`; los registros conservan sus URL absolutas oficiales como evidencia de origen.

- Gestiona: 9/9 incluyen fecha explícita, título, URL de vista previa, expediente, procedimiento, categoría y descripción. Fechas publicadas observadas: 2026-11-11 a 2026-12-03. No se asignaron fechas de fin ni adjuntos que la tabla no expone; el URL de vista previa lleva al documento.
- Avisos/Bandos: 1.507/1.507 incluyen fecha de publicación ISO explícita, título y URL de ficha; fechas: 2020-04-04 a 2026-12-02. El listado permite conservar enlaces a imágenes/PDF y otros adjuntos en 1.496 fichas. Para 26 fichas la página de archivo ofrece texto descriptivo; en las demás el contenido se publica principalmente como imagen o adjunto enlazado.
- No se reportaron páginas fallidas, límites ni ciclos. El tablón Gestiona presenta el listado vigente; no se encontró en la sede un archivo histórico separado para el tablón. El archivo Avisos sí expone paginación histórica, recorrida hasta el final.

## Fuentes relacionadas y límites de alcance

- El ayuntamiento enlaza el **Perfil del contratante** desde la sede y desde su web. Es un servicio de contratación separado, por lo que queda fuera de esta captura; puede consultarse en <https://laguardia.egoitzaelektronikoa.eus/contractor-profile-list> y su página enlaza un histórico en la web municipal.
- El BOTHA publica anuncios de muchas entidades y municipios. No se incorporó el boletín provincial general; no es un tablón municipal ni un archivo oficial dedicado exclusivamente a Laguardia. Los avisos que el propio municipio replica en su tablón o archivo sí se capturan desde esas fuentes municipales.
- El apartado municipal de ordenanzas es un inventario temático de documentos vigentes, no un listado independiente de publicaciones/avisos. Sus nuevas aprobaciones se capturan cuando aparecen en el tablón o en Avisos/Bandos.

## Planeamiento y configuración

El ayuntamiento publica la página oficial del PGOU en <https://laguardia.eus/es/pgou>, con documentación del avance e inicio de evaluación ambiental estratégica. La página indica que aún no hay documentación en los apartados de aprobación inicial y definitiva. Se habilita `proyectos` y se conserva un registro del expediente PGOU, sin fechas ni geometría inferidas. No se verificó un registro público fiable de licencias concedidas: `licencias.enabled: false`. `schedule.enabled: false` y `geocode.jitter_missing: false`.

El manifest usa el código INE `01031`, provincia `Álava` y comunidad autónoma `pais-vasco`.
