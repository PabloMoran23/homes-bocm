# Castañeda (39019) — investigación de fuentes

## Fuentes de anuncios

- Tablón oficial de la sede electrónica Gestiona: <https://castaneda.sedelectronica.es/board/>. Se usa el lector compartido `municipio.gestiona_board.read_board`, que conserva categoría, procedimiento, expediente, descripción y fechas explícitas y sigue el botón «Mostrar más» con la sesión.
- Archivo municipal «Anuncios, Bandos y Edictos»: <https://aytocastaneda.com/category/bandos-y-edictos/>. Se recorre su paginación WordPress y se consultan las páginas de detalle para descripción y adjuntos.
- Archivo municipal «Empleo público»: <https://aytocastaneda.com/category/empleo-publico/>. También se recorren todas sus páginas y los detalles. Es una publicación municipal oficial adicional al tablón y se incluye sin filtrar por materia.

La portada municipal enlaza a «Anuncios, Bandos y Edictos», «Empleo público» y la sede. Las categorías anteriores son las secciones públicas específicas que expone el portal como archivos de anuncios. El BOC de Cantabria y la Plataforma de Contratación del Sector Público aparecen como enlaces de interés, pero son servicios generales separados, no espejos dedicados del tablón municipal, por lo que no se incorporan a esta captura. Enlaces útiles: [BOC Cantabria](https://boc.cantabria.es/) y [perfil de contratante](https://contrataciondelestado.es/).

## Planificación y otras salidas

La página municipal del [Plan General de Ordenación Urbana](https://aytocastaneda.com/ayuntamiento/plan-general-de-ordenacion-urbana/) publica documentos y planos del PGOU, no un feed fiable de expedientes/proyectos municipales con publicaciones individuales. Por ello `proyectos.enabled=false`. `licencias.enabled=false` y `schedule.enabled=false`; no se verificó un registro público fiable para esos datos. `geocode.jitter_missing=false`.

## Captura de evidencia (2026-12-05)

Ejecución en vivo mediante `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`. El resultado quedó en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

- Estado: 18 avisos, `complete: true`, sin páginas fallidas ni truncamiento informado.
- Tablón Gestiona: URL anterior, 1 página de listado; no había más páginas en esta lectura.
- Archivo de bandos: `https://aytocastaneda.com/category/bandos-y-edictos/` (1 página).
- Archivo de empleo: `https://aytocastaneda.com/category/empleo-publico/` y `https://aytocastaneda.com/category/empleo-publico/page/2/` (2 páginas).
- Unión deduplicada: 2 avisos de categoría `Anuncios` desde Gestiona, 2 del archivo `Anuncios, Bandos y Edictos` y 14 del archivo `Empleo público`. El campo `clicks: 3` de estado suma las 3 páginas de archivo junto con las cargas del tablón; no significa 3 cargas de Gestiona.
- Los 18 registros tienen título y URL HTTP(S) absoluta; 14 contienen fecha de publicación documentada y 4 no la mostraban en la ficha/listado. Las fechas capturadas van de `2023-11-02` a `2026-11-17`. Las fichas consultadas aportaron descripciones; 13 registros tienen al menos un adjunto. Los dos avisos Gestiona incluyen además expediente/procedimiento y sus fechas explícitas.
- Cobertura: lectura completa de las fuentes listadas durante la ejecución. Los avisos de empleo archivados por la web municipal forman parte del total aunque el tema sea empleo. No se incluyen noticias generales, documentos del PGOU que no sean anuncios, el BOC general ni contratación externa.

La fecha del segundo aviso Gestiona se conservó como `2026-01-21`, que es la fecha publicada en el tablón, aunque el título del documento haga referencia a `24.12.2025`; no se sustituyeron fechas de publicación por fechas inferidas del título.
