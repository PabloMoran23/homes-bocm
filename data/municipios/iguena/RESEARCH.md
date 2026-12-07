# Igüeña: fuentes de publicaciones oficiales

## Cobertura verificada

- Tablón municipal oficial: [https://iguena.sedelectronica.es/board/](https://iguena.sedelectronica.es/board/). La sede identifica Igüeña como titular y el menú lleva al mismo tablón. Está implementado por Gestiona; el manifest fija `anuncios.enabled: true` y esa URL exacta. La clase del portal es `municipio.adapters.iguena:IguenaAyuntamientoAdapter`; la captura usa el lector compartido `municipio.gestiona_board.read_board`.
- Página pública de inicio/transparencia revisada: [https://iguena.sedelectronica.es/info.0](https://iguena.sedelectronica.es/info.0). Muestra una selección reciente y el enlace “Más publicaciones”; no es un segundo listado que deba sumarse al tablón completo.
- El tablón completo muestra “Mostrar más”, que el lector Gestiona sigue mediante AJAX con sesión. La captura local del 2026-12-06 recorrió la página inicial y 3 respuestas de paginación (4 páginas/listados en total), obtuvo 33 avisos únicos y `truncated: false` (`evidence/anuncios.jsonl`, `evidence/anuncios_state.json`). El listado terminó sin otra página y no produjo fallos.
- El rango documentado en las fechas de publicación capturadas es 2021-06-02 a 2026-12-04. Los 33 avisos tienen título, URL oficial de vista previa, fecha de publicación, expediente, procedimiento, categoría y descripción; no se publicaba fecha de fin en ninguno. Categorías originales: Anuncios (23), Bandos (4), Ayudas y Subvenciones (4) y Órganos de gobierno (2). Se conservaron todos sin filtrar por materia, incluidos bandos, ayudas, convocatorias y otros avisos. El detalle de cada documento ofrece “Descargar una copia”; el lector conserva el enlace público estable a la vista previa del documento.
- Se revisaron las superficies públicas de sede y el contenido del tablón en busca de un archivo histórico independiente. No se encontró una opción pública de archivo/expirados. La lectura completa refleja los avisos que el propio tablón expone actualmente; no equivale a un archivo histórico de todos los anuncios retirados.
- No se verificó un inventario o feed municipal fiable de planeamiento; por eso `proyectos.enabled: false`. Licencias y agenda también quedan deshabilitadas según el alcance. No se inventan coordenadas ni fechas.

## Fuentes relacionadas fuera de la captura

- La sede enlaza al [Boletín Oficial de la Provincia de León](https://bop.dipuleon.es/), al [BOCyL](https://bocyl.jcyl.es/) y a la [Plataforma de Contratación del Sector Público](https://contrataciondelestado.es/). Son fuentes generales provinciales/autonómicas o un servicio de contratación independiente, no un espejo dedicado del tablón de Igüeña; no se suman a esta captura.
- La sede de la Mancomunidad de Municipios del Bierzo Alto ([https://bierzoalto.sedelectronica.es/](https://bierzoalto.sedelectronica.es/)) aparece como enlace de interés, pero no se identificó allí un tablón municipal dedicado a Igüeña que replique sus avisos. No se trata como una fuente adicional.

## Validación

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_iguena`: 2 pruebas correctas. Incluye un aviso de empleo (no urbanismo) y recorre dos páginas simuladas del lector Gestiona.
- Captura en vivo mediante `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`: 33 filas, 3 clics, completa. El estado y las filas capturadas se conservan allí como evidencia local.
