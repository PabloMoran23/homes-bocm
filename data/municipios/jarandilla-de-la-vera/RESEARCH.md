# Jarandilla de la Vera — investigación de fuentes

Revisión y captura en vivo: **2026-12-06**.

## Anuncios oficiales

- Tablón municipal oficial, sede electrónica Gestiona: <https://jarandilladelavera.sedelectronica.es/board/>.
- Se usó `municipio.gestiona_board.read_board` mediante `anuncios_runner.update`. El tablón expuso una lista de anuncios en exposición con paginación Wicket «Mostrar más». Se visitó la página inicial y una respuesta AJAX de continuación; la segunda respuesta no ofreció más filas. La lectura terminó sin límite, bucle ni error (`complete: true`, `truncated: false`).
- Captura en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`: **11 anuncios**, **2 páginas/vistas**, **1 clic AJAX**, sin deduplicaciones necesarias. Se preservan IDs de documento Gestiona y URL de previsualización, título, expediente, procedimiento, categoría, descripción y fecha cuando aparecen en el tablón. Las 11 filas quedaron `pendiente` para clasificación posterior.
- Categorías originales: Anuncios (4), Órganos de gobierno (3), Empleo Público (2), Urbanismo (1) y Presupuesto (1). Esto confirma que la captura incluye materias no urbanísticas y no aplica filtro por categoría.
- Fechas de publicación disponibles (ISO): 2026-12-01 (2), 2026-11-20 (1), 2026-11-16 (2), 2026-10-19 (1), 2026-10-02 (1), 2026-09-23 (1) y 2023-07-14 (3). La fecha más antigua continúa expuesta en el tablón actual; no se infieren fechas para filas sin fecha.
- La navegación pública del tablón enlaza a este listado y a sus documentos. No se encontró un archivo histórico independiente ni otro listado municipal de anuncios expuesto. La portada `https://jarandilladelavera.sedelectronica.es/info.0` devolvió un bucle de redirección al comprobarla directamente; el tablón y todos sus registros capturados sí fueron accesibles en su URL oficial directa. No queda una carencia del listado accesible por ese fallo de portada.
- La sede enlaza también el Perfil de contratante (`https://jarandilladelavera.sedelectronica.es/contractor-profile-list`), servicio de contratación separado, fuera de esta captura. No se incorpora el BOP provincial general: es un boletín general, no un espejo o archivo dedicado exclusivamente al municipio. Como referencia legal útil, el BOP Cáceres es <https://bop.dip-caceres.es/>; sus publicaciones no se reportan como una omisión del tablón municipal.

## Planeamiento / salida normal de proyectos

- Feed oficial y público: Registro de Instrumentos de Planeamiento de SITEX, Junta de Extremadura: <https://sitex.juntaex.es/SITEX/ptofiguras/ripu>.
- El índice expone registros con municipio/ámbito, referencia, estado y fecha de depósito, y enlaces públicos a cada ficha. La lectura de investigación encontró **21 registros** cuyo ámbito incluye Jarandilla de la Vera: registros municipales y actuaciones territoriales compartidas. El adaptador conserva referencia, estado, fecha de depósito documentada y URL de ficha; no inventa coordenadas ni geometría.
- Ficha verificada como ejemplo: NNSS.M-033, <https://sitex.juntaex.es/SITEX/ptofiguras/viewsigcat/40447>. La ficha registra aprobación definitiva municipal el 2023-07-04 y publicación definitiva en DOE el 2024-06-24, además de enlaces de memoria y publicaciones oficiales.
- El manifest mantiene `proyectos.enabled: true`; esta salida de planeamiento es independiente del tablón de anuncios. El feed del registro refleja instrumentos depositados, no expedientes individuales de licencia.

## Configuración y límites

- `licencias.enabled: false`: no se verificó un registro público fiable de licencias.
- `schedule.enabled: false`: no se verificó una fuente municipal fiable de calendario de ejecución.
- No se afirma geometría espacial utilizable; las coordenadas quedan vacías.
- Pruebas deterministas: `python -m unittest municipio.test_jarandilla_de_la_vera` (3 pruebas, correctas), incluidos un anuncio no urbanístico, paginación y parseo del índice oficial de planeamiento.
