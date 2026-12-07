# Montizón — investigación de fuentes

## Anuncios oficiales

- Tablón municipal oficial: <https://montizon.sedelectronica.es/board/>. Es una sede Gestiona (`montizon.sedelectronica.es`); el manifest fija `anuncios.enabled: true` y esa URL para que `municipio.gestiona_board.read_board` lea sin filtros todos los avisos expuestos.
- Espejo/enlace municipal dedicado: la página oficial <https://montizon.es/> publica “Tablón de Edictos”, cuyo enlace conduce al mismo tablón de la sede. No se encontró un segundo archivo municipal autónomo.
- Se revisó la página completa del tablón. En esta captura mostraba siete registros y no mostraba botón ni enlace de paginación (“Más publicaciones”); el lector devolvió `clicks: 0`, `truncated: false`. La sede indica que la lista revisada es el tablón de anuncios, no un archivo histórico. No se observó en la página una ruta a anuncios archivados.
- Captura en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`, realizada por `municipio.anuncios_runner.update` con `manifest._output_dir` dirigido a `evidence/`. Se conservaron también las respuestas públicas consultadas en `evidence/montizon-board.html` y `evidence/montizon-municipal-home.html`.
- Resultado: 7 anuncios, todos con clasificación inicial `pendiente`. Metadatos de fuente conservados: ID Gestiona, título, URL pública de vista previa, expediente o valor literal “Mis Documentos”, procedimiento, categoría, descripción y fecha de publicación cuando figura en la tabla. Los siete incluyen fecha de publicación y no muestran fecha de fin. No se inventa una fecha de fin. La tabla no expone enlaces separados de adjuntos, solo el enlace público de vista previa de cada documento.
- Fechas de publicación observadas (ISO): 2026-11-04, 2026-10-19, 2026-10-05, 2026-07-18, 2026-07-17, 2026-04-16 y 2026-02-02.
- Los anuncios recuperados abarcan la información pública del proyecto modificado de la EDAR, subvención IMPULSA-T, empleo especial, PFEA, otras ayudas, una línea de ayudas de ASODECO y un convenio. Se incluyen sin filtrar por materia.
- El portal municipal ofrece además un enlace genérico al Perfil del Contratante. No se incorpora porque es un servicio de contratación separado, no el tablón ni un espejo dedicado de sus anuncios. El BOP de Jaén también contiene anuncios municipales, pero es el boletín provincial general y queda fuera de esta captura por alcance. Enlaces útiles: <https://bop.dipujaen.es/> y <https://montizon.sedelectronica.es/>.

## Planeamiento y otros feeds

- Se revisaron la web municipal <https://montizon.es/> y la sede <https://montizon.sedelectronica.es/> buscando una página o inventario municipal vigente de instrumentos y expedientes de planeamiento. La sede tiene la categoría de trámites “Urbanismo y Vivienda”, pero no se identificó un catálogo público de expedientes de planeamiento. La búsqueda de páginas municipales devuelve actas históricas que mencionan que el PGOU estaba en elaboración en 2013, no un inventario actual verificable.
- Por no disponer de un feed oficial vigente y estructurado, `proyectos.enabled: false`. No se reportan anuncios del tablón como un feed de planeamiento. Licencias y agenda se mantienen desactivadas; `geocode.jitter_missing` permanece en `false`.
- Cobertura de anuncios: captura completa de la lista expuesta por el tablón al momento de lectura. Esto no es un archivo histórico ni cubre el BOP provincial general o el servicio de contratación independiente.

## Verificación

- Pruebas deterministas: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_montizon` — 3 pruebas correctas. Incluyen un aviso no urbanístico y lectura de dos páginas simuladas sin red.
- Captura real: `municipio.anuncios_runner.update` — `status: ok`, 7 filas, 0 clics, `truncated: false`, `complete: true`. El tablón y la web municipal respondieron HTTP 200 al guardar evidencia.
