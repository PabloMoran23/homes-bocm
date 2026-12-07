# Calzada de Calatrava: fuentes y cobertura

## Tablón municipal

- Fuente oficial leída: [Tablón de anuncios de la sede electrónica](https://calzadadecalatrava.sedelectronica.es/board/).
- Página oficial de sede verificada: [Inicio y novedades del tablón](https://calzadadecalatrava.sedelectronica.es/info.0).
- La sede está alojada en Gestiona (`calzadadecalatrava.sedelectronica.es`); se activa el lector compartido con `anuncios.enabled: true` y URL explícita en el manifest.
- Captura en vivo realizada con `municipio.anuncios_runner.update` y `manifest._output_dir` apuntando a `evidence/`: `status=ok`, 6 anuncios, 0 clics de paginación, `truncated=false`, estado `complete=true`.
- La página actual mostró seis filas y no ofreció control «Mostrar más» ni una lista o archivo municipal separado. La portada de la sede muestra novedades recientes del tablón; no constituye un archivo histórico. Se captura el listado completo actualmente expuesto por el tablón, no anuncios retirados que ya no estén publicados.
- Datos disponibles en los seis registros: ID estable Gestiona y UUID del documento, título, URL de previsualización, expediente, procedimiento, categoría original, descripción y fecha de publicación. Las fechas explícitas abarcan del **2026-10-06** al **2026-12-04**. La fuente no proporcionó fecha de fin ni adjuntos directos en las filas consultadas; no se infieren.
- Cobertura de categorías sin filtros: avisos observados incluyen **Empleo Público**, **Anuncios** (edicto sobre parcela rústica) y **Bandos** (cobranza). Todos quedan como pendientes de clasificación por el pipeline.
- Evidencia local de la captura: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

## Otras fuentes oficiales revisadas

- La web municipal [calzadadecalatrava.es](https://www.calzadadecalatrava.es/) publica páginas y documentos municipales, pero no se verificó un segundo tablero oficial completo o archivo dedicado que agregue publicaciones con cobertura comparable al tablón de la sede.
- La sede enlaza servicios como el perfil del contratante. No se incorpora un servicio de contratación independiente ni el Boletín Oficial de la Provincia general: son canales separados y no se identificó un espejo dedicado del tablón municipal en ellos.
- La búsqueda del sitio municipal y sede por planeamiento/urbanismo solo encontró documentos y referencias históricas dispersas, no un inventario actual y fiable de proyectos o planeamiento municipal. Por eso `proyectos.enabled: false`. Las solicitudes de actuaciones urbanísticas son trámites y no prueban una fuente de publicaciones de proyectos. No se captura un feed de licencias (`licencias.enabled: false`).
- No se identificó un feed municipal de programación suficientemente verificado; `schedule.enabled: false`.

## Pruebas

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_calzada_de_calatrava` ejecuta tres pruebas: configuración del manifest, análisis de un anuncio no urbanístico con metadatos originales y paginación del lector Gestiona con páginas simuladas deterministas. Resultado: OK.
