# Sarria (27057) — investigación de fuentes

## Anuncios oficiales

- Fuente principal: [Taboleiro de anuncios de la Sede Electrónica de Sarria](https://sarria.sedelectronica.es/board/). La sede identifica el portal como esPublico Gestiona; se usa el lector común `municipio.gestiona_board` con `anuncios.enabled: true` y esa URL oficial.
- El portal municipal enlaza el mismo tablón desde [Goberno aberto](https://www.sarria.gal/gl/concello/goberno) y desde [Concello](https://www.sarria.gal/es/concello). No son tableros independientes.
- Lectura en vivo realizada el 2026-12-07: se visitó la portada `/board/` y se siguió la petición Wicket de «Mostrar máis» una vez. Se obtuvieron 18 anuncios; el resultado fue `truncated: false` (captura completa de los anuncios que el tablón expone en ese momento). Evidencia de captura en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.
- Metadatos de los 18 registros: título, URL de previsualización y UUID documental, fecha de publicación, expediente, categoría original, procedimiento original y descripción. Los 18 aportan esos campos; ninguno aporta fecha de fin. Las fechas publicadas observadas abarcan 2026-01-05 a 2026-12-05. Las categorías presentes fueron Emprego Público (10), Anuncios (5), Órganos de goberno (2) y Ordenanzas e regulamentos (1). Se conserva todo el contenido, sin filtro temático.
- La portada es un listado de anuncios vigentes y no expone en la navegación revisada un archivo histórico público. La sede ofrece además [Transparencia](https://sarria.sedelectronica.es/transparency), que contiene información/documentos de transparencia, no un archivo dedicado del tablón. No se halló un espejo municipal dedicado en la Deputación. El BOP Lugo general y la contratación independiente no se incorporan a esta captura; no son tablones municipales dedicados.

## Planeamiento / proyectos

- El Concello mantiene la página oficial [Normas subsidiarias de planeamento](https://www.sarria.gal/es/concello/admon/urbanismo/normas-subsidiarias-de-planeamento), con carpetas de normativa y planos. La carpeta [Normativa](https://www.sarria.gal/es/concello/admon/urbanismo/normas-subsidiarias-de-planeamento/normativa-1) expone PDFs públicos, incluida la normativa. El Concello también remite al portal autonómico [SIOTUGA](https://siotuga.xunta.gal/siotuga/documentos/urbanismo/SARRIA/); se verificó un PDF oficial de aprobación de una modificación puntual de las Normas Subsidiarias en [SIOTUGA](https://siotuga.xunta.gal/siotuga/documentos/urbanismo/SARRIA/documents/27834no001.pdf). La carpeta del directorio SIOTUGA devuelve HTTP 403 a lectura directa, pero los documentos directos y los PDFs municipales sí son accesibles. Esto aporta fuentes oficiales verificables para el instrumento; por ello `proyectos.enabled` permanece activo y el adapter produce un registro del instrumento, separado del tablón.
- SIOTUGA publica además documentación del [PXOM de Sarria](https://medioambiente.xunta.gal/en-curso), que figura en tramitación. La página municipal indica como planeamiento las Normas Subsidiarias; no se atribuyen al PXOM fechas de aprobación ni estado de vigencia. El registro no inventa fechas ni geometría.
- `licencias.enabled: false`: no se verificó un registro público fiable de licencias concedidas. `schedule.enabled: false`; no se configuró una agenda.

## Verificación

- `python -m unittest municipio.test_sarria`: 3 pruebas correctas. Cubren un aviso no urbanístico, recorrido de una segunda página del lector compartido y estabilidad del registro de planeamiento.
- Captura en vivo con `municipio.anuncios_runner.update` y `manifest._output_dir` dirigido a `evidence/`: `status=ok`, 18 filas, 1 clic, `truncated=false`.
