# Jaraíz de la Vera: fuentes y captura municipal

## Tablón municipal

- Tablón oficial Gestiona: <https://jaraizdelavera.sedelectronica.es/board/>.
- Inicio oficial, que enlaza el tablón y muestra avisos recientes: <https://jaraizdelavera.sedelectronica.es/info.0>.
- Portal de transparencia: <https://jaraizdelavera.sedelectronica.es/transparency>. Sus apartados (incluido «Archivo») son materias/documentación de transparencia; no exponen un archivo histórico del tablón distinto.
- La captura usa el lector común `municipio.gestiona_board.read_board`; no aplica filtros por fecha, categoría o palabras. Se conservan el título, la fecha de publicación documentada, expediente, procedimiento, categoría, descripción, URL del documento y su UUID.

Captura local verificada el 2026-12-07 mediante `municipio.anuncios_runner.update`, con `manifest._output_dir` apuntando a `evidence/`. El lector recorrió la página inicial y 12 continuaciones Wicket («Mostrar más»), para 13 páginas y 124 anuncios; `truncated=false` y `complete=true`. Los enlaces de continuación son temporales y ligados a la sesión, por lo que la página pública estable es la URL del tablón anterior. En las filas capturadas hay fechas de publicación entre 2025-01-15 y 2026-12-04. Todas incluyen título y URL Gestiona; están presentes categoría (incluida la categoría original genérica «Anuncios»), expediente, procedimiento y descripción cuando la fila los proporciona. Se preserva el estado de captura y el JSONL en `evidence/anuncios_state.json` y `evidence/anuncios.jsonl`.

El tablón de la sede es la lista pública de exposición. No se encontró un enlace a un archivo histórico diferenciado ni una segunda lista municipal de anuncios. Por tanto, la lectura es completa respecto de las 124 filas expuestas en la paginación del tablón en esa captura; no afirma recuperar publicaciones retiradas que la sede ya no expone. No se marca truncada. El perfil de contratante (<https://jaraizdelavera.sedelectronica.es/contractor-profile-list>) es un servicio separado y no se suma al tablón. El BOP general de Cáceres (<https://bop.dip-caceres.es/>) tampoco se trata como feed municipal; en sus anuncios locales suele remitir a la sede y no se verificó un archivo dedicado exclusivo de Jaraíz. Un anuncio individual ilustra esa remisión: <https://bop.dip-caceres.es/bop/services/anuncios/contenidoPdfIdAnuncio?csv=BOP-2026-2638>.

## Planeamiento / proyectos

- Fuente oficial fiable: ficha SITEX del PGM refundido vigente de Jaraíz: <https://sitex.juntaex.es/SITEX/ptofiguras/viewrefundido/354>.
- La ficha identifica el PGM vigente, las modificaciones tenidas en cuenta y enlaza normativa refundida, catálogo y planos. La salida normal de proyectos contiene un registro municipal con los documentos oficiales enlazados. La ficha muestra fecha de actualización 2026-09-16; se conserva como `fecha_actualizacion`, no como fecha de publicación.
- Se conserva además la ficha de seguimiento del planeamiento: <https://sitex.juntaex.es/SITEX/planeamiento?ptofigura=37056>. Incluye hitos de tramitación con sus fechas, entre ellos la aprobación definitiva en 2021. No se inventan fechas ni geometría de proyectos.
- No se capturan el BOP provincial general ni el perfil de contratación, que son feeds de distinto alcance.

## Cobertura y estado

La captura de avisos obtuvo 124 filas, 12 solicitudes de continuación, cero fallos de página y cero truncamiento. Categorías originales: Empleo Público 48; Anuncios 42; Presupuesto 17; Urbanismo 8; Órganos de gobierno 6; Ordenanzas y reglamentos 2; Ayudas y Subvenciones 1. La fecha más reciente fue 2026-12-04 y la más antigua 2025-01-15. El registro de SITEX produjo un proyecto municipal con sus enlaces de normativa, catálogo y planos. No se verificó un registro público fiable de licencias concedidas; licencias y agenda se mantienen desactivadas.
