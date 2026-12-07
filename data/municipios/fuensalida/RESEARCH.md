# Fuensalida — INE 45066

Verificado el 2026-12-07 mediante lectura pública de la sede electrónica municipal.

## Anuncios oficiales

Fuentes oficiales capturadas: [Tablón municipal en carpeta](https://carpeta.fuensalida.com/eAdmin/Tablon.do?action=inicioTablon) y su espejo en [sede.fuensalida.es](https://sede.fuensalida.es/eAdmin/Tablon.do?action=inicioTablon). Ambos responden con la misma vista; los anuncios se deduplican por el ID estable municipal. La sede identifica al Ayuntamiento como responsable de los contenidos. Fuente principal: [Tablón municipal de edictos y anuncios](https://carpeta.fuensalida.com/eAdmin/Tablon.do?action=inicioTablon). La sede afirma que publica los documentos legalmente sujetos al tablón, tanto del Ayuntamiento como los remitidos por otros organismos públicos. El enlace «VER TODOS» dirige a la vista `action=verAnuncios`, que presenta las secciones del tablón en una página; no emplea paginación en la captura observada. Se recorren todos los enlaces individuales de anuncio de todas las secciones, no se filtra por materia ni fecha, y el lector sigue cualquier enlace oficial `rel=next` o “Siguiente” si se incorpora paginación en el futuro.

Captura viva con `municipio.anuncios_runner.update` y `manifest._output_dir = evidence/`: 30 anuncios únicos, 11 en «Anuncios» y 19 en «Empleo Público»; se visitaron 2 páginas de listado (una por host espejo), sin páginas siguientes, `truncated=false`, lectura completa de la vista actual. Todos conservan el identificador de anuncio municipal, URL directa HTTPS, título, sección original y periodo de exposición explícito. Los periodos observados abarcan inicios entre 2024-10-01 y 2026-12-05, con fechas finales explícitas. El pipeline deja los 30 con `clase: pendiente`.

La ficha individual de anuncio es accesible mediante su enlace municipal. La vista de listado ofrece también botones PDF/firma mediante JavaScript (`abrirOriginal`/`abrir`) con tokens, no como enlaces HTTP directos; no se construyen URLs de descarga no verificadas. No se halló un archivo histórico público separado ni enlace a publicaciones retiradas. Por tanto, la cobertura declarada es el tablón vigente completo que expone la sede, no un archivo histórico que el sitio no ofrece en la vista pública consultada.

El sitio municipal enlaza además el Perfil del contratante y ofrece [Normas subsidiarias](https://fuensalida.com/index.php/areas-y-servicios/urbanismo-y-obras), pero no se identificó un tablero de edictos de archivo ni un feed actual verificable de modificaciones/expedientes de planeamiento a capturar como proyectos. El portal ofrece el documento de normas subsidiarias, que es planeamiento de referencia y no un feed de publicaciones. Por ello `proyectos.enabled=false`. El BOP de Toledo es un boletín provincial general y la contratación es un servicio separado; no son feeds municipales adicionales dentro de este alcance.

## Validación

`python -m unittest municipio.test_fuensalida` pasa dos pruebas: captura de anuncio no urbanístico con sección y fechas, y recorrido/deduplicación de una lista con dos páginas. La lectura viva obtuvo 30 anuncios sin truncamiento. No se configuran licencias ni calendario; `geocode.jitter_missing=false`. No se asignan coordenadas.
