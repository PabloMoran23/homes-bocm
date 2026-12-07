# Trescasas (INE 40207)

## Fuentes oficiales revisadas

- Tablón electrónico municipal (Gestiona): <https://aytotrescasas.sedelectronica.es/board/>. Es el tablón oficial enlazado desde la [sede electrónica](https://aytotrescasas.sedelectronica.es/info.0) y citado en publicaciones municipales del [BOP de Segovia](https://www.dipsegovia.es/bop). El lector compartido Gestiona recupera todas las filas visibles y sigue «Mostrar más» mientras el sitio lo ofrezca; no filtra por tema, categoría ni fecha.
- Planeamiento: [Normativa urbanística municipal](https://www.aytotrescasas.es/organos-administrativos/secretaria/normativa-urbanistica/). El Ayuntamiento ofrece los documentos de las Normas Urbanísticas Municipales, materiales de información pública y planos. La página cargó y se extrajeron 28 enlaces PDF municipales únicos para el feed normal de proyectos. No se asignaron fechas, expedientes ni coordenadas que el índice no publica; los elementos se mantienen como inventario documental (`publication_ready: false`, geometría no disponible).
- Página municipal de [Información Pública](https://www.aytotrescasas.es/organos-administrativos/informacion-publica/): consultada como índice complementario. Muestra tres descargas (padrón de agua/RSU/alcantarillado, ordenanza de limpieza de terrenos y solares y ordenanza del cementerio) y dirige también a la sede electrónica. No es un segundo tablón paginado ni una hemeroteca de anuncios; se deja como enlace de contexto para no duplicar avisos fuera del tablón.
- La portada municipal ofrece un archivo mensual llamado [Histórico de publicaciones](https://www.aytotrescasas.es/), con enlaces mensuales desde julio de 2018. Es el archivo editorial general del sitio (noticias municipales y actividades), separado del tablón legal de la sede; no se identificó como tablón, boletín oficial municipal ni espejo dedicado de sus edictos. Se deja como enlace útil y no se confunde con un archivo histórico del tablón.
- El [BOP de Segovia](https://www.dipsegovia.es/bop) es un boletín provincial general y la plataforma de contratación es un servicio separado; no se ingieren. Las publicaciones municipales que el propio tablón enlace sí forman parte de la captura del tablón.

## Captura de anuncios

Captura local solicitada ejecutada el 2026-12-06 mediante `municipio.anuncios_runner.update`, con `manifest._output_dir` apuntando a `evidence/`:

- URL consultada: <https://aytotrescasas.sedelectronica.es/board/>.
- Páginas: una página inicial; cero llamadas «Mostrar más». No apareció una opción pública de archivo/histórico dentro del tablón.
- Resultado: 1 anuncio; `complete: true`, `truncated: false`. La página no presentó paginador ni error de lectura. El parser compartido está probado con dos páginas deterministas porque el lector Gestiona pagina dinámicamente cuando hay más filas.
- Aviso capturado: “Anuncio en el Boletín Oficial de la Provincia de aprobación inicial”; URL documental <https://aytotrescasas.sedelectronica.es/preview-document/bcfb35e4-d286-408e-b56f-79ecb423f779>. Fecha de publicación explícita: `2026-11-03`. Expediente `381/2026`; procedimiento `Disposiciones Normativas`; categoría `Anuncios`; descripción `ANUNCIO APROBACION INICIAL ORDENANZA FISCAL`. Quedó en `pendiente` para clasificación posterior.
- Evidencia local: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

## Cobertura y limitaciones

El tablón devuelve su lista pública vigente; no se encontró archivo histórico ofrecido desde ese tablón y la lectura no recupera publicaciones retiradas. Se capturaron todas las filas expuestas en la respuesta actual, sin filtros. La página municipal de Información Pública se conserva como enlace útil, pero no se identificó como un espejo del tablón o como gaceta municipal independiente. La captura es de solo lectura y no consultó fuentes privadas o autenticadas.

El feed de proyectos representa documentos municipales de planeamiento disponibles en el índice oficial, no un registro de expedientes de obras ni una capa geográfica. Las fechas no publicadas se dejan vacías. Licencias y calendario de publicaciones quedan desactivados por falta de una fuente fiable verificada. `geocode.jitter_missing` queda en `false`.
