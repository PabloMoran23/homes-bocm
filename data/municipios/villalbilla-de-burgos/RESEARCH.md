# Villalbilla de Burgos: fuentes municipales

## Tablón oficial

- Sede electrónica municipal (portada y sección «Tablón de anuncios»): https://villalbilladeburgos.sedelectronica.es/info.0
- Tablón Gestiona completo: https://villalbilladeburgos.sedelectronica.es/board/
- La portada oficial enlaza la sección de Tablón de anuncios y muestra avisos recientes. El tablero `/board/` expone el listado paginado y enlaces de vista previa de los documentos. Se configuró el lector Gestiona compartido (`anuncios.enabled: true` y `anuncios.board_url`), que no filtra por tema.
- No se encontró en la sede una opción pública de archivo, búsqueda histórica o lista separada. El lector ha recorrido toda la lista que ofrece el tablero vigente. Por tanto, la captura es completa para los avisos expuestos actualmente, pero no acredita publicaciones retiradas del tablero ni un histórico que la sede no ofrece en esas páginas.
- La sede muestra como órgano municipal algunos avisos de entidades locales relacionadas (por ejemplo, Junta Administrativa de Villacienzo y Mancomunidad de Pueblos de la Vecindad de Burgos). Se conservan porque forman parte del listado oficial sin filtrar.

## Captura local

Captura en vivo mediante `municipio.anuncios_runner.update` el 2026-12-06. Resultado `status: ok`; 25 avisos, dos peticiones de «Más publicaciones» después de la página inicial (3 respuestas HTTP guardadas), `truncated: false`, `complete: true`. Todos los avisos tienen título, URL de documento, expediente, procedimiento, categoría, descripción y fecha de publicación documentados por la fuente; ninguno tiene fecha de fin. Las fechas publicadas cubren 2012-02-21 a 2026-12-03. Las categorías originales son «Anuncios» (16) y «Ordenanzas y reglamentos» (9). Las 25 filas quedan con `clase: pendiente` para clasificación posterior.

Evidencia preservada en `evidence/`: `anuncios.jsonl`, `anuncios_state.json`, `capture-summary.json`, la respuesta inicial `gestiona-response-1.html` y las dos respuestas de paginación `gestiona-response-2.xml` y `gestiona-response-3.xml`.

## Planeamiento y otras fuentes

- No se verificó un inventario municipal independiente y actualizable de planeamiento; por eso `proyectos.enabled: false`. Los avisos urbanísticos publicados en el tablón sí se capturan dentro de la lista general. El planeamiento vigente identificado en fuentes oficiales aparece como Normas Urbanísticas Municipales, pero no se halló un feed municipal para capturar expedientes y cambios de forma fiable.
- No se verificó un registro público municipal de licencias; `licencias.enabled: false`.
- No se halló otro tablón municipal o espejo dedicado alojado por la Diputación. La página provincial genérica de tablón y el BOP de Burgos no son espejos municipales dedicados y no se incorporan al conjunto de avisos. Enlaces útiles: https://registro.diputaciondeburgos.es/sta/CarpetaPublic/doEvent?APP_CODE=STA&PAGE_CODE=PTS_TABLON y https://bopbur.diputaciondeburgos.es/ . El boletín general de Castilla y León tampoco es una lista municipal; no se mezcla con la captura del tablón.

## Pruebas

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_villalbilla_de_burgos` — 1 prueba correcta. Comprueba paginación y conserva un aviso de empleo (no urbanismo), además de categoría, procedimiento, fecha ISO y enlace de documento.
