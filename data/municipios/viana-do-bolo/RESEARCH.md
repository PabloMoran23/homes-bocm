# Viana do Bolo — investigación de fuentes

## Tablón municipal

- Fuente oficial principal: [Taboleiro de anuncios de la sede electrónica](https://vianadobolo.sedelectronica.gal/board/). La sede usa esPublico Gestiona; se configuró el lector compartido (`anuncios.enabled: true`) con esa URL oficial.
- La portada de la sede ([info.0](https://vianadobolo.sedelectronica.gal/info.0)) muestra una selección reciente del mismo tablón. No es una lista independiente y sus entradas coinciden con la lista paginada, por lo que no se captura por separado.
- El portal municipal [vianadobolo.gal](https://www.vianadobolo.gal/) enlaza en publicaciones informativas al tablón de la sede para consultar bases. No se encontró allí un segundo índice oficial de anuncios ni un archivo municipal independiente.
- Se revisó la lista completa expuesta en `/board/`: una página inicial de 10 filas y una respuesta AJAX de «Máis publicacións» con 1 fila adicional. No se encontró un control o ruta de archivo/histórico. La sede solo permite confirmar el conjunto actualmente expuesto; no se afirma cobertura de publicaciones retiradas que no estén disponibles en un archivo público.
- No se incluye el BOP general de Ourense como fuente de captura, porque no es un espejo dedicado del tablón municipal. El propio BOP remite al tablón municipal para consultar documentos íntegros (por ejemplo, [anuncio BOP 350978](https://bop.depourense.es/portal/anuncio/350978)). El tablón oficial queda incluido y no se marca incompleto por omitir el flujo general del BOP.

## Captura de avisos

Captura en vivo solicitada mediante `municipio.anuncios_runner.update`, con `manifest._output_dir` establecido en `evidence/`, realizada el 2026-12-06. Resultado: `status=ok`, 11 filas, 1 clic AJAX, `truncated=false` y `complete=true`. Los ficheros `evidence/anuncios.jsonl` y `evidence/anuncios_state.json` conservan la salida del runner; `evidence/board-page-1.html` y `evidence/board-page-2.html` conservan las dos respuestas públicas leídas.

Los 11 avisos se conservaron sin filtro temático: 9 con categoría original «Anuncios», 1 «Emprego Público» y 1 «Axudas e Subvencións». Procedimientos originales: «Actividades ou Cursos» (6), «Procedemento Xenérico» (2), «Subvencións Solicitadas a Outra Administración» (2) y «Aprobación ou Modificación de Ordenanza Fiscal Reguladora» (1). Todos quedaron `clase: pendiente` para clasificación posterior.

La lista expuso título, expediente, procedimiento, categoría, descripción, fecha de publicación y enlace HTTPS de vista previa del documento. Las fechas publicadas incluidas fueron 2025-01-15, 2026-10-26, 2026-11-18, 2026-11-24, 2026-11-27, 2026-12-02 y 2026-12-04; el intervalo del conjunto fue 2025-01-15 a 2026-12-04. Las fechas de fin y enlaces de adjuntos separados no aparecían como campos de la lista. No se completaron por inferencia.

## Planeamiento y proyectos

- Se mantiene separado un registro de proyecto urbanístico basado en el [registro oficial de información pública urbanística de la Xunta](https://vivendaeinfraestruturas.xunta.gal/transparencia/procedementos-informacion-publica/urbanismo-territorio), que enumera el Plan Básico Municipal de Viana do Bolo, su [anuncio DOG de 2024-02-07](https://www.xunta.gal/dog/Publicados/2024/20240207/AnuncioG0691-240124-0001_gl.html) y la [documentación](https://descargas.xunta.es/69e71161-50a2-447e-9cb7-54514f1488f71718122050938). El adaptador genera un registro sin fecha genérica, geometría ni coordenadas.
- El [SIOTUGA de la Xunta](https://siotuga.xunta.gal/siotuga/urb?lang=gl_ES) identifica el código 32086 como «Plan Básico Autonómico» y «Sen planeamento xeral». Se conserva esto como contexto de estado, no como una fecha o geometría del expediente.
- `proyectos.enabled: true` mantiene el registro de planeamiento en el flujo normal. `licencias.enabled: false`, `schedule.enabled: false` y `geocode.jitter_missing: false` se mantienen según alcance.

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_viana_do_bolo` pasa 3 pruebas: conserva un aviso no urbanístico con sus metadatos de origen, recorre dos páginas simuladas del lector Gestiona y valida la extracción del registro urbanístico.
