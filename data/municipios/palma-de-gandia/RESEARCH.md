# Palma de Gandía: fuentes y captura

## Tablón municipal

La sede oficial del Ayuntamiento es Gestiona: <https://palmadegandia.sedelectronica.es/>. La lista pública del tablón está en <https://palmadegandia.sedelectronica.es/board/>. El manifest fija `anuncios.enabled: true` y esa URL; `municipio.anuncios_runner.update` usa el lector compartido `municipio.gestiona_board`, que conserva categoría y procedimiento y no aplica filtros temáticos.

### Lectura en directo

Captura realizada el **2026-12-06** con `municipio.anuncios_runner.update` y `manifest._output_dir` apuntando a `evidence/`:

- Resultado: `status=ok`, **3 anuncios**, **0** pulsaciones de «Més publicacions», `truncated=false`, estado `complete=true`.
- Páginas/listas: se leyó `https://palmadegandia.sedelectronica.es/board/`. La página presenta tres filas y no muestra el control «Més publicacions»; el lector llegó al final de la lista expuesta.
- Comprobaciones de navegación: `https://palmadegandia.sedelectronica.es/board/?page=2` devuelve la misma lista, no una segunda página. `https://palmadegandia.sedelectronica.es/board/archive/` devuelve HTTP 404. No se encontró un enlace a archivo histórico en la lista pública.
- La página de inicio `https://palmadegandia.sedelectronica.es/info.0` dio un bucle de redirección al acceso directo. Es una página de entrada con extractos del tablón, no una lista independiente; la URL directa del tablón sí fue accesible y se capturó completa. El portal público de transparencia (<https://palmadegandia.sedelectronica.es/transparency>) organiza documentación por materias, pero no ofrece un archivo alternativo de anuncios.

| Fecha de publicación | Título | Categoría publicada | Procedimiento publicado | Expediente | Descripción |
|---|---|---|---|---|---|
| 2026-10-08 | 3_Anunci exposició cens | Anuncis | Procediment Genèric | 848/2026 | Exposició pública del cens electoral |
| 2025-05-28 | Instancia pruebas selectivas | Ocupació pública | Procedimiento Genérico | 24/2025 | Solicitud de admisión a pruebas selectivas |
| 2025-01-23 | Listas definitivas 2025-2026 | Anuncis | Procedimiento Genérico | 47/2025 | LISTADO DEFINITIVO CANDIDATOS A JURADO 2025-2026 |

El tablón no publicó fecha de fin para esas filas. Los registros capturados tienen ID Gestiona derivado del host de sede y el UUID documental; el JSONL local está en `evidence/anuncios.jsonl` y su estado en `evidence/anuncios_state.json`. Todos quedan `clase: pendiente` para clasificación posterior.

La sede también enlaza el **perfil de contratante** y el **portal de transparencia**. El perfil es un servicio de contratación separado y no se incorpora al tablón; transparencia es documentación por obligaciones de publicidad activa, no un archivo oficial de anuncios. El BOP general de la Diputación de Valencia publica anuncios municipales, por ejemplo <https://bop.dival.es/bop/downloads?anuncioNumReg=2026%2F01898&lang=es>; no es un espejo dedicado al tablón de Palma y queda fuera de esta captura. Esa delimitación no se considera una omisión del tablón municipal.

## Planeamiento y proyectos

El Ayuntamiento no ofrece un feed municipal continuo y verificable de proyectos o expedientes de planeamiento. La Generalitat Valenciana mantiene el procedimiento oficial de inscripción en el Registro Autonómico de Instrumentos de Planeamiento Urbanístico (REPLA): <https://sede.gva.es/es/detall-tramit?id_proc=G20054>. También publica una capa de zonificación del planeamiento autonómico: <https://dadesobertes.gva.es/es/dataset/planeamiento-urbanistico-de-la-comunitat-valenciana-zonificacion-urbanistica>. Son fuentes para consultar instrumentos vigentes, no un feed municipal de nuevas propuestas o proyectos concretos que permita la salida normal de proyectos. Por ello `proyectos.enabled: false`; la captura de anuncios sigue incluyendo los avisos urbanísticos que aparezcan en el tablón. No se infieren geometrías ni fechas.

No se verificó un registro público y fiable de licencias concedidas (`licencias.enabled: false`). La programación queda desactivada y `geocode.jitter_missing` permanece en `false`.
