# Lezuza: captura municipal y cobertura

## Tablón oficial

- Tablón electrónico oficial del Ayuntamiento, alojado por SediPualba: <https://lezuza.sedipualba.es/tablondeanuncios/default.aspx>.
- Archivo público accesible desde «Obtener certificados de publicación»: <https://lezuza.sedipualba.es/tablondeanuncios/default.aspx?pub=false>. El selector público anunció 21 páginas durante esta captura; se leyeron las 21 páginas por postback ASP.NET (20 cambios de página), con 618 registros archivados.
- RSS oficial del mismo tablón: <https://lezuza.sedipualba.es/tablondeanuncios/tablon_rss.aspx>. Devolvió 10 registros, coincidentes con la lista activa.
- Las páginas de cada aviso enlazan documentos descargables bajo el mismo tablón. Los registros capturados preservan el texto visible y las URL/nombres de esos adjuntos.

## Captura en vivo

Ejecución el 2026-12-06 con `municipio.anuncios_runner.update` y `manifest._output_dir` dirigido a `evidence/`:

- Resultado: `status=ok`, 628 filas únicas, 20 cambios de página y `truncated=false` (`evidence/anuncios_state.json`). Todas quedaron pendientes de clasificación.
- Fuentes consultadas: listado activo (10 filas), 21 páginas de archivo (618 filas) y RSS (10 filas). La unión se deduplicó por el ID numérico estable del anuncio; el total es 628.
- Se visitaron las 628 páginas individuales de anuncios. 628/628 exponen título, texto visible, código de anuncio, fecha inicial y fecha final de exposición; 627/628 exponen adjuntos (862 enlaces en total). La sede no expone una categoría o procedimiento por registro de forma consistente, así que esos campos no se rellenan por inferencia.
- Fechas de exposición observadas: inicio entre 2015-02-19 y 2026-12-01; fin entre 2015-03-03 y 2027-09-30. Son las fechas explícitas de la tabla del tablón, normalizadas a ISO.
- La evidencia guardada en `evidence/` contiene el HTML de los listados y las 21 páginas archivadas, el RSS y el HTML individual de cada aviso, además de `anuncios.jsonl` y `anuncios_state.json`.

El archivo de certificados expone un selector paginado cuya última página fue alcanzada y la respuesta final contenía 18 filas; no hubo errores de página ni de detalle. La lectura representa todo el archivo que el tablón público ofrecía en el momento de la captura. No se encontraron otros tablones municipales oficiales o réplicas dedicadas. El Boletín Oficial de la Provincia es un boletín general, no una réplica del tablón, por lo que queda fuera de esta captura: <https://www.dipualba.es/bop/>. El perfil de contratante también está enlazado desde la sede y se mantiene fuera al ser un servicio de contratación separado.

## Planeamiento y proyectos

La Junta de Comunidades de Castilla-La Mancha publica el inventario oficial de planeamiento municipal en <https://urbanismo.castillalamancha.es/planeamiento/planeamiento-municipal/instrumento-planeamiento-municipal> y un servicio cartográfico específico en <https://geoservicios.castillalamancha.es/arcgis/rest/services/Vector/Planeamiento_Municipal/MapServer>. La documentación de la Junta confirma el Plan de Ordenación Municipal de Lezuza, aprobado por la Comisión Provincial el 2010-03-16 y publicado en el DOCM el 2010-07-22. Se conserva el documento de aprobación en <https://urbanismo.castillalamancha.es/sites/default/files/expedientes/CPUAB2010_03_16.pdf>.

Por ello `proyectos.enabled=true` y la salida incluye el instrumento general documentado. La ficha y los documentos consultados no proporcionan un inventario municipal completo y vigente de ámbitos/proyectos con geometrías parcelarias; la salida de proyectos queda limitada al POM y declara geometría no disponible. El propio inventario regional advierte que su documentación tiene carácter informativo y puede no incluir material municipal no remitido o modificaciones aún no refundidas.

No se verificó un registro público municipal de licencias concedidas: `licencias.enabled=false`. No se configuró calendario de obras: `schedule.enabled=false`; la geocodificación mantiene `jitter_missing=false`.

## Pruebas

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_lezuza` pasa las pruebas de captura de un aviso no urbanístico y de lectura de páginas múltiples del archivo.
