# Investigación de fuentes: Boltaña (22066)

## Anuncios

La captura une dos tablones oficiales, sin filtrar por categoría, asunto o fecha:

1. [Tablón de la Sede Electrónica de Boltaña](https://boltana.sedelectronica.es/board/), servido por Gestiona. Se usa `municipio.gestiona_board.read_board` desde el adaptador municipal. El 2026-12-06 la lista pública expuso 6 filas en una página; no apareció control «Mostrar más» ni otra página. La lectura fue completa (`truncated: false`).
2. [Tablón de anuncios del Ayuntamiento](https://www.xn--boltaa-0wa.es/tabl%C3%B3n-de-anuncios), archivo del portal municipal. El 2026-12-06 expuso 3 entradas y no mostró paginación. Se consultó la ficha pública de cada entrada, también en el dominio oficial. La unión deduplicada dio 9 avisos.

Los seis avisos Gestiona conservan título, URL de documento, UUID, expediente, procedimiento, categoría, descripción y fecha de publicación. Cinco llevan fecha `2026-12-02` y uno `2026-11-25`. Las categorías originales fueron Presupuesto (3), Anuncios (1) y Órganos de gobierno (2). Incluyen aprobaciones de modificaciones presupuestarias y dos convocatorias plenarias; la captura no excluye avisos de otros temas.

Las tres entradas del tablón del sitio municipal son «Renueva tu DNI» (`2022-03-15`), «Número de Whatsapp del Ayuntamiento para consultas» (`2021-02-12`) y «Horarios del Punto limpio» (`2019-09-27`). El portal no muestra categoría, procedimiento ni expediente para ellas. Se conservan la descripción y los adjuntos públicos cuando están enlazados: imagen para la primera entrada y archivo para la segunda.

Páginas adicionales revisadas:

- [Bandos](https://www.xn--boltaa-0wa.es/bandos): página oficial sin registros publicados en la visita del 2026-12-06.
- [Sesiones plenarias](https://www.xn--boltaa-0wa.es/sesiones-plenarias): la página informa «Por el momento no existen registros».
- [Documentación municipal](https://www.xn--boltaa-0wa.es/documentaci%C3%B3n): enlaza los Bandos, Sesiones plenarias, Planeamiento general y la sede. Las páginas de bandos y sesiones se revisaron; Planeamiento se trata en la sección siguiente.
- [Ayudas](https://www.xn--boltaa-0wa.es/ayudas), [Noticias](https://www.xn--boltaa-0wa.es/noticias), [Perfil del contratante](https://contrataciondelestado.es/wps/poc?uri=deeplink%3AperfilContratante&ubicacionOrganica=EHFVdbTrzTY%3D): enlaces útiles del Ayuntamiento. Ayudas y Noticias son páginas informativas, y el perfil lleva a un servicio de contratación separado; no son tablones o boletines municipales adicionales.
- [Boletín Oficial de la Provincia de Huesca](https://bop.dphuesca.es/) y [sede de la Comarca de Sobrarbe](https://sobrarbe.sedipualba.es/): enlaces oficiales útiles, pero no se verificó un archivo dedicado a publicaciones de Boltaña en ellos. El BOP general y el tablón de la Comarca no se incorporan como si fueran un tablón municipal.

## Planeamiento y proyectos

El Ayuntamiento enlaza su [PGOU](https://boltana.sedelectronica.es/transparency/823d4257-d78b-4730-abdd-9f0380ae7942/) desde [Documentación](https://www.xn--boltaa-0wa.es/documentaci%C3%B3n). El inventario oficial «7. URBANISMO, OBRAS PÚBLICAS Y MEDIO AMBIENTE / 7.1. PLANEAMIENTO URBANÍSTICO» es un feed verificable: se recorrieron 3 respuestas/páginas (una carga inicial y 2 pulsaciones AJAX) y se obtuvieron 21 títulos. Por ello `proyectos.enabled` está activado y el adaptador escribe `evidence/proyectos.jsonl` con 21 registros.

La lista no documenta fechas ni coordenadas. Sus filas muestran contadores de documentos y enlaces de expansión, pero la captura de proyectos conserva el inventario de títulos y no abre los expedientes individuales; por ello los registros llevan `publication_ready: false`, sin fechas inventadas ni geometría. Esta limitación de detalle no afecta a la captura de anuncios.

## Evidencia y validación

Captura en `evidence/`, realizada el 2026-12-06 mediante `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a esa carpeta:

- `anuncios.jsonl`: 9 avisos; todas las clases quedan `pendiente` para clasificación posterior.
- `anuncios_state.json`: `complete: true`, `truncated: false`, `rows: 9`.
- `proyectos.jsonl` y `proyectos_state.json`: 21 títulos; 3 páginas/respuestas, 2 pulsaciones AJAX, `complete: true`.
- `source_gestiona_board.html`, `source_municipal_archive.html`, `source_planning_inventory.html`, `source_bandos_page.html` y `source_plenary_page.html`: páginas HTML públicas consultadas.

Pruebas deterministas: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_boltana` (3 pruebas OK). Cubren una convocatoria plenaria no urbanística, metadatos/fechas y paginación AJAX del lector compartido.
