# Vegas del Condado: fuentes municipales

## Tablón y boletines municipales

- Tablón oficial, sede electrónica Gestiona: https://vegasdelcondado.sedelectronica.es/board/
- La página municipal de Tablón de Anuncios redirige a la misma sede: https://www.aytovegasdelcondado.es/ayuntamiento/tablon-de-anuncios/
- Página inicial de la sede, con el acceso y contexto del tablón: https://vegasdelcondado.sedelectronica.es/info.0
- Lectura con `municipio.gestiona_board.read_board`; la sede usa el lector compartido Gestiona. No se aplica filtro por tema, categoría o fecha. La sede puede paginar mediante «Mostrar más»; el lector recorre las páginas y conserva `truncated` si no puede demostrar que llegó al final.
- Captura local en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`: 3 avisos, 0 clics de paginación, `complete: true`, consulta realizada el 2026-12-06. Metadatos de la fuente: 3 fechas de publicación (2026-11-20, 2026-06-09 y 2026-03-06); no se publicaba fecha de fin; los tres conservan expediente, procedimiento, categoría `Anuncios`, descripción y enlace de vista del documento. Los avisos cubren selección de personal y subvenciones/ofertas de empleo. Capturas nuevas quedan `pendiente` para clasificación.
- La lectura es una instantánea del tablón público vigente. No se encontró una opción de archivo público en la sede; documentos ya retirados del tablero no son recuperables desde esta captura. La portada municipal y la URL de tablón identifican el mismo tablero, no dos fuentes separadas.
- El BOP general de León y el perfil de contratante son fuentes externas distintas, no tableros municipales ni archivos dedicados del tablero. No forman parte de esta captura. Pueden consultarse para contexto en https://bop.dipuleon.es/ y https://www.aytovegasdelcondado.es/perfil-del-contratante/.

## Planeamiento / salida de proyectos

- Fuente municipal: Normativa Urbanística, https://www.aytovegasdelcondado.es/ayuntamiento/normas-urbanisticas/ (HTTP 200 verificado el 2026-12-06).
- La página expone tres documentos concretos capturados como proyectos: Normas Subsidiarias (enlace PDF municipal), Modificación Puntual Nº 6 de las Normas Urbanísticas y Aprobación Inicial del Plan Especial de Regularización del Área SRAI-1 (estos dos enlazan al portal oficial de la Diputación de León). El adaptador solo genera elementos para esos enlaces identificados; no inventa fechas ni coordenadas.
- La misma página ofrece el Archivo de Planeamiento vigente de Castilla y León: http://servicios.jcyl.es/PlanPublica/searchVPubDocMuniPlau.do?bInfoPublica=N&provincia=24&municipio=201 y el índice de Planeamiento en Información Pública: http://servicios.jcyl.es/PlanPublica/searchVPubDocMuniPlai.do?bInfoPublica=S&provincia=24&municipio=201. Son páginas oficiales municipales dedicadas al municipio; ambas conexiones directas fallaron con `Connection reset by peer` el 2026-12-06. La página municipal que las enlaza sí fue accesible y ofrece los documentos locales arriba indicados. Se consideran fuentes auxiliares sin extracción completa verificada.
- El portal oficial del MIVAU identifica para el código INE 24201 las Normas Subsidiarias, año 2000: https://cdn.mivau.gob.es/portal-web-mivau/urbanismo-suelo/planeamiento-urbanistico/Castilla%20y%20Le%C3%B3n.pdf#page=23. Es una referencia de planeamiento general, no un registro de actuaciones ni una fuente de geometría.
- Cobertura de proyectos: documentos de planeamiento publicados en la página municipal; sin datos espaciales ni feed de ejecución de obras verificado. Licencias y calendario de ejecución desactivados.

## Pruebas

Ejecutado con `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_vegas_del_condado`: 3 tests, OK. Incluye anuncios no urbanísticos, paginación y metadatos/fechas documentados. Captura en vivo mediante `municipio.anuncios_runner.update` con `manifest._output_dir` en `evidence/`: estado `ok`, 3 registros y sin truncamiento.
