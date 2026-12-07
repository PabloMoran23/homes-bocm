# Serinyà: fuentes municipales verificadas

## Anuncios

La sede electrónica municipal enlaza el [Tauler d'edictes i anuncis](https://seu-e.cat/ca/web/serinya/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis), servido por el [e-TAULER de AOC para Serinyà](https://tauler.seu-e.cat/inici?idEns=1719030008). La API pública del tablón (`/api/edictes`, `ens=1719030008`, locale `ca`) ofrece páginas numeradas y devuelve tanto anuncios activos como el archivo histórico. Se recorrieron las 25 páginas, sin filtros por materia, estado o fechas. El detalle público de cada edicto, su evidencia firmada y los documentos publicados también fueron accesibles.

La sede ofrece además [Convocatòries de personal](https://seu-e.cat/ca/web/serinya/govern-obert-i-transparencia/informacio-institucional-i-organitzativa/empleats-publics/convocatories-de-personal), cuya fuente declarada es CIDO. Se incluyó el [conjunto de datos público de convocatorias de personal](https://dadesobertes.seu-e.cat/dataset/iio-p-convocatories-personal), filtrado por el código oficial del ente `1719030008`, incluidas sus páginas archivadas. Es un espejo municipal dedicado de la Diputació de Barcelona y complementa las entradas de empleo del tablón.

Captura local del 2026-12-06 mediante `municipio.anuncios_runner.update` con `manifest._output_dir = evidence/`:

- e-TAULER: 245 anuncios, 25 páginas consultadas (24 páginas siguientes), 245 identificadores únicos. Publicación: 2018-11-09 a 2026-11-26; fecha de fin documentada en 240. Categoría/clasificaciones originales disponibles en 245, subcategoría/procedimiento en 240, expediente y nombre de archivo en 245, adjuntos en 245. Se conservaron los estados originales `ACTIU`/`HISTORIC`; no se filtró el archivo.
- CIDO: 14 convocatorias, una página API (14 registros); publicación: 2019-11-19 a 2026-06-02. El último anuncio, materia/categoría original, procedimiento de selección y enlaces a documentos están informados en 14; expediente en 7 y plazo de presentación en 11. Se conservaron los enlaces y campos originales disponibles.
- Unión: 259 registros; sin errores de páginas ni de detalle/evidencia/adjuntos, `truncated=false`, estado completo. No se hallaron coincidencias exactas de título y fecha de publicación entre ambas listas. Las filas conservan un ID estable por fuente, URL de origen y los metadatos publicados. Los enlaces de descarga del e-TAULER se resuelven a URL firmadas por su API; el enlace estable del edicto y de su evidencia se conserva en cada fila.

El tablón e-TAULER y la lista CIDO son las fuentes de anuncios configuradas. El [perfil de contractant](https://contractaciopublica.cat/ca/perfils-contractant/detall/9481010) enlazado desde la sede es un servicio de contratación independiente, y el BOP de Girona es un boletín provincial general: no son espejos municipales del tablón y no se incorporan a esta captura.

## Planeamiento

La sede expone el inventario municipal [Normativa urbanística](https://seu-e.cat/ca/web/serinya/govern-obert-i-transparencia/accio-de-govern-i-normativa/urbanisme/normativa-d-urbanisme). Se recorrió su tabla completa y se verificaron 20 registros con enlaces a documentos; 18 tienen fecha explícita (2016-04-11 a 2026-04-30). Este inventario da una fuente municipal verificable para la salida normal de proyectos. No publica geometría asociada, por lo que las filas indican `publication_ready=false` y no inventan coordenadas.

No se verificó un registro público de licencias concedidas; por eso `licencias.enabled=false`. La captura horaria está desactivada (`schedule.enabled=false`) y `geocode.jitter_missing=false`.
