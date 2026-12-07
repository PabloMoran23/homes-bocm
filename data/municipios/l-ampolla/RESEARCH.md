# L'Ampolla: fuentes municipales

## Tablón y cobertura de anuncios

Fuente principal: tablón oficial de la sede electrónica, servido por eSPublico Gestiona:
[https://ampolla.eadministracio.cat/board/](https://ampolla.eadministracio.cat/board/).
La web municipal enlaza el tablón desde [Tauler d'Anuncis](https://www.lampolla.cat/informacio-oficial/tauler-danuncis).
La ficha de transparencia de la Diputació/AOC, [Tauler d'edictes i anuncis](https://seu-e.cat/ca/web/ampolla/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis), indica que está disponible en Gestiona y enlaza al mismo tablón; no expone un segundo listado ni un archivo independiente.

El tablón expone todos los tipos en la opción «Mostrant: Tots» y pagina con el control «Veure'n més» mediante Wicket. La lectura del 2026-12-07 recorrió dos páginas (página inicial y una respuesta AJAX), un clic de paginación, y obtuvo 11 anuncios únicos. El lector compartido confirmó que el control quedó oculto al terminar; resultado `truncated=false`, estado `complete=true`. No había una página de archivo o histórico enlazada en la sede o en las páginas municipales revisadas. No se filtra por tema, categoría ni fecha.

La captura incluyó categorías originales de urbanismo, ocupación pública, ordenanzas/reglamentos y anuncios; procedimientos de contratación, disposiciones normativas, actuaciones urbanísticas, planificación de personal, concesión de subvenciones y procedimiento genérico. Todos los 11 registros tenían título, URL de vista previa del documento, expediente, procedimiento, categoría, descripción y fecha de publicación. No se ofreció fecha de fin ni un enlace de adjunto separado en las filas. Las fechas publicadas abarcaron de `2025-06-06` a `2026-12-03`; se conservaron en ISO `YYYY-MM-DD`. Los identificadores se generan con el host y UUID del documento de Gestiona.

La sede de transparencia confirma que la página del tablón es un acceso a Gestiona, no una réplica con registros adicionales. El servicio municipal [eBando](https://www.lampolla.cat/informacio-oficial/ebando) ofrece avisos de eventos e información de interés mediante una aplicación externa; es un canal informativo separado, no el tablón de edictos. Se deja como enlace útil. No se incorporan el BOPT general ni el perfil general de contratación de la Generalitat: no son tablones municipales ni archivos municipales dedicados.

## Evidencia local de la captura

`evidence/anuncios.jsonl` y `evidence/anuncios_state.json` son la salida del paso real `municipio.anuncios_runner.update`. `evidence/source/` conserva la página inicial HTML, la respuesta Wicket de la segunda página y las páginas de enlace municipal, transparencia y planeamiento inspeccionadas. La fila de empleo público en la salida es una comprobación de que la captura no descarta avisos no urbanísticos.

## Planeamiento y proyectos

La página municipal [Planejament Urbanístic](https://www.lampolla.cat/informacio-oficial/urbanisme/planejament-urbanistic) enlaza el [Registro de planeamiento urbanístico de Cataluña, filtrado por el INE 43906](https://dtes.gencat.cat/rpucportal/AppJava/cercaExpedient.do?reqCode=cerca&municipiSel=43906) y el [Mapa urbanístico de Cataluña](https://dtes.gencat.cat/muc-visor/AppJava/home.do?municipi=43906&set-locale=ca). La documentación del POUM también está disponible en el [archivo municipal de urbanismo](https://web.ampolla.cat/urbanisme/). Por eso se mantiene `proyectos.enabled: true` y el adaptador emite una ficha del POUM vigente, separada de los anuncios. La página que enlaza esos recursos no da una fecha de publicación del POUM ni geometría del expediente; esos campos quedan vacíos. La salida no afirma una geometría ni fechas de actualización como fechas de aprobación.

El archivo de urbanismo municipal organiza documentos del POUM, modificaciones y proyectos de urbanismo por carpetas/años; no se ha tratado cada fichero de ese archivo como un proyecto geográfico individual. La ficha de proyectos indica esa limitación y enlaza a los registros oficiales para consulta. `licencias.enabled=false` porque no se encontró un registro público fiable de licencias concedidas; `schedule.enabled=false` porque no se verificó un feed oficial de ejecución/cronograma.

## Archivos consultados en la verificación

- [Tablón Gestiona](https://ampolla.eadministracio.cat/board/): listado y paginador actual.
- [Tauler d'Anuncis municipal](https://www.lampolla.cat/informacio-oficial/tauler-danuncis): acceso a Gestiona.
- [Tauler d'edictes y anuncios en Seu-e](https://seu-e.cat/ca/web/ampolla/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis): espejo/directorio de Gestiona.
- [Planejament Urbanístic municipal](https://www.lampolla.cat/informacio-oficial/urbanisme/planejament-urbanistic): acceso al RPUC y al MUC.
- [Índice de documentos urbanísticos](https://web.ampolla.cat/urbanisme/): POUM, normativa, modificaciones y documentos de proyectos/actividades.
- [eBando municipal](https://www.lampolla.cat/informacio-oficial/ebando): canal externo de avisos generales.
