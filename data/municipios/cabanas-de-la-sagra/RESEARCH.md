# Cabañas de la Sagra — INE 45025

## Fuentes oficiales y alcance

- **Tablón municipal Gestiona:** https://cabanasdelasagra.sedelectronica.es/board/ — HTTP 200 on 2026-12-06. La sede enlaza desde su página de inicio el «Tablón de anuncios». La ruta de inicio consultada, https://cabanasdelasagra.sedelectronica.es/info.0, devolvió una redirección repetitiva con el cliente HTTP; la URL oficial directa del tablón sí fue accesible y se usa como `anuncios.board_url`.
- **Web municipal:** https://xn--cabaasdelasagra-1qb.es/ — HTTP 200 on 2026-12-06; la propia navegación enlaza la sede electrónica y las secciones Urbanismo y Ordenanzas. La página https://xn--cabaasdelasagra-1qb.es/urbanismo/ responde HTTP 200, pero no ofrece registros de proyectos, anuncios ni expedientes. https://xn--cabaasdelasagra-1qb.es/ordenanzas/ mantiene PDFs de normas municipales, no un listado de avisos o expedientes actuales, así que no se incorpora como tablón duplicado.
- **Sin archivo histórico expuesto en el tablón:** la página `/board/` no presenta enlace de archivo, filtros por fechas/categoría, control de paginación ni botón «Mostrar más». No apareció una segunda página o réplica municipal oficial en las rutas y enlaces públicos examinados. La sede anuncia cinco documentos en una sola página.
- **Fuera de alcance:** el Boletín Oficial de la Provincia de Toledo, https://bop.diputoledo.es/, es un boletín provincial general y no un archivo dedicado a Cabañas de la Sagra. La sede anuncia el acceso provincial como servicio, pero ese flujo no forma parte de esta captura. También se localizó el tablón regional de la JCCM, https://www.jccm.es/servicios/tablon-de-anuncios, que contiene avisos de la Delegación Provincial sobre actuaciones supramunicipales; no es una publicación municipal ni un espejo dedicado del tablón municipal. La plataforma independiente de contratación tampoco se considera parte del tablón.

## Captura de anuncios

Captura local en vivo el **2026-12-06**, mediante `municipio.anuncios_runner.update` con `manifest._output_dir` establecido en `evidence/`. El lector compartido Gestiona abrió el tablón, obtuvo **5 anuncios**, realizó **0 clics de paginación** y devolvió `truncated: false`; `anuncios_state.json` marca `complete: true`. No se aplicó ningún filtro por asunto, categoría o fecha. Todos los registros preservan la categoría original `Anuncios`, y preservan el procedimiento, expediente, descripción y URL de previsualización publicados en el HTML.

| Anuncio (título publicado) | Fecha de publicación | Expediente | Procedimiento |
| --- | --- | --- | --- |
| Anuncio de la convocatoria | 2026-12-05 | PLN/2026/6 | Convocatoria de El Pleno |
| ANUNCIO PADRON AGUA ALC DEP DMA 3T2026 | 2026-11-06 | 270/2026 | Liquidación |
| Información Pública de Tarifas.xsig | 2026-08-31 | Mis Documentos | Otros |
| FARMACIAS_2SEMESTRE-Calendario (2) | 2026-06-24 | 6/2026 | Órdenes y Partes de Servicio |
| LISTA DE CADIDATOS A JURADO | 2025-01-30 | 563/2024 | Recursos Administrativos |

La tabla del tablón no ofrece fecha de fin; se deja vacía. Los enlaces a documentos se conservan como URL oficial de previsualización `https://cabanasdelasagra.sedelectronica.es/preview-document/<UUID>`. Evidencia local guardada en `evidence/source-board.html`, `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

La respuesta 200 de `/board/` y la ausencia del control de más resultados hacen que esta lectura de la lista publicada sea completa según la propia página. La URL de inicio con redirección repetitiva se anota como limitación de navegación, pero no impide leer el tablón directo. No se afirma cobertura histórica de anuncios ya retirados: no se encontró archivo público en la sede.

## Planeamiento, licencias y estado

La web municipal tiene una página de Urbanismo sin registros de proyectos, anuncios ni expedientes; su sección de Ordenanzas es una biblioteca normativa. Las Normas Subsidiarias aprobadas en 1996 son citadas en un documento oficial estatal, pero no se verificó un feed oficial municipal de proyectos urbanísticos activos ni un archivo específico de instrumentos y sus fases. Una biblioteca normativa o una mención documental del planeamiento vigente no equivale a ese feed. Por ello `proyectos.enabled: false`; la captura normal de avisos sigue recogiendo cualquier aviso de planeamiento publicado en el tablón. `licencias.enabled: false` porque no se encontró un registro fiable y público de licencias concedidas. `schedule.enabled: false` y `geocode.jitter_missing: false`.

## Validación

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_cabanas_de_la_sagra`: 2 pruebas pasan.
- Captura en vivo por `municipio.anuncios_runner.update`: `status: ok`, 5 filas, 0 clics, `truncated: false`; las cinco filas están en estado pendiente de clasificación.
- La prueba sintética sigue una segunda respuesta Wicket y verifica que el lector recupere el aviso de una página adicional hasta el cierre del control de paginación.
