# Leitza: fuentes de publicaciones y cobertura

## Tablón municipal

- Fuente oficial: [Iragarki-taula de la sede electrónica de Leitza](https://leitza.egoitzaelektronikoa.eus/board/).
- La [web oficial municipal](https://www.leitza.eus/es/) enlaza la sede electrónica y presenta sus publicaciones web bajo «Noticias e información». Se usa esa página para confirmar la sede enlazada, no como sustituto del tablón: las noticias no se identifican como una gaceta ni como otro tablón municipal.
- Plataforma Gestiona de ePublico. El manifest configura `anuncios.enabled: true` y la URL oficial; la descarga la realiza `municipio.gestiona_board.read_board` a través del runner compartido. Se conserva todo el listado público sin filtrar por categoría, fecha ni asunto; las nuevas filas quedan pendientes de clasificación.
- La página pública consultada contiene un único listado de ocho filas. No muestra control «Mostrar más», paginación ni un enlace de archivo histórico. El lector finalizó con `clicks=0`, `truncated=false` y `complete=true`. En esta visita no se observó otra lista o espejo municipal dedicado. La lista muestra publicaciones en exposición y conserva una fila fechada en 2023; no se infiere que sea un archivo histórico completo.
- El certificado TLS de `leitza.egoitzaelektronikoa.eus` no se pudo validar con el almacén local de certificados. El acceso HTTPS público sí respondió con HTTP 200 al desactivar la validación TLS; `portal.config.insecure_ssl: true` permite al lector compartido usar esa misma conexión de solo lectura. El contenido y el host se conservaron como evidencia.

## Captura observada

Captura en `evidence/` mediante `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a ese directorio:

- Ocho avisos, ocho IDs estables Gestiona basados en la sede y el UUID del documento.
- Fechas de publicación expresas: 2026-12-01 (1), 2026-11-27 (4), 2026-11-26 (1), 2026-11-17 (1) y 2023-07-18 (1). No se devolvieron fechas de fin porque la fuente no las acredita en las celdas consultadas.
- Categorías originales: `Ordenantzak eta Araudiak` (4), `Iragarkiak` (3), `Gobernu-organoak` (1).
- Las ocho filas aportan título, URL de previsualización, expediente, procedimiento, categoría, descripción y fecha de publicación. La captura retiene esos campos tal como aparecen en la fuente; las descripciones y títulos originales están principalmente en euskera.
- Muestras de cobertura temática (sin filtro): ordenanzas fiscales y municipales; edicto de aprovechamiento de comunales; anuncio de recaudación ejecutiva; ayudas para la gestión forestal; delegación de competencia para celebrar matrimonios.
- Evidencia guardada: `evidence/leitza-board-first-page.html`, `evidence/leitza-official-homepage.html`, `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

## Fuentes relacionadas y límites de alcance

- [SIUN, Sistema de Información Urbanística de Navarra](https://siun.navarra.es/planeamientogeneral.aspx) y la [información urbanística del Gobierno de Navarra](https://www.navarra.es/es/territorio-paisaje-y-urbanismo/descargas) permiten consultar planeamiento aprobado y documentos técnicos. No se verificó un feed municipal fiable de proyectos actuales; por eso `proyectos.enabled: false`. Esta decisión no desactiva la captura de anuncios de urbanismo que se publiquen en el tablón.
- El [Boletín Oficial de Navarra](https://bon.navarra.es/es/boletines) es el boletín general de Navarra, no un espejo municipal dedicado. El [Sistema de Información de Contratos Públicos de Navarra](https://hacienda.navarra.es/sicpportal/) es una plataforma de contratación separada. No se combinan con el tablón ni se consideran feeds pendientes de la captura municipal; se incluyen aquí como enlaces útiles para búsquedas independientes.
- `licencias.enabled: false`: no se verificó un registro público y fiable de licencias concedidas. `schedule.enabled: false`; `geocode.jitter_missing: false`.
