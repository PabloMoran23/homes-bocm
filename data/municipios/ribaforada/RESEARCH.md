# Ribaforada: fuentes y captura

## Tablón municipal

- Listado oficial vigente: <https://sedeelectronica.ribaforada.es/tablondeanuncios/default.aspx>
- Página de presentación del tablón: <https://sedeelectronica.ribaforada.es/tablondeanuncios/>
- Archivo/certificados de publicación: <https://sedeelectronica.ribaforada.es/tablondeanuncios/default.aspx?pub=false>
- RSS oficial: <https://sedeelectronica.ribaforada.es/tablondeanuncios/tablon_rss.aspx>
- Ejemplo de detalle y documentos: <https://sedeelectronica.ribaforada.es/tablondeanuncios/anuncio.aspx?id=29006>
- Sede electrónica: <https://sedeelectronica.ribaforada.es/>

La sede identifica expresamente al Ayuntamiento de Ribaforada y ofrece el listado
"Anuncios publicados", un filtro de archivo por años con selector de páginas y
una suscripción RSS. El lector recorre el listado vigente, todas las páginas
expuestas para cada año del archivo y une el RSS por código estable de anuncio.
No aplica filtros por fecha, área, materia ni palabras. La lista separa anuncios
de acuerdos, adjudicaciones, exposición pública, licitaciones, bandos,
convocatorias, edictos, empleo, otras administraciones y otros; se incluyen
todas las áreas porque pertenecen al tablón municipal.

## Captura verificada

Captura local realizada con `municipio.anuncios_runner.update` el 2026-12-07,
escribiendo en `evidence/`. Estado: `ok`, completo, 219 avisos únicos, 113
páginas/listados visitados por el lector (1 listado vigente y 112 páginas del
archivo); RSS consultado además como espejo. Se visitaron también los 219
detalles de anuncio. No se detectaron fallos ni límites.
Los 219 registros cuentan con fecha de publicación documentada; los listados
también proporcionan fecha fin cuando existe (si no figura, se deja vacía).
Las fechas recuperadas van de 2025-02-24 a 2026-11-29. Las páginas de detalle
son accesibles y muestran el código del anuncio, sello de tiempo y documentos
adjuntos; la captura conserva 380 enlaces documentales en los 219 registros,
su URL directa y el código como expediente. Las fechas del listado se normalizan
a ISO. Categoría/procedimiento no se exponen en la fila del listado consultado
y no se inventan.

La web municipal también tiene una sección llamada “Tablón Digital”: 
<https://www.ribaforada.es/carteleria-ayuntamiento-de-ribaforada/>. Se trata de
cartelería/noticias del sitio municipal, no una réplica estructurada del tablón
de sede; su acceso automatizado devolvió HTTP 403. La sede oficial de anuncios
es pública y legible, así que este recurso no impide la captura. La portada
municipal enlaza a la sede mediante “Tablón de anuncios”.

El Boletín Oficial de Navarra es un boletín general de ámbito autonómico y la
contratación pública tiene su servicio propio; ninguno se añade como feed
municipal del tablón. Los anuncios municipales de contratación y el resto de
categorías que el Ayuntamiento publica en su sede sí quedan incluidos.

## Planeamiento y otros flujos

No se encontró un feed municipal fiable y estructurado de planeamiento; por eso
`proyectos.enabled` queda desactivado. Los anuncios y documentos urbanísticos
que el Ayuntamiento publique en el tablón general sí entran en la captura.
Licencias y agenda también quedan desactivadas; no se generan coordenadas ni se
aplica jitter.
