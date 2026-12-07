# Calera y Chozas (45028)

## Fuentes de anuncios

- Tablón oficial de la sede electrónica (Gestiona): <https://caleraychozas.sedelectronica.es/board/>. La portada enlaza el tablón y en la lectura comprobada expuso 2 avisos. El tablón no mostró más páginas ni un archivo histórico público.
- Archivo municipal oficial «Avisos»: <https://caleraychozas.com/actualidad/avisos-calera-y-chozas/>. Es un archivo paginado de entradas municipales, con categorías originales visibles (incluye Anuncios, Empleo, Ayudas y Subvenciones y Perfil del contratante). Se recorrieron las 7 páginas: 16 entradas en cada una de las páginas 1–6 y 13 en la página 7 (109 entradas). La página 7 no ofreció una página siguiente. Se visitaron las 109 entradas individuales para capturar su descripción completa y los adjuntos enlazados.
- La captura combina el tablón Gestiona mediante `municipio.gestiona_board.read_board` y el archivo oficial municipal. Se deduplicó una entrada coincidente por título y fecha. Unión resultante: 110 avisos, con IDs estables; todos conservan `clase: pendiente`. El estado local quedó `complete: true`, sin páginas fallidas, límites ni ciclos. Todas las 110 filas tienen fecha publicada explícitamente por la fuente; el intervalo documentado es 2019-05-28–2026-09-21. Las dos filas del tablón conservan además expediente, procedimiento y categoría originales. Las entradas web conservan categoría, descripción y URLs de adjuntos cuando la página individual los ofrecía: 74 registros con 128 enlaces de adjuntos.
- La cobertura histórica del archivo web comienza en la entrada más antigua expuesta (2019-05-28). No se encontró un archivo anterior dentro de las páginas públicas del tablón o de «Avisos». El tablón Gestiona no expone un histórico aparte.

## Captura y evidencia

La captura en vivo se ejecutó con el lector local solicitado, `municipio.anuncios_runner.update`, con `_output_dir` apuntando a `evidence/`. Resultado: 110 filas, 6 avances de paginación del archivo web, `truncated: false`. Las 6 páginas de avance llevan de la página 1 a la 7 del archivo municipal; además se visitaron 109 páginas de entrada para descripción y adjuntos. La lectura del tablón tuvo una página y 0 avances.

La evidencia guardada en `evidence/` incluye `sede-home.html`, `board.html`, `avisos-page-1.html` … `avisos-page-7.html`, `urbanismo.html`, `anuncios.jsonl`, `anuncios_state.json` y `proyectos.jsonl`. El estado de anuncios conserva la fecha de captura y el número de filas.

## Planeamiento y proyectos

- Inventario municipal oficial de Normas Subsidiarias y planeamiento: <https://caleraychozas.com/urbanismo-calera-y-chozas-normas-subsidiarias.htm>.
- La página enlazó 55 documentos PDF urbanísticos, entre ellos las Normas Subsidiarias y modificaciones puntuales. El adaptador conserva sus títulos y enlaces como inventario de planeamiento; la página no documenta fechas para estos enlaces ni publica geometrías. Por eso los registros llevan `publication_ready: false` y `geometry_status: unavailable`. No se infieren fechas, geometrías ni proyectos de obra en curso.
- No se verificó un registro público fiable de licencias concedidas ni una programación municipal de proyectos; `licencias.enabled` y `schedule.enabled` están desactivados. `proyectos.enabled` permanece activo para mantener el inventario oficial de planeamiento.

## Límites de alcance

El Boletín Oficial de la Provincia de Toledo es provincial y no se encontró un archivo de números dedicado exclusivamente a Calera y Chozas; queda fuera del alcance de este tablón municipal. El perfil de contratante separado también es otra plataforma, pero las entradas municipales que aparecen en la categoría «Perfil del contratante» del archivo «Avisos» sí se capturan. No se encontró otra réplica municipal del tablón alojada por una diputación.

## Evidencia reproducible

Las pruebas deterministas (`python -m unittest municipio.test_calera_y_chozas`) cubren una entrada no urbanística, el avance de páginas del lector Gestiona y la paginación del archivo municipal. Se ejecutaron con `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python`; las 4 pruebas pasaron.
