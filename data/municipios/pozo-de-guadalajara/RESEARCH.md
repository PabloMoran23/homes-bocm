# Investigación de fuentes: Pozo de Guadalajara

## Tablones oficiales

- **Sede electrónica municipal (Gestiona):** https://pozodeguadalajara.sedelectronica.es/board/ — leído con `municipio.gestiona_board.read_board` a través del adaptador. La lectura del 2026-12-06 devolvió 8 avisos activos, 0 clics de paginación, sin error.
- **Archivo de anuncios del Ayuntamiento:** https://pozodeguadalajara.com/tablon-de-anuncios/ — archivo oficial público con enlaces a cada aviso y sus documentos. Se visitaron las páginas 1–12 (`/page/2/` … `/page/12/`); la última no ofreció enlace siguiente. Lectura del 2026-12-06: 231 entradas, sin páginas fallidas ni bucles. La ruta Joomla antigua https://www.pozodeguadalajara.com/index.php/informacion/tablon redirige a este archivo y no constituye una fuente distinta.
- **Unión capturada:** 239 registros con IDs estables, 8 del tablón Gestiona y 231 del archivo municipal. No hubo coincidencias de título entre las dos listas en esta lectura. Estado del runner: `complete: true`, `truncated: false`.

## Campos publicados y cobertura

En el archivo municipal las 231 entradas presentan fecha de publicación explícita (ISO entre **2015-09-23** y **2026-10-09**); 207 tienen documento adjunto enlazado. La fecha se toma del elemento `<time datetime>` y no se infiere de los nombres de archivo. El listado público no expone campos separados de expediente, categoría, procedimiento o descripción.

La sede Gestiona aporta los datos estructurados del tablón activo: las 8 entradas capturadas tienen fecha de publicación explícita entre **2025-02-14** y **2026-12-02**; hay 8 títulos, expedientes, procedimientos, categorías y descripciones. La sede devuelve enlaces oficiales de vista previa de documentos. Se conservan las categorías y procedimientos originales. El pipeline marca todos los registros como `pendiente` para clasificación posterior.

La suma incluye 239 avisos: todos conservan título y URL oficial; 239 tienen fecha explícita; 207 tienen adjunto; 8 exponen categoría, procedimiento, expediente y descripción estructurados. No se asignan fechas de fin cuando no las publica la fuente.

## Planeamiento y otras fuentes

No se encontró un inventario oficial, feed o archivo municipal fiable que enumere sistemáticamente proyectos/expedientes de planeamiento: las páginas de servicios y noticias enlazan actuaciones puntuales, pero no ofrecen un registro de proyectos verificable. Por ello `proyectos.enabled: false`; la captura de anuncios sigue incluyendo avisos de urbanismo y de cualquier otro asunto.

Enlaces útiles para consulta: **Boletín Oficial de la Provincia de Guadalajara**, https://boletin.dguadalajara.es/boletin/ (boletín general provincial, fuera de esta captura municipal), y **perfil de contratante** enlazado desde https://pozodeguadalajara.sedelectronica.es/ (servicio independiente, fuera del tablón municipal). No se consideran fuentes de tablón o archivo dedicado del Ayuntamiento.

## Evidencia local

La captura de esta revisión se guardó en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`, mediante `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`. La salida tiene 239 filas y estado completo.
