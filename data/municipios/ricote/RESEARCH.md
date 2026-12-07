# Ricote: fuentes oficiales y cobertura

## Tablón municipal

La sede oficial enlazada como sede electrónica municipal es [eXperta PAEMUR del Ayuntamiento de Ricote](https://sede.ricote.regiondemurcia.es/). Su menú abre el [Tablón de Edictos](https://sede.ricote.regiondemurcia.es/web/tablonEdictos.do?opcion=0&entidad=30034&idioma=1), con un formulario de búsqueda y una lista cargada mediante JavaScript. No es una sede Gestiona: el adaptador consulta el listado eXperta sin seleccionar tipo, procedencia, descripción, referencia ni fechas. Vacía los límites de fecha que el formulario rellena por defecto; no aplica recortes por tema, categoría o antigüedad.

El portal mostró cuatro anuncios en la captura local del **2026-12-06**. La página de resultados fue la única página con registros (`clicks: 0`, `truncated: false`, `complete: true`). El contenido usa `listaJS` y expone fecha de publicación, fecha de retirada, código de expediente, referencia, departamento/órgano y enlaces de descarga. Los cuatro registros conservaron la categoría original `Anuncio`; cada uno tenía dos adjuntos.

| ID del tablón | Título | Publicación | Retirada | Expediente | Procedencia original |
| --- | --- | --- | --- | --- | --- |
| 200 | Publicación en BORM de fecha 4/12/2026, APROBACIÓN PADRÓN AGUA, SANEAMIENTO Y DEPURACIÓN QUINTO BIMESTRE 2026 | 2026-12-04 | 2027-02-12 | 513/2026 | ADMINISTRACIÓN GENERAL |
| 199 | RESOLUCIÓN DE ALCALDÍA DELEGANDO CELEBRACIÓN MATRIMONIO CIVIL | 2026-12-03 | 2026-12-23 | 530/2026 | Alcaldía |
| 196 | Publicación en BORM de fecha 22/10/2026, APROBACIÓN PADRÓN IMPUESTO DE ACTIVIDADES ECONÓMICAS EJERCICIO | 2026-10-22 | 2026-12-23 | 455/2026 | SECRETARÍA-INTERVENCIÓN |
| 193 | ANUNCIO APROBACIÓN PADRÓN IMPUESTO DE ACTIVIDADES ECONÓMICAS EJERCICIO 2026 Y APERTURA PERÍODO COBRO EN VOLUNTARIA | 2026-10-13 | 2026-12-29 | 455/2026 | SECRETARÍA-INTERVENCIÓN |

El segundo aviso acredita que la captura incluye materias no urbanísticas. Las ocho URL de adjuntos se conservaron en `evidence/anuncios.jsonl`; por ejemplo, el documento 168330 se sirve desde la propia sede mediante `opcion=6&idDoc=168330`.

Se revisó el listado sin filtros y se consultaron rangos históricos de 2025, 2024, 2020, 2010 y 2000–2026. Las consultas históricas devolvieron listas vacías; el rango amplio devolvió los mismos cuatro avisos vigentes. No apareció una opción o lista pública separada de archivo histórico. Por ello, `complete: true` describe el tablón vigente expuesto, no un archivo histórico que la sede no ofrece. Las respuestas de portada, lista sin filtros y consulta 2025 se guardaron en `evidence/source-board.html`, `evidence/source-all-results.html` y `evidence/source-archive-2025-query.html`.

La sede identifica la Plataforma de Contratación del Sector Público como un servicio aparte. No es una lista ni un archivo dedicado del tablón municipal y no se integra en esta captura. Tampoco se incorporó el BORM general como feed: los enlaces BORM que adjunta el propio tablón se conservan dentro del anuncio municipal correspondiente.

## Planeamiento y proyectos

Se mantiene la salida normal de proyectos separada de los anuncios. La [CARM identifica el PGMO de Ricote como planeamiento vigente en su situación del planeamiento general, actualizada a 2024-12-31](https://www.carm.es/web/servlet/descarga?ALIAS=ARCH&ARCHIVO=situacion+del+Planeamiento+general&IDCONTENIDO=79). La [ficha oficial SIT Murcia de planeamiento](https://sitmurcia.carm.es/planeamiento-urbanistico) y su [servicio WFS oficial](https://mapas-gis-inter.carm.es/geoserver/SIT_USU_PLA_URB_CARM/wfs?service=WFS&request=GetCapabilities) exponen el planeamiento general de Ricote, pero la ficha fecha su cartografía en **diciembre de 2009** y advierte que la geometría es informativa. Se enlaza también el [documento de aprobación del PGMO publicado en BORM el 2008-08-28](https://www.borm.es/services/anuncio/350096/pdf). Por la antigüedad de la cartografía no se asigna geometría ni se afirma una fecha de actualización reciente. El adaptador publica solo un registro del plan general vigente; el feed no acredita proyectos urbanísticos nuevos.

La página municipal de [Oficina Técnica](https://www.ricote.es/servicios-municipales/oficina-tecnica/) describe competencias de licencias, expedientes y planeamiento, pero no ofrece un registro público consultable de licencias. Por eso `licencias.enabled` queda en `false`. `schedule.enabled` también queda en `false` porque no se encontró un calendario fiable de ejecución de proyectos.

## Verificación local

- `python -m unittest municipio.test_ricote`: tres pruebas pasan, con un aviso no urbanístico, unión/deduplicación de páginas y detección de enlace a página siguiente.
- `municipio.anuncios_runner.update` con `manifest._output_dir = evidence/`: `status=ok`, 4 avisos, 0 páginas siguientes, `truncated=false`.
