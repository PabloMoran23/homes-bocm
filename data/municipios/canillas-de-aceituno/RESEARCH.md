# Canillas de Aceituno: fuentes y captura municipal

## Fuentes verificadas

- [Sede Electrónica municipal](https://canillasdeaceituno.sedelectronica.es/) identifica el tablón de anuncios en la portada.
- [Tablón de anuncios oficial](https://canillasdeaceituno.sedelectronica.es/board/) es un tablón Gestiona. Se consultó su lista completa mediante las solicitudes AJAX de «Mostrar más»; no se filtró por tema, categoría ni fecha.
- La sede enlaza un servicio llamado «Archivo», pero es un trámite del catálogo, no un archivo público de anuncios. No se encontró un histórico del tablón en la sede ni un espejo municipal dedicado en la Diputación. Por tanto, la captura cubre las publicaciones actualmente expuestas en el tablón y no acredita anuncios retirados o un histórico.
- Se localizaron publicaciones municipales en el [Boletín Oficial de la Provincia de Málaga](https://www.malaga.es/), pero el BOP provincial general es una fuente distinta y no se incluye en la captura municipal. El servicio de perfil de contratante también es independiente y no se ha tratado como tablón municipal.
- El [BOJA: anuncio del PDSU de Canillas de Aceituno](https://www.juntadeandalucia.es/boja/2009/6/50) documenta un instrumento urbanístico histórico, pero no es un feed municipal actualizado de planeamiento. No se encontró un inventario municipal o espejo dedicado verificable que funcione como feed actual; `proyectos.enabled` permanece en `false`.

## Captura en vivo

- Fecha de captura: `2026-12-06` (UTC).
- URL consultada: `https://canillasdeaceituno.sedelectronica.es/board/`.
- Lector: compartido `municipio.gestiona_board.read_board`; el lector terminó sin truncamiento.
- Páginas: página inicial y cuatro peticiones «Mostrar más» (5 páginas/listados visitados; 4 clics AJAX).
- Resultado: 43 anuncios, 43 identificadores Gestiona únicos; `complete: true`, `truncated: false`.
- Categorías originales: `Empleo Público` 17, `Anuncios` 14, `Ayudas y Subvenciones` 8, `Bandos` 4. Se conserva la categoría original sin selección temática.
- Fechas de publicación documentadas: 43/43; intervalo `2021-02-02` a `2026-12-04`. Fecha de fin documentada: 0/43.
- Metadatos de fuente presentes en los 43 avisos: título, expediente, procedimiento, categoría, descripción, fecha de publicación y URL absoluta al documento/previsualización. El listado no proporcionó enlaces separados de adjuntos ni fecha de fin.
- Entre los avisos capturados hay actas de selección de personal (no urbanismo), bandos, anuncios y ayudas; se conserva el conjunto completo.
- Evidencia local preservada por `municipio.anuncios_runner.update` en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

## Cobertura pendiente

La sede publica la lista vigente y el lector llegó al final que el propio tablón indicó; esto no permite recuperar anuncios ya retirados. No se identificó un archivo público oficial de anuncios para ampliar el histórico. El BOP general, el perfil de contratante independiente y los anuncios autonómicos relacionados no se suman porque no son el tablón municipal ni un espejo oficial dedicado del mismo.
