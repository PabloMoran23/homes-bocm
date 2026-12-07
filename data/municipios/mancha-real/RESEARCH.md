# Mancha Real: fuentes y captura municipal

## Tablón y cobertura

- Tablón oficial Gestiona: <https://manchareal.sedelectronica.es/board/>.
- Sede electrónica: <https://manchareal.sedelectronica.es/>. La portada enlaza el tablón y muestra el acceso a «Más publicaciones»; la lectura completa se realiza en el tablón, cuya paginación es Gestiona/Wicket.
- Portal municipal: <https://www.manchareal.es/>. Revisadas también la página de [Transparencia](https://www.manchareal.es/transparencia), [Reglamentos y ordenanzas](https://www.manchareal.es/reglamentos-y-ordenanzas), y [Licitaciones](https://www.manchareal.es/licitaciones). No se identificó en esas páginas un tablón municipal o archivo de edictos independiente que amplíe el listado Gestiona. Licitaciones es un servicio de contratación separado y no se suma a la captura.
- El [BOP de Jaén](https://bop.dipujaen.es/) es el boletín provincial general; queda fuera del alcance. Se menciona aquí para ubicar la fuente, no como una carencia del tablón municipal.

La captura de `2026-12-06` usó `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`. Recuperó **29 avisos**, en **3 páginas** (una inicial y dos peticiones «Mostrar más»), con `clicks: 2`, `truncated: false` y `complete: true`. No se observó un límite, página repetida ni fallo. La lista vigente es la fuente consultada; no se encontró un archivo histórico separado en el tablón.

Los 29 avisos tenían fecha de publicación documentada: del **2025-01-02** al **2026-12-04**. La lista conservó título, URL de previsualización, identificador UUID, expediente, descripción, categoría y procedimiento. Categorías originales: Anuncios (17), Ayudas y Subvenciones (9), Presupuesto (2), Órganos de gobierno (1). Todos quedaron con `clase: pendiente` para la clasificación posterior compartida. Las filas ofrecen un enlace de previsualización por anuncio; no muestran enlaces de adjuntos separados en el tablón.

La captura está guardada en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`; `evidence/board-page-1.html` conserva el HTML público de la página inicial. El JSONL mantiene las URL oficiales de documento y los metadatos de origen. Ejemplo no urbanístico comprobado: «EDICTO INICIO BAJA EN PADRON DE HABITANTES», categoría «Anuncios», procedimiento «Procedimiento Genérico», publicado el `2026-12-04`.

## Planeamiento y demás salidas

El portal de la Junta describe [SITUA/VITUA](https://www.juntadeandalucia.es/organismos/viviendajuventudyordenaciondelterritorio/areas/urbanismo/situa.html) como visor de instrumentos de ordenación general vigentes y señala que su contenido está en ampliación progresiva. La ficha de Mancha Real identifica NNSS, pero el recurso no ofrece un feed municipal de expedientes/proyectos publicados que permita generar la salida normal de proyectos con cobertura verificable. Por ello `proyectos.enabled: false`. Los anuncios de planeamiento que se publiquen en el tablón sí se capturan junto con todas las demás categorías.

No se ha verificado un registro público municipal de licencias; `licencias.enabled: false`. `schedule.enabled: false` y `geocode.jitter_missing: false`.
