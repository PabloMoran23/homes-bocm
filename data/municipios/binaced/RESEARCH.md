# Binaced — INE 22060

## Fuentes oficiales de anuncios

- [Tablón electrónico Sedipualba](https://binaced.sedipualba.es/tablondeanuncios/default.aspx) — tablón actual, con filtros por área, enlaces a cada anuncio, RSS público y archivo de anuncios retirados en `?pub=false`. La captura recorre los anuncios activos, el RSS y los años/páginas del archivo que el propio tablón expone.
- [Tablón de anuncios del Ayuntamiento](https://www.binaced.es/tabl%C3%B3n-de-anuncios) — publicación municipal archivada en el portal web, con paginación «Siguiente» y páginas individuales.
- [Sede Gestiona legada](https://binaced.sedelectronica.es/board/) — HTTP 200 presenta “Sede Electrónica Inactiva”, sin anuncios recuperables. Se conserva la sede actual de Sedipualba como alternativa oficial verificada.

Se deduplican registros con la misma identidad documental. No se consultan el BOP de Huesca general ni el perfil independiente de contratación: no son tablones municipales ni archivos dedicados a Binaced. El sitio municipal enlaza el [archivo de planeamiento SIUa de Aragón](https://idearagon.aragon.es/archivoSIUa/index.jsp?CMUNIINE=22060&CARPETA=22060_Binaced), pero la URL redirige a una aplicación vacía/shell sin inventario público de documentos verificable; por ello `proyectos.enabled` permanece desactivado. Licencias y calendario también están desactivados.

## Captura y cobertura

Captura anónima en vivo ejecutada el 2026-12-06 mediante `municipio.anuncios_runner.update`, con `manifest._output_dir` dirigido a `/home/pablo/.local/state/homes-luna-municipios/jobs/binaced/1/workspace/evidence/`.

- Sedipualba lista 10 avisos vigentes; su RSS público repite esos mismos 10. La captura deduplicó ambas vistas.
- El archivo de retirados ofrece filtros de año de 2011 a 2026. Se aplicó la búsqueda para cada año y se recorrieron las dos páginas de 2026: 30 avisos en la primera y 2 en la segunda. Las búsquedas de 2011–2025 no devolvieron avisos archivados.
- El tablón del sitio municipal se recorrió en 3 páginas con 8, 9 y 1 entradas, siguiendo el enlace oficial «Siguiente».
- Resultado: 60 avisos únicos, 42 del tablón Sedipualba (10 vigentes y 32 retirados) y 18 del archivo web municipal. El estado local registra `complete: true`, `truncated: false` y 96 solicitudes de paginación/detalle contabilizadas (sin incluir las dos lecturas iniciales del tablón y RSS).
- Las 42 filas de Sedipualba contienen fecha de exposición inicial y final explícitas, código del anuncio y celdas de origen; las 18 entradas web contienen fecha publicada, título y descripción/categoría tal como aparecen en las tarjetas. Los enlaces de documentos visibles se conservaron. La lista no publica un campo por aviso para categoría o procedimiento; no se han inferido.
- El identificador se deriva de la identidad documental en cada fuente (ID Sedipualba o ID de contenido municipal), y mantiene prefijos de fuente para evitar colisiones. Las fechas se expresan como ISO sin usar el día de captura.

La sede Gestiona antigua responde con la página oficial «Sede Electrónica Inactiva»; no se intentó eludir el bloqueo. La sede actual de Sedipualba es la alternativa pública verificable y se leyó con HTTP 200 junto con el archivo y la réplica municipal. No se detectaron fallos ni límites en esas fuentes durante esta captura. Las solicitudes a BOPH general y a la plataforma independiente de contratación quedan fuera del alcance del tablón municipal.

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_binaced`: 3 pruebas pasaron. Cubren un aviso de empleo (no urbanismo), paginación del tablón municipal, fechas explícitas y adjuntos. La captura viva devolvió `status: ok`, 60 filas pendientes de clasificación y `truncated: false`; la clasificación editorial queda al proceso compartido.
