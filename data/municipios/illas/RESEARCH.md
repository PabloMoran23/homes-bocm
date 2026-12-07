# Investigación municipal: Illas

## Fuentes oficiales

- Tablón electrónico principal (todos los anuncios vigentes, todas las áreas): https://illas.sedelectronica.e-ayuntamiento.es/tablondeanuncios/default.aspx
- Tablón público alternativo/enlace desde portada: https://illas.sedelectronica.e-ayuntamiento.es/tablondeanuncios/
- Archivo de anuncios expirados: https://illas.sedelectronica.e-ayuntamiento.es/tablondeanuncios/default.aspx?pub=false
- RSS oficial del tablón: https://illas.sedelectronica.e-ayuntamiento.es/tablondeanuncios/tablon_rss.aspx
- Portal municipal y vínculo desde la sede: https://www.ayto-illas.es/
- Planeamiento: Registro oficial de Planeamiento y Gestión Urbanística del Principado, ficha vigente del PGOU Illas (expediente C-0158/07): https://www54.asturias.es/rpgur/action/publico/gestionConsulta?idInstrumento=1886&method=retrieve
- Visor urbanístico regional y acceso al registro: https://www.ayto-illas.es/normativa-urbanistica

La sede oficial enlaza el tablón desde su portada y ofrece un RSS. La plataforma es Sedipualb@/e-ayuntamiento, no Gestiona. Se captura el listado vigente y la primera página del archivo expirado, sin filtros por tema, área o fecha.

## Captura y límites observados

La captura en vivo solicitada se ejecutó el 2026-12-06 mediante `municipio.anuncios_runner.update`, con salida en `evidence/`. Resultado: 40 avisos únicos (10 del listado vigente y 30 de la primera página del archivo), 2 listados consultados y 40 fichas individuales visitadas: 42 páginas HTTP en la captura. El estado es `complete: false` (`truncated: true`) porque el archivo declara más páginas/años disponibles. El RSS verificado manualmente publicó 10 elementos y coincidió con el listado vigente.

En los 40 registros capturados constan fechas de publicación entre 2026-07-27 y 2026-12-01; fechas de fin entre 2026-08-06 y 2028-12-31. Los 40 tenían fecha de publicación documentada. Cuatro fichas exponían un expediente. Ninguna ficha expuso campos de categoría, procedimiento, descripción o adjuntos reconocibles por el lector. Los títulos incluyen anuncios de personal, juntas, ayudas, exposición ambiental, hacienda y otros temas, confirmando que el tablón es general y no se restringe a urbanismo. Las clasificaciones aparecen `pendiente`.

La variante `?pub=false` confirma que existe un archivo público por años y páginas (`ddlAño` y `ddlPaginaAnuncios`) y expone anuncios expirados. La implementación obtiene su primera página y marca `truncated=true` cuando hay más páginas; no se presume cobertura completa. La cobertura del archivo es parcial: falta iterar las opciones de año y los postbacks ASP.NET de todas las páginas. La captura no elimina avisos históricos y el estado advierte que está truncada. En vivo el listado puede cambiar entre lecturas; se conservan enlaces/documentos únicos por su ID numérico estable.

La ficha del RPGUR acredita el PGOU vigente de Illas, expediente C-0158/07. El adaptador conserva ese instrumento como proyecto normalizado, con aprobación definitiva 2008-04-09 y publicación del texto refundido 2009-05-05, ambas fechas explicitadas por el registro. No se asigna geometría. No se halló un registro público de licencias concedidas ni ejecución de obras; licencias se mantiene desactivado. No se ha configurado agenda municipal.

## Extractor

El adaptador de anuncios devuelve la unión deduplicada entre el tablón vigente y el archivo consultable, incluye fechas documentadas y enlaces oficiales. El procedimiento, categoría, expediente, descripción y adjuntos se rellenan solo si se exponen en la ficha pública. Cada fallo de página o ficha deja la captura truncada. Las clasificaciones quedan pendientes para el pipeline común.
