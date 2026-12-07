# Petra — fuentes municipales

## Anuncios

- Tablón oficial Gestiona: <https://ajpetra.sedelectronica.es/board/>. Enlace “Tauler d'anuncis” desde la página oficial municipal <https://ajpetra.net/ca>.
- La captura usa `municipio.gestiona_board.read_board`; la sede indica “Mostrant: Tots” y ofrece un listado conjunto. No aparece botón/paginador de «Mostrar más» en la respuesta revisada.
- En la captura local del 2026-12-06 se visitó una página del tablón, con 8 anuncios únicos, 0 clics/páginas adicionales y `truncated=false`. Fechas explícitas de publicación disponibles: 2026-06-13, 2026-07-25, 2026-11-10, 2026-11-21 (dos), 2026-12-01 y 2026-12-03 (dos). Cada registro incluye título, enlace oficial de vista previa, UUID de documento, expediente, procedimiento, categoría “Anuncis”, descripción y fecha publicada. No se asignan fechas de fin ausentes. La evidencia de la respuesta del tablón y los JSONL/state generados están en `evidence/`.
- El listado contiene avisos de actividad económica, normativa, NNSS/urbanismo y presupuesto: se conserva todo sin filtrar por materia.
- No se encontró un archivo histórico/paginador en el tablón público; la propia respuesta marca “Tots”. Las páginas “Documents Ajuntament” y su archivo histórico publican repositorios temáticos/documentación histórica (p. ej. reglamentos, actas y presupuestos), pero no se presentan como una copia del tablón completo. Se conservan como enlaces útiles, no se incorporan como avisos.
- El BOIB es el boletín autonómico general, no un archivo municipal dedicado; no se consulta como fuente separada. Los avisos del BOIB que Petra replica en su tablón sí quedan incluidos. La web muestra “Contractes públics”/perfil del contratante como servicio externo separado, fuera de esta captura.
- Enlaces útiles: <https://ajpetra.net/ca/noticies>, <https://ajpetra.net/ca/arxius-i-documents/documents-ajuntament>, <https://ajpetra.net/ca/arxius-i-documents/reglaments-i-ordenances>.

## Planeamiento / proyectos

- Fuente oficial verificada: inventario de Urbanisme <https://ajpetra.net/ca/urbanisme>. En la captura se visitó el inventario y 9 páginas de detalle (10 páginas HTML en total); la página mostraba 15 entradas sin paginador. Se conservaron 15 registros/enlaces y los PDF visibles en las páginas de detalle; 6 entradas enlazan directamente a ficheros oficiales y se conservan como enlace sin descargar. No se encontraron fechas explícitas en el inventario ni se inventan fecha, estado del expediente o geometrías. La respuesta del inventario está preservada en `evidence/urbanisme-inventory.html` y la salida JSONL en `evidence/proyectos.jsonl`.
- La sección enlaza documentos de varios años (incluidas modificaciones NNSS 1/2025 y PEP). No se afirma que cada documento sea un proyecto de obra programada. `proyectos.enabled=true` por la disponibilidad de este inventario oficial de planificación.

## Otras capacidades

- Licencias públicas: no se verificó un registro fiable, por tanto `licencias.enabled=false`.
- Horarios: no se configuró feed (`schedule.enabled=false`).
- Captura en vivo vacía/inaccesible: no; la lectura de la sede devolvió ocho anuncios.
