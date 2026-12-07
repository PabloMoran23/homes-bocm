# Cox (03058): fuentes municipales

## Tablón oficial

- **Fuente capturada:** [Tablón de anuncios de la sede electrónica de Cox](https://cox.sedelectronica.es/board/).
- **Validación municipal:** [web oficial del Ayuntamiento de Cox](https://www.cox.es/), cuyo acceso al «Tablón de anuncios» enlaza a esa sede.
- **Plataforma:** Gestiona (`cox.sedelectronica.es`). La captura usa `municipio.gestiona_board.read_board`; el manifest fija `anuncios.enabled: true` y la URL oficial.
- **Ejecución en vivo:** 2026-12-07; estado `ok`, 12 avisos, 0 solicitudes «Mostrar más», `truncated: false`, `complete: true`. Se leyó la página pública del tablón una vez; el listado visible no expuso una página siguiente.
- **Campos disponibles:** los 12 avisos tienen título, URL de documento/preview, expediente, procedimiento, categoría, descripción y fecha explícita de publicación. No se expuso fecha de fin. Fechas de publicación y recuentos: 2026-12-03 (1), 2026-12-02 (2), 2026-12-01 (2), 2026-11-30 (1), 2026-11-26 (1), 2026-11-24 (1) y 2024-01-19 (4). Las categorías de origen son Empleo Público (1), Anuncios (5), Ordenanzas y reglamentos (1), Ayudas y Subvenciones (1) y Urbanismo (4). Se conservan categoría y procedimiento originales; todos entran como pendientes de clasificación.
- **Cobertura parcial:** la sede ofrece enlaces «Archivo» y «Urbanismo y Vivienda» en su menú, pero ambas páginas solicitan identificación electrónica y no son accesibles como fuentes públicas anónimas. Por tanto, la lectura completa se refiere al tablón público vigente, no a avisos históricos archivados tras autenticación. No se presentan esas páginas como capturadas.
- **Fuentes relacionadas fuera del alcance:** el [Boletín Oficial de la Provincia de Alicante](https://sede.diputacionalicante.es/) es un boletín general provincial, y el perfil de contratación es un servicio separado; no son tablones municipales ni archivos dedicados a Cox. La web municipal enlaza el tablón de la sede como publicación oficial vigente. Esos avisos pueden enlazar documentos del BOP, pero no se incorporó el flujo provincial general.

Los datos capturados y el estado reproducible están en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json` de esta ejecución.

## Planeamiento, licencias y otros feeds

El tablón incluye avisos de urbanismo y documentos de planeamiento; estos permanecen incluidos en la captura general de anuncios. No se verificó un registro público independiente, fiable y consultable de proyectos/planeamiento ni un registro de licencias concedidas. El acceso «Urbanismo y Vivienda» de la sede pide identificación. Por ello, `proyectos.enabled` y `licencias.enabled` están desactivados. La referencia a planeamiento vigente en el tablón no acredita un feed de expedientes de proyectos. `schedule.enabled` queda desactivado y `geocode.jitter_missing` en `false`.
