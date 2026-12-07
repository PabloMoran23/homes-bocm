# Puente la Reina / Gares

## Anuncios municipales

Fuentes oficiales revisadas:

- Tablón vigente de la [Sede Electrónica municipal](https://sedeelectronica.puentelareina.es/tablondeanuncios/default.aspx).
- Archivo público del mismo tablón: [anuncios anteriores](https://sedeelectronica.puentelareina.es/tablondeanuncios/default.aspx?pub=false), con selector de páginas y de año. Se recorrieron todas las páginas y no se aplicaron filtros.
- [RSS oficial del tablón](https://sedeelectronica.puentelareina.es/tablondeanuncios/tablon_rss.aspx), capturado y unido al listado HTML. Sus 7 registros coincidieron con los 7 del listado vigente.
- El [enlace «Tablón» del sitio municipal](https://www.puentelareina-gares.es/tablon/) redirige al tablón de la sede; no es una segunda fuente.

La captura local se realizó el 2026-12-06 con `municipio.anuncios_runner.update` y `manifest._output_dir` establecido en `evidence/`. Resultado: 303 anuncios únicos, estado `complete: true`, `truncated: false`. Se visitaron el listado vigente, el RSS, las 10 páginas del archivo (296 filas únicas) y los 303 detalles. El listado vigente y el RSS tenían 7 avisos, todos ya incluidos en la unión. No hubo páginas fallidas ni se alcanzó el límite de páginas.

Los 303 detalles proporcionaron fecha de publicación, fin de exposición, código de anuncio y al menos un enlace de documento. Fechas de publicación observadas: 2023-11-13 a 2026-11-27; fechas de fin: 2023-11-14 a 2027-12-31. El tablón ofrece filtros de área (Acuerdos y resoluciones municipales, Bando, Convocatorias y concursos, Edictos, Empleo público, Otras AAPP – Gobierno de Navarra, Otras AAPP – Otros y Otros), pero no asigna ni muestra de forma fiable un área/categoría por anuncio en las filas o los detalles públicos. Tampoco expone un procedimiento o descripción separados; esos campos no se inventan. Se capturaron todos los asuntos, también avisos ajenos a urbanismo.

La carpeta `evidence/puente-la-reina/` conserva HTML de las dos listas, el RSS, las 10 páginas del archivo y los detalles. `evidence/anuncios.jsonl` contiene las 303 filas; `evidence/anuncios_state.json` registra la lectura completa. Los documentos se enlazan mediante sus URL públicas `documento.aspx` de la sede.

El Boletín Oficial de Navarra ([BON](https://bon.navarra.es/es/)) es un boletín general, no un espejo municipal dedicado. Queda fuera de esta captura por alcance. Cuando un anuncio del tablón remite al BON, se conserva el aviso municipal y el documento enlazado desde su ficha; no se declara incompleto el tablón por no rastrear el boletín general.

## Planeamiento / proyectos

La transparencia municipal enlaza el [registro de Planes de ordenación urbana y convenios](https://www.puentelareina-gares.es/transparencia/urbanismo-obras-publicas-y-medioambiente/planes-de-ordenacion-urbana-y-convenios-urbanisticos/) y dirige al [Sistema de Información Urbanística de Navarra (SIUN)](https://administracionelectronica.navarra.es/SIUN_Consulta/Index.html#/instrumentos/PG). SIUN ofrece un inventario municipal consultable y fichas con expedientes, fechas, fases de tramitación y documentos; por ello `proyectos.enabled` permanece activado. El adaptador consulta el listado oficial de instrumentos de planeamiento asociados a Puente la Reina / Gares, aprobados con posterioridad al plan general vigente, y sus fichas públicas. Esta fuente registra instrumentos urbanísticos, no un calendario de ejecución de obras.

La lectura del SIUN devolvió 17 instrumentos, con 71 enlaces a documentos. Las fechas explícitas de aprobación definitiva van de 2019-08-02 a 2026-10-06. Se conservan tipo de instrumento, expediente, descripción, fechas, trámites y enlaces documentales en `evidence/proyectos.jsonl`. No se añaden coordenadas ni fechas que el registro no publique.

El sitio municipal tiene una página separada de [Plan Urbanístico Municipal](https://www.puentelareina-gares.es/ayuntamiento/plan-municipal/) que publica documentos de un expediente, pero su contenido enlazado es antiguo; se conserva como referencia y no sustituye al inventario SIUN.

## Estado y límites

- Licencias y calendario: desactivados; no se ha verificado un registro público fiable de licencias municipales ni un calendario de actuaciones.
- Anuncios: lectura en vivo completa; 303 filas y sin incidencias verificadas.
- Planeamiento: 17 instrumentos publicados por el SIUN. Esta salida no pretende inventariar todas las obras municipales ni las licitaciones del servicio de contratación.
