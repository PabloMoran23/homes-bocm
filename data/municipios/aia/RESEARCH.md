# Aia: fuentes y cobertura

## Anuncios municipales

Fuente primaria: [Tablón de anuncios del Ayuntamiento de Aia (castellano)](https://www.aia.eus/es/iragarki-taula). La página oficial se consultó el 2026-12-06. Es una página única, sin controles de paginación ni enlace a un archivo histórico. En la lectura local produjo **2 anuncios**, ambos con PDF oficial enlazado; el estado del runner fue `complete: true`, `truncated: false`, `clicks: 0`. Ninguno muestra fecha de publicación ni fecha límite en el índice, así que esos campos quedan vacíos. Los títulos y archivos se conservan literalmente; el procedimiento y el expediente no aparecen en el índice.

La [versión en euskera](https://www.aia.eus/eu/iragarki-taula) muestra los mismos dos avisos traducidos. Se comprobó y se trata como la versión lingüística del mismo tablón, no como una lista adicional: capturar ambas produciría dos filas para cada aviso y dos adjuntos alternativos. El tablón en castellano es la representación usada para los títulos de salida. Sus enlaces PDF actuales son:

- [Aprobación provisional de la Ordenanza Fiscal reguladora del Impuesto sobre estancias turísticas de Aia](https://www.aia.eus/documents/1653150/0/Egonaldi+Turistikoen+gaineko+zerga+Ordenantza+%281%29.pdf/62cf2247-d5a9-0aab-c7f7-73cc4dc288e2?t=1787037608658). El PDF no expone texto extraíble en sus primeras páginas.
- [Ordenanzas Municipales 2027 (Aprobación inicial)](https://www.aia.eus/documents/1653150/0/Udal+Ordenantzak+2027+%282%29.pdf/bfd9804d-640f-e06e-ea56-40f981fa9fed?t=1792046933754). El documento incluye el 2026-10-15 como fecha de publicación del boletín y el 2026-09-30 como fecha de sesión plenaria; no son fechas mostradas por el índice del tablón.

La captura de esta ejecución y los documentos fuente se guardaron en `evidence/`: `aia-tabon-oficial-es.html`, ambos PDF, `anuncios.jsonl` y `anuncios_state.json`. Los enlaces externos son públicos y devolvieron HTTP 200; ambos adjuntos respondieron como `application/pdf`.

## Fuentes oficiales relacionadas y límites

- La sede municipal alojada por Gipuzkoa enlazada desde el sitio municipal es [https://uzt.gipuzkoa.eus/WAS/AYTO/USCServicioCiudadanoVer15WEB/home.do?ayto=16&lista=1](https://uzt.gipuzkoa.eus/WAS/AYTO/USCServicioCiudadanoVer15WEB/home.do?ayto=16&lista=1). La respuesta pública carga la portada, pero presenta `ServletException ... No getter method for property subtituloen of bean bloque` y no expone tablón, anuncios ni archivo consultable. No se halló un listado público alternativo en ella.
- [Portal de transparencia y datos abiertos de Aia](https://aia.gipuzkoairekia.eus/es/) no ofrece un tablón de anuncios. El catálogo visible contiene conjuntos de datos, no avisos municipales.
- El [Boletín Oficial de Gipuzkoa](https://egoitza.gipuzkoa.eus/es/bog) es un boletín provincial general, no un archivo dedicado exclusivamente a Aia; no se usa como feed municipal independiente. Los PDF enlazados desde el tablón sí se conservan como adjuntos de esos anuncios.
- El [perfil de contratante municipal](https://www.aia.eus/es/perfil-del-contratante) es un servicio de contratación separado, no se incorpora al tablón. Es útil para consultar licitaciones y adjudicaciones.

No se encontró paginación ni archivo público en la página del tablón, por lo que la captura representa todos los avisos expuestos por esa página en la fecha de consulta. La sede electrónica presenta el error indicado, pero no se identificó allí una lista de anuncios distinta de la página municipal accesible.

## Proyectos, licencias y otras salidas

El tablón incluye avisos que pueden tratar sobre ordenanzas u otros asuntos, pero no es un inventario estable ni completo de expedientes de planeamiento. No se verificó un feed municipal fiable de proyectos o planeamiento; por eso `proyectos.enabled: false`. Las licencias y la agenda también quedan desactivadas. `geocode.jitter_missing` permanece en `false`.

## Validación

- `python -m unittest municipio.test_aia`: **2 pruebas OK**. Incluye un aviso no urbanístico, deduplicación y recorrido de una segunda página simulada.
- `municipio.anuncios_runner.update` con `manifest._output_dir = evidence/`: **2 filas**, captura completa, sin errores.
