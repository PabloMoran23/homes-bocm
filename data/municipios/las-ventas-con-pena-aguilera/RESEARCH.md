# Las Ventas con Peña Aguilera: fuentes municipales

Revisión de fuentes y captura en vivo: 2026-12-06.

## Avisos públicos

- Tablón oficial de la sede electrónica Gestiona: <https://ventasconpenaaguilera.sedelectronica.es/board/>. La lectura en vivo respondió correctamente y el lector compartido reconoció 18 avisos (0 clics de paginación; en la respuesta observada no había botón «Mostrar más»). Los registros del tablero incluían fechas explícitas entre 2011-05-25 y 2026-08-17, expediente, procedimiento, categoría y descripción cuando estaban publicados. Ejemplos no urbanísticos incluyen actas y bases del programa Emplea +, con procedimiento «Subvenciones Solicitadas a Otra Administración».
- Archivo municipal «Bandos»: <https://ventaspa.com/bandos/>. Se leyeron los 8 ficheros que la página expone directamente (categoría 77, identificadores 5506, 5505, 5292, 5295, 5294, 5293, 5181 y 5182). No ofrece controles visibles de paginación ni páginas de archivo enlazadas. Las fechas que aparecen allí están rotuladas «Fecha modificación», entre 2022-08-26 y 2022-11-11; se conservan como fecha de modificación, no como fecha de publicación. Los enlaces oficiales de descarga se guardan como adjuntos. Los registros de la sede y los ficheros se unen por ID estable sin filtrar por materia.
- El sitio municipal enlaza la sede electrónica y mantiene por separado páginas de bandos, plenos, empleo y actualidad. La página «Bandos» expone el archivo oficial recogido aquí. «Plenos» y las publicaciones de actualidad son páginas temáticas/noticiosas, no un tablón o boletín de edictos adicional verificado; no se trataron como un feed oficial de avisos. El tablón de la sede es la fuente operativa de avisos, sin filtros por categoría o fecha.
- Enlaces útiles fuera de este alcance: el BOP de Toledo general (<https://bop.diputoledo.es/>) y el Perfil del Contratante/Plataforma de Contratación son fuentes provinciales o de contratación independientes; no se incluyen como capturas municipales. Se podrán consultar para investigación de publicaciones concretas, pero no son un espejo dedicado del tablón.

## Planeamiento y otras capturas

- La web municipal enlaza una página del Plan de Ordenación Municipal: <https://ventaspa.com/plan-de-ordenacion-municipal-2/>. La evidencia disponible es una publicación informativa/documental y no un inventario actualizado y estructurado de expedientes urbanísticos. Por ello `proyectos.enabled: false`; la salida normal de proyectos no representa una fuente de planificación cubierta.
- `licencias.enabled: false`, `schedule.enabled: false` y `geocode.jitter_missing: false`. No se inferirán licencias, calendario ni coordenadas.

## Ejecución y cobertura

- Captura en vivo realizada con `municipio.anuncios_runner.update` y `manifest._output_dir` establecido en `evidence/`.
- Páginas recorridas: una página del tablón Gestiona y la página municipal de Bandos; no hubo página Wicket siguiente ni paginación de archivo publicada.
- Resultado: 26 registros deduplicados (18 del tablón y 8 del archivo), escritos en `evidence/anuncios.jsonl`; estado `complete: true`, sin páginas fallidas o límites alcanzados.
- La fecha de captura no se usa como fecha del aviso. Para el tablón, las fechas explícitas van de 2011-05-25 a 2026-08-17; para Bandos se conservan fechas de modificación entre 2022-08-26 y 2022-11-11. La sede da expediente, procedimiento, categoría y descripción para avisos recientes; las filas antiguas usan el procedimiento «TABLÓN DE ANUNCIOS» y categoría «Ordenanzas y reglamentos». Bandos muestra el nombre, fecha de modificación y enlace del fichero, sin fecha de publicación ni expediente.
- La cobertura refleja los listados oficiales visibles en la consulta. Si la página Bandos deja de responder, el adaptador conserva los avisos Gestiona y devuelve `truncated: true`.
