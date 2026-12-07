# La Puerta de Segura: fuentes municipales

## Captura de anuncios

- Tablón oficial: [Sede electrónica municipal, tablón](https://lapuertadesegura.sedelectronica.es/board/).
- La sede está alojada en Gestiona (`lapuertadesegura.sedelectronica.es`); `anuncios.enabled: true` y `anuncios.board_url` apuntan a su tablero y el pipeline usa `municipio.gestiona_board`.
- Captura local realizada el `2026-12-06` con `municipio.anuncios_runner.update`; el lector informó `status=ok`, `rows=2`, `clicks=0`, `truncated=false` y `complete=true`. Los dos avisos se encontraron en la página inicial; no hubo páginas de «Mostrar más» en esta lectura.
- Avisos: `BANDO COBRANZA VADOS` (publicación `2026-11-19`, expediente `991/2026`, procedimiento `Padrón Fiscal`, categoría original `Bandos`) y `BANDO COBRANZA ABAC.` (publicación `2026-10-30`, expediente `353/2026`, procedimiento `Padrón Fiscal`, categoría original `Bandos`). Ambos incluyen URL oficial de documento y descripción. No se asignan fechas de fin porque la fuente no las aportó.
- Evidencia de la captura: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json` en el directorio de trabajo de esta tarea. Los registros están en estado `pendiente` para clasificación posterior.
- La portada oficial de la sede también presenta un apartado «Tablón de anuncios» con esos avisos. No se encontró un archivo histórico expuesto desde la navegación pública revisada. Por tanto, `complete=true` describe el tablón vigente leído, no un histórico de anuncios retirados.
- Fuentes de difusión relacionadas: [Bandomovil municipal](https://www.bandomovil.com/lapuertadesegura) y [BOP de Jaén](https://bop.dipujaen.es/). Bandomovil es un canal de comunicación municipal separado, no se verificó como réplica completa del tablón electrónico. El BOP es el boletín provincial general; queda fuera del alcance de captura del tablón municipal y no se usa para afirmar que el tablón está incompleto.

## Planeamiento y proyectos

- No se verificó un inventario municipal o feed público, actual y estructurado de proyectos/planeamiento. La portada de la sede incluye la categoría de trámites «Urbanismo y Vivienda», que no es un inventario de publicaciones de planeamiento; `proyectos.enabled` queda en `false`.
- Hay publicaciones urbanísticas municipales en el [BOP de Jaén](https://bop.dipujaen.es/), por ejemplo la aprobación inicial de una modificación del Sector 2 publicada el `2025-04-16`. Es un boletín provincial general y no constituye un feed municipal dedicado. No se mezclan esos edictos en la captura del tablón.
- No se capturan licencias ni calendario (`licencias.enabled: false`, `schedule.enabled: false`). No se suministran coordenadas ni jitter para datos ausentes.
