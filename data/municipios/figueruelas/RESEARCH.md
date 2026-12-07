# Figueruelas (50107) — fuentes y captura

Investigación realizada el 2026-12-06 mediante acceso público de solo lectura. El ámbito de anuncios es el tablón electrónico oficial del Ayuntamiento en su sede esPublico Gestiona:

- Tablón municipal: https://figueruelas.sedelectronica.es/board/
- Sede electrónica y portada que enlaza el tablón: https://figueruelas.sedelectronica.es/info.0
- Página municipal de Urbanismo revisada: https://www.figueruelas.es/index.php/areas/urbanismo/
- Web municipal: https://www.figueruelas.es/

La sede muestra los avisos municipales directamente en `/board/`. No aparece control «Mostrar más», paginador, ni enlace a archivo histórico en la página del tablón inspeccionada. El lector compartido Gestiona terminó normalmente: no se inventó una ruta `?page=N` (no pagina en Gestiona). Se consultó también la página de Urbanismo de la web municipal, que no publica un listado de expedientes o feed de planeamiento verificable. Por ello `proyectos.enabled=false`; cobertura de proyectos/planeamiento como flujo separado no está disponible. `licencias.enabled=false` porque tampoco se verificó un registro público completo de licencias. No se consultó el BOPZ general como feed de anuncios: es un boletín provincial fuera del alcance de este tablón municipal. La sede enlaza el Perfil de Contratante como servicio separado, que también queda fuera del alcance salvo que sus publicaciones aparezcan en el tablón municipal.

## Captura real

Se ejecutó `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`.

- Resultado: `status=ok`, 13 avisos, 0 clics AJAX, `truncated=false` y `complete=true`.
- Páginas del tablón visitadas por el lector: 1 (primera página); no había página siguiente expuesta. Además se guardó una copia de la misma página como evidencia. La página de Urbanismo se consultó y guardó por separado.
- Categorías originales: Empleo Público (1), Órganos de gobierno (3), Ordenanzas y reglamentos (2), Anuncios (3), Ayudas y Subvenciones (3), Presupuesto (1).
- Los 13 registros incluyen título, URL de previsualización, expediente cuando publicado, procedimiento, categoría, descripción y fecha de publicación; 13/13 muestran fecha. Rango explícito: 2023-07-12 a 2026-12-03. Las fechas se tomaron del tablón y se normalizaron a ISO; no se añadieron fechas de fin no expuestas.
- Ejemplo no urbanístico comprobado en la fuente: anuncio de convocatoria/ejercicio de empleo público, expediente 124/2026, fecha 2026-12-03.
- No se aplicaron filtros por materia, categoría ni fecha. Los nuevos registros quedan como `pendiente` para clasificación posterior.

Evidencias guardadas en `evidence/`: `figueruelas_board.html`, `figueruelas_urbanismo.html`, `anuncios.jsonl` y `anuncios_state.json`. La captura representa los anuncios que el tablón exponía en la visita; la fuente no presentó un archivo público independiente.
