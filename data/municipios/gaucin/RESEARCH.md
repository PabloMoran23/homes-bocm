# Investigación de fuentes municipales — Gaucín

## Captura de anuncios

- Fuente principal: [Tablón de anuncios de la sede electrónica del Ayuntamiento de Gaucín](https://sede.malaga.es/gaucin/tablon-de-anuncios/). Es una página dedicada a Gaucín alojada en `sede.malaga.es` (Diputación de Málaga). El enlace «Ver» de cada fila ejecuta una llamada pública a `https://sede.malaga.es/gaucin/obtener_docs.php`.
- Captura en vivo: 1 página del tablón, 0 páginas siguientes, 4 anuncios y 0 duplicados; estado `complete: true`, sin truncamiento. La página examinada no contiene enlaces de paginación ni un índice/archive separado. El más antiguo de los cuatro avisos visibles lleva fecha 2025-01-01. Evidencia HTML de la página guardada en `evidence/gaucin-tablon-page-1.html`; filas procesadas en `evidence/anuncios.jsonl` y estado en `evidence/anuncios_state.json`.
- Metadatos de las filas: título, fecha, unidad tramitadora y descripción. El tablón no ofrece columnas de categoría, procedimiento ni expediente. Todos los anuncios se capturan sin filtro temático y el pipeline los marca `pendiente`.
- Avisos y fechas publicados en la captura (formato ISO):
  - 2026-12-01 — «EDICTO EXPOSICIÓN PÚBLICO PADRÓN 3 TR 2026 Y ANUNCIO DE COBRANZA».
  - 2026-11-18 — «CIFRAS ELECTORES CENSO ELECTORAL».
  - 2026-10-26 — «ANUNCIO APROBACIÓN INICIAL ORDENANZA PRECIO PÚBLICO PUNTO RECARGA VEHÍCULOS».
  - 2025-01-01 — «LISTA DEFINITIVA DE CANDIDATOS A JURADO 2025-2026».
- Se probaron las llamadas POST de lectura de documentos asociadas a los avisos. El endpoint respondió con HTML de «sesión expirada» en vez del JSON de adjuntos, tanto con formulario codificado como multipart; por tanto no se extrajeron nombres ni enlaces directos de archivos. El listado público de avisos sí se leyó completo. El botón de detalle es la única ruta de adjuntos observada en esa página.

## Otras fuentes oficiales revisadas

- [Inicio de la sede electrónica municipal](https://sede.malaga.es/gaucin/) enlaza expresamente el tablón anterior y la página de [Boletines oficiales](https://sede.malaga.es/gaucin/boletines-oficiales/).
- La página de boletines remite a boletines generales (incluido el [Boletín Oficial de la Provincia de Málaga](https://www.bopmalaga.es/), BOE y otros diarios oficiales). No es un boletín/archivo municipal dedicado, así que no se incorpora el flujo provincial general ni otros servicios de contratación separados.
- La página municipal enlaza el sitio [www.gaucin.es](https://www.gaucin.es/). En la consulta pública realizada respondió HTTP 202 sin cuerpo utilizable. No se encontró una lista alternativa de edictos o archivo municipal verificable. La sede electrónica municipal fue comprobada como alternativa oficial y su tablón sí devolvió anuncios.
- El tablón no expone un archivo histórico ni otras listas dentro de su página. No se identificó un espejo municipal oficial adicional.

## Planeamiento y otras salidas

No se encontró un inventario municipal público fiable de proyectos o instrumentos urbanísticos separado del tablón. Los avisos de planeamiento que el tablón publique quedan capturados por el feed general de anuncios; `proyectos.enabled` permanece desactivado porque eso no constituye un feed de proyectos verificable. No se habilitan licencias ni calendario. No se asignan coordenadas.
