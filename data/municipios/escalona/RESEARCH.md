# Escalona — INE 45061

Investigación y captura pública de solo lectura: 7 de diciembre de 2026.

## Tablón municipal

Fuente oficial: [tablón de anuncios de la sede electrónica del Ayuntamiento](https://sede.escalona.es/eAdmin/Tablon.do?action=verAnuncios). La página de inicio del tablón enlaza a esta vista mediante «VER TODOS» y declara que publica los documentos que deben exponerse en el tablón municipal, tanto del Ayuntamiento como los remitidos por otros organismos. La vista contiene un único bloque «Anuncios»; no presenta categorías separadas, enlaces de páginas adicionales ni una opción de archivo histórico. Se siguieron todos los enlaces «+ info» de los registros devueltos.

La captura real recorrió **4 páginas HTML**: la lista «VER TODOS» y las tres fichas individuales. Resultado: **3 avisos, completos, sin truncamiento**. Todos conservan el grupo original `Anuncios`, el identificador de publicación del Ayuntamiento, título, descripción, contenido cuando consta, URL de ficha y enlaces de documento original, documento firmado y certificados que el portal expone. No hay un campo de procedimiento en las fichas observadas. Las fechas conservadas son las fechas explícitas de inicio y fin de publicación y, cuando aparece, «Estará visible hasta»; se normalizaron a `YYYY-MM-DD`.

Registros y fechas disponibles en la captura:

- `566760`, «2 PLAZAS LIBRES POLICIA LOCAL - CONVOCATORIA», inicio/fin `2026-12-02`, visible hasta `2026-12-08`.
- `566160`, «2 PLAZAS LIBRES POLICIA LOCAL - CONVOCATORIA», inicio/fin `2026-11-30`, visible hasta `2026-12-14`.
- `427960`, «SORTEO 2024. Lista definitiva candidatos a Jurado», inicio `2025-01-16`, fin/visible hasta `2026-12-31`.

El tablón no ofrece archivo público de publicaciones ya retiradas. No se halló un segundo tablón municipal dedicado ni una réplica oficial con un archivo distinto. La web municipal [ayto-escalona.com](https://ayto-escalona.com/) contiene noticias y artículos que ocasionalmente enlazan anuncios concretos de la sede, pero no presenta un espejo sistemático del tablón ni un archivo oficial de anuncios; se deja como enlace útil, no como feed adicional. El [perfil del contratante](https://sede.escalona.es/) es un servicio separado y no se captura como tablón municipal. El BOP de Toledo es un boletín provincial general y queda fuera de este alcance.

La evidencia local del HTML recibido y su huella SHA-256 está en `evidence/escalona-source-*.html` y `evidence/sources.jsonl`. El estado de la ejecución y las tres filas procesadas están en `evidence/anuncios_state.json` y `evidence/anuncios.jsonl`.

## Planeamiento, licencias y calendario

Se revisaron las páginas oficiales de transparencia [Planeamiento](https://transparencia.escalona.es/?page_id=185), [Planeamiento de desarrollo](https://transparencia.escalona.es/?page_id=528), [Plan General de Ordenación Urbana](https://transparencia.escalona.es/?page_id=448) y [Urbanismo](https://transparencia.escalona.es/?page_id=17). Sus secciones muestran rótulos generales («Plan General 2009», «Modificaciones Plan General», «Plan General Refundado 2020», planes parciales, planes especiales y estudios de detalle), pero no exponen documentos enlazados ni registros de actuaciones concretas en el HTML público consultado. El contenido embebido de publicaciones de planeamiento estaba vacío. No hay, por ello, un feed fiable de instrumentos o proyectos identificables para producir la salida normal de proyectos; `proyectos.enabled` queda en `false`. Las páginas de transparencia siguen siendo enlaces útiles para consulta manual.

No se verificó un registro público de licencias concedidas ni un calendario municipal de publicaciones; `licencias.enabled` y `schedule.enabled` quedan en `false`. No se inventan proyectos, fechas ni coordenadas.

## Pruebas y alcance

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_escalona -v` ejecutó correctamente tres pruebas deterministas. Incluyen un aviso no urbanístico, preservación de fechas/categoría/enlaces y seguimiento de paginación explícita. La fuente observada no tenía varias páginas: la prueba de paginación usa una segunda página sintética para comprobar el recorrido ante un cambio del portal. La captura viva se hizo con `municipio.anuncios_runner.update`, con `manifest._output_dir` en `evidence/`; devolvió `status=ok`, `rows=3`, `truncated=false`.

La cobertura representa el tablón público vigente que la sede ofrecía en el momento de la captura. La sede no expone anuncios históricos una vez retirados, por lo que la captura no puede reconstruir un archivo histórico ausente de la fuente.
