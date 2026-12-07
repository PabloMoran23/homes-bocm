# Berrioplano / Berriobeiti

## Tablón municipal

La sede electrónica oficial enlazada desde la web municipal es Sedipualba:

- [Tablón de anuncios, anuncios vigentes](https://sedeelectronica.berrioplano.es/tablondeanuncios/default.aspx)
- [Anuncios expirados / certificados (`pub=false`)](https://sedeelectronica.berrioplano.es/tablondeanuncios/default.aspx?pub=false)
- [RSS oficial](https://sedeelectronica.berrioplano.es/tablondeanuncios/tablon_rss.aspx)
- [Sede electrónica municipal](https://sedeelectronica.berrioplano.es/default.aspx)

La vista vigente ofrece el listado municipal completo que presenta la sede; la vista `pub=false` muestra los anuncios expirados y es una lista separada. RSS se incluye como fuente redundante: en la captura contenía menos ítems que los listados HTML. Se deduplican por el ID numérico estable del anuncio. Cada detalle enlazado se consulta para recoger su título, sello de tiempo, código de anuncio y documentos adjuntos. La captura no filtra por tema, categoría ni fecha.

### Captura local

Captura ejecutada mediante `municipio.anuncios_runner.update` con `manifest._output_dir` en `evidence/`:

- Resultado: `status=ok`, 57 anuncios únicos, 60 páginas visitadas (tres listados y 57 detalles), `truncated=true`.
- Listado vigente: 27 anuncios; archivo `pub=false`: 30; RSS: 20 ítems, solapados con las listas HTML.
- No falló ninguna página durante esta captura.
- Los 57 registros conservan fechas de publicación y fin explícitas del tablón. Los detalles aportan código/expediente de anuncio y adjuntos enlazados en los 57 casos. El tablón no ofrece categoría ni procedimiento en los registros consultados; no se infieren.
- La captura está marcada incompleta porque el archivo muestra exactamente 30 entradas y no expone paginador. Se desconoce si el servidor limita la vista a 30 y si existen anuncios expirados anteriores fuera de ella. No se afirma que el histórico archivado esté completo.
- El tablón contiene avisos de distintas materias; por ejemplo, el anuncio «BANDO VACUNACIÓN ANTIRRÁBICA OBLIGATORIA DE LOS PERROS» se conserva junto con avisos urbanísticos, empleo, acuerdos, hacienda y demás entradas.

El portal municipal ofrece además [noticias y tablón web](https://www.berrioplano.es/actualidad-2/tablon/), con convocatorias y páginas temáticas. Se trata de páginas editoriales relacionadas, no de otro registro oficial sistemático de edictos; la captura principal usa el tablón de la sede. No se incorporan el [Boletín Oficial de Navarra](https://bon.navarra.es/) general ni servicios generales de contratación: no son tablones o archivos exclusivos del municipio.

## Planeamiento / proyectos

Se verificó el inventario municipal [Urbanismo](https://www.berrioplano.es/servicios/urbanismo/), que enlaza las páginas municipales [Nuevo Plan General Municipal](https://www.berrioplano.es/servicios/urbanismo/nuevo-plan-general-municipal/) y [PEAU’s y modificaciones](https://www.berrioplano.es/servicios/urbanismo/peaus-y-modificaciones/). La página del nuevo PGM documenta la tramitación de la EMOT preliminar. Se activa `proyectos` y se conservan las entradas enlazadas del inventario, sin inventar fases, fechas ni geometría. La página de PEAU’s y modificaciones no expuso expedientes/documentos de detalle durante la revisión; esta salida no pretende ser un inventario histórico completo del SIUN.

No se verificó un registro público municipal de licencias concedidas. `licencias.enabled=false`, `schedule.enabled=false` y `geocode.jitter_missing=false`.

## Verificación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_berrioplano` ejecutó 3 pruebas con resultado OK. Incluyen un aviso no urbanístico, unión de las dos listas oficiales y deduplicación, más el indicador del límite del archivo.
