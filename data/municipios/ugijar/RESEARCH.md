# Ugíjar — investigación de fuentes

## Captura de anuncios

- Fuente principal: [tablón oficial de la sede electrónica](https://ugijar.sedelectronica.es/board/), plataforma Gestiona. Capturado con el lector compartido `municipio.gestiona_board.read_board` el 2026-12-06.
- Fuente municipal enlazada y réplica dedicada: [G·TABLÓN TA de Ugíjar (Diputación de Granada)](https://moad.dipgra.es/moad/Gtablon_web-moad/index.htm?codOrganismo=TA182). La página municipal enlaza explícitamente a este tablón. Su interfaz pública devuelve una página JSF con búsqueda y tabla que se rellena con peticiones JavaScript/AJAX; la respuesta HTML inicial no expone registros ni una lista descargable. Se conserva como gap de cobertura y la captura marca `truncated: true`.
- La sede Gestiona también ofrece categorías del tablón en su listado completo y se capturaron sin filtro. Es el listado de anuncios, no un feed provincial general. El enlace general al [BOP de Granada](https://bop.dipgra.es/) se excluyó: es un boletín provincial independiente, no el tablón municipal.
- La página municipal [Tablón de anuncios](https://www.ugijar.es/ayuntamiento/tablon-de-anuncios-00001) redirige al G·TABLÓN. La sección de [Anuncios del sitio municipal](https://www.ugijar.es/participacion/anuncios/) contiene un anuncio público, pero es una página CMS separada y su captura indexa una convocatoria histórica. Se dejó fuera del feed oficial del tablón y no se trató como archivo exhaustivo. No se encontró una opción pública verificable de archivo histórico en la sede Gestiona.

### Resultado live (2026-12-06)

- URL consultada: `https://ugijar.sedelectronica.es/board/`.
- Páginas: una página inicial; 0 clics de paginación; lector indica fin del listado. Avisos expuestos: 2; ambos deduplicados por UUID de documento por el lector compartido.
- Metadatos de los dos: título `RESOLUCIÓN 2026-0435` y `RESOLUCIÓN 2026-0436`; expedientes `458/2026` y `537/2026`; procedimiento `Padrón Fiscal`; categoría original `Anuncios`; descripción `Aprobación de Padrón fiscal`; fecha de publicación documentada `2026-11-10`. No aparece fecha fin en las filas. Los IDs son estables `gestiona-<hash de sede y UUID>` y los enlaces son URLs oficiales absolutas de vista previa.
- Evidencia JSONL y estado: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`. Las dos capturas quedan como `pendiente` para clasificación posterior.
- Cobertura parcial global por el G·TABLÓN TA182 no extraíble como listado estático. El estado de la actualización marca truncado; los dos avisos Gestiona sí se leyeron completamente. No se atribuye al feed municipal la omisión de publicaciones del BOP general o de contratación independiente.

## Planeamiento y proyectos

- La página municipal [Plan de ordenación urbana](https://www.ugijar.es/ayuntamiento/plan-de-ordenacion-urbana/) presenta un fichero como `PLAN DE ORDENACIÓN URBANA DE UGIJAR (de Prueba)`, pero el enlace descarga `PLAN-DE-ORDENACION-URBANA-DE-AGRON.pdf`, que identifica a otro municipio. Esa página no constituye un feed fiable de instrumentos o expedientes de Ugíjar.
- No se verificó un inventario municipal o feed oficial alternativo de planeamiento publicable, por lo que `proyectos.enabled: false`. Se conserva la salida de proyectos normal del pipeline desactivada, sin inferir proyectos, fechas ni geometrías del documento dudoso.
- `licencias.enabled: false`, `schedule.enabled: false` y `geocode.jitter_missing: false`.
