# Benimodo (46063): investigación de fuentes

## Captura de anuncios

- Tablón oficial de la Seu Electrònica (Gestiona): <https://benimodo.sedelectronica.es/board/>. La portada pública redirige a la sede, cuyo menú enlaza “Tauler d'anuncis”. El listado expone columnas Documento, Expediente, Procedimiento, Categoría, Descripción y Fecha de publicación, además de “Mostrar más”. El manifest fija esta URL y `anuncios.enabled: true`; se utiliza `municipio.gestiona_board.read_board` compartido, sin filtros por materia o fecha.
- En la lectura verificada del 2026-12-06 se recorrió la página pública completa: 7 anuncios, 0 clics AJAX, `complete: true`, sin truncamiento. No había un control de paginación en el tablón al momento de la captura. Las fechas explícitas abarcan 2026-10-30 a 2026-12-03; todos tienen expediente, procedimiento, categoría, descripción y enlace de vista previa; no se mostró fecha de fin. Los datos originales se conservaron en `evidence/anuncios.jsonl` y el resumen de captura en `evidence/anuncios_state.json`.
- El sitio municipal mantiene archivos informativos de Bans (<https://benimodo.es/ajuntament/bans/>), oposiciones (<https://benimodo.es/oposicions/>) y noticias por categoría: <https://benimodo.es/category/ofertes-de-treball/> y <https://benimodo.es/category/subvencions/>. Son páginas públicas útiles para rastrear publicaciones históricas y anexos; el contenido comprobado en Bans/Oposicions incluye documentos de años anteriores. No tienen una lista común exhaustiva equiparable al tablón Gestiona, por lo que su contenido no se presenta como captura completa ni se suma selectivamente por tema. La sede anuncia el perfil del contratante, pero el enlace lleva a la Plataforma de Contratación del Sector Público independiente y queda fuera de esta captura.
- No se identificó un espejo municipal específico en la Diputació ni un archivo oficial municipal aparte de los archivos del propio sitio. El BOP de València y el DOGV son boletines generales: no se incorporan como feeds generales. Sus avisos municipales son útiles como enlaces de referencia, no se declara incompleto el tablón por su omisión.

## Feed normal de proyectos / planeamiento

- El Ayuntamiento enlaza desde <https://benimodo.es/ajuntament/pgou/> el apartado Urbanisme del Portal de Transparència: <https://transparencia.benimodo.es/urbanisme/>. El catálogo incluye categorías de Pla General de Ordenació Urbana, Convenis Urbanístics, Estudis d'impacte ambiental y Paratge Natural Ullals Verds, y permite descargar la categoría.
- Se conserva el PGOU como registro de planeamiento municipal, con el documento oficial de normas urbanísticas <https://transparencia.benimodo.es/download/245/normes-urbanistiques/1537/normas-urbanisticas.pdf>. El listado oficial de MIVAU registra para INE 46063 el Plan General de 2006: <https://cdn.mivau.gob.es/portal-web-mivau/urbanismo-suelo/planeamiento-urbanistico/2024_06_27_comunidad_valenciana.pdf>. No se infieren fechas de aprobación/publicación, geometría ni coordenadas. El catálogo no da un feed de expedientes de modificaciones con metadatos estructurados; la cobertura de proyectos es el instrumento vigente disponible y no inventario de actuaciones en curso.

## Cobertura restante

- `licencias.enabled: false`: no se encontró un registro público de licencias concedidas.
- `schedule.enabled: false`: no se verificó un calendario fiable de ejecución de proyectos.
- El tablón publica anuncios vigentes y el lector compartido pagina mediante “Mostrar más” cuando el control aparece (no con `?page=N`). En esta captura no apareció dicho control. Los archivos de noticias, Bans y oposiciones están enlazados arriba para consulta histórica; no se confunden con un archivo íntegro del tablón electrónico.
