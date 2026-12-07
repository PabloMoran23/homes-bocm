# La Villa de Don Fadrique — INE 45186

Revisión y captura en vivo: 5 de diciembre de 2026.

## Tablón y cobertura

El Ayuntamiento indica en su [tablón histórico](https://www.villadonfadrique.com/index.php/ayuntamiento/tablon-de-anuncios.html) y su [archivo de bandos](https://www.villadonfadrique.com/index.php/ayuntamiento/bandos.html) que, desde 2016, los anuncios actualizados se publican en la sede electrónica. La fuente vigente configurada es el [tablón oficial Gestiona](https://villadonfadrique.sedelectronica.es/board/). Se emplea `municipio.gestiona_board.read_board`, que conserva cookies de sesión y pulsa «Mostrar más»; no se filtra por tema, categoría ni fechas. La sede enlaza previsualizaciones oficiales por UUID. No se encontró una réplica municipal dedicada en la Diputación; el BOP de Toledo general y el perfil independiente de contratación quedan fuera de esta captura.

La lectura final en vivo de `municipio.anuncios_runner.update` escribió evidencia en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`: **25 anuncios**, dos llamadas «Mostrar más» (`clicks: 2`). Se visitó `https://villadonfadrique.sedelectronica.es/board/` y el lector siguió dos URLs Wicket temporales de continuación, conservando la sesión; estas URLs firmadas expiran y no son enlaces estables. El estado queda `complete: false` / `truncated: true` porque el archivo municipal anterior a 2016 también existe y no se fusiona con el tablón Gestiona actual.

En la captura final todos los registros exponen UUID/documento, expediente, título, procedimiento, categoría, descripción y fecha explícita de publicación. Los 25 tienen fecha de publicación; ninguno ofrece fecha de fin. Categorías observadas: Empleo Público (7), Bandos (11), Anuncios (5), Ordenanzas y reglamentos (2). La prueba de regresión incluye un bando no urbanístico y verifica que se sigue la segunda página. Los IDs Gestiona son estables y se derivan de host y UUID de documento.

El sitio conserva una página municipal histórica de tablón con páginas numeradas y un archivo de bandos con documentos antiguos; esos recursos anteceden a la sede vigente (el propio Ayuntamiento fija el cambio en 2016). Se documentan como archivo histórico útil, pero esta captura no replica sus documentos anteriores al cambio. No se afirma que la consulta actual de la sede contenga el histórico retirado. El lector compartido informó fin normal de la paginación actual; el adaptador marca `truncated: true` por la fuente histórica no integrada.

## Planeamiento y otros feeds

El Ayuntamiento publica en [POM y convenios](https://www.villadonfadrique.com/index.php/urbanismo-obras-publicas-y-medio-ambiente/pom-y-convenios.html) la documentación oficial de las Normas Subsidiarias (NNSS), y mantiene una página municipal de [modificaciones del POM y planes parciales](https://www.villadonfadrique.com/index.php/urbanismo-obras-publicas-y-medio-ambiente/modificaciones-del-pom-y-usos-del-suelo.html). El feed normal de proyectos queda habilitado con una ficha de planeamiento general acreditada por el Ayuntamiento y enlaces a los seis PDF de NNSS; no se inventan fecha ni geometría. No se ha identificado un registro público verificable de licencias concedidas, por lo que `licencias.enabled: false`. `schedule.enabled: false` y `geocode.jitter_missing: false`.

## Validación

Comando: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_la_villa_de_don_fadrique -v` — correcto. La prueba confirma un anuncio de Bandos y el recorrido de una segunda página. La captura en vivo mediante `anuncios_runner.update` devolvió `status: ok`, 25 filas y dos páginas adicionales del tablón; el estado parcial refleja el archivo histórico anterior a 2016. No se modificaron servicios externos.
