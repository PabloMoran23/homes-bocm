# Alfoz de Quintanadueñas: fuentes y captura

## Anuncios oficiales

- Tablón municipal Gestiona: <https://alfozdequintanaduenas.sedelectronica.es/board/>. Es la fuente de captura configurada en `anuncios.board_url`; la portada de la sede enlaza este mismo tablón. Se usa el lector común `municipio.gestiona_board.read_board`, que sigue todas las llamadas «Mostrar más» de Wicket y conserva categoría y procedimiento originales. No aplica filtros.
- Sede electrónica y transparencia: <https://alfozdequintanaduenas.sedelectronica.es/> y <https://alfozdequintanaduenas.sedelectronica.es/transparency/>. La ficha de transparencia de Personal revisada es un archivo de documentos de esa materia, no un archivo general del tablón. No se encontró una opción de archivo histórico en el tablón público.
- Web municipal: <https://www.xn--alfozdequintanadueas-l7b.es/>. Enlaza la sede municipal. Sus documentos de planeamiento son publicaciones documentales puntuales, no un tablón de anuncios distinto.
- La sede muestra publicaciones procedentes del BOP dentro del tablón municipal; esas filas sí se capturan por aparecer en él. El BOP general y servicios de contratación externos no son fuentes adicionales de este adaptador.

## Captura en vivo

Ejecutado `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`, usando el intérprete `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python`.

- Resultado: `status=ok`, 1 aviso, 0 clics de paginación, `truncated=false` y `complete=true`.
- Página de tablón consultada: una petición GET a `https://alfozdequintanaduenas.sedelectronica.es/board/`. La respuesta fue HTTP 200; el lector encontró una fila de aviso y no presentó control «Mostrar más».
- Comprobaciones de fuentes relacionadas: una carga de la portada municipal <https://www.xn--alfozdequintanadueas-l7b.es/> y una de la ficha de transparencia de Personal <https://alfozdequintanaduenas.sedelectronica.es/transparency/d6d49793-8633-454c-a849-b6538317620a/> (HTTP 200 en ambas). La ficha es `1. INSTITUCIONAL/1.7. PERSONAL` e incluye registros/documentos laborales por subcategoría; no es un archivo general de avisos. Una petición a `info.0` redirigió repetidamente y no se contó como página consultada con éxito.
- Evidencia local: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.
- Aviso devuelto: título `bopbur-2026-207-anuncio-202604611.pdf BOP 30-10-2026 JCYL RESOLUCIÓN TOMA POSESIÓN PROVISIONAL FINCAS CONCENTRACIÓN MARMELLAR`; fecha de publicación documentada `2026-10-30`; expediente `153/2021`; procedimiento original `Procedimiento Genérico`; categoría original `Anuncios`; descripción conservada. Identificador Gestiona estable `gestiona-15002ada10da24ca490e`; UUID `f2cfe4e0-a720-4e1d-80e4-9b3e22978fe9`; documento en <https://alfozdequintanaduenas.sedelectronica.es/preview-document/f2cfe4e0-a720-4e1d-80e4-9b3e22978fe9>. La fuente no mostró fecha fin.
- La captura está completa según el paginador actual del tablón. No acredita el histórico anterior a los avisos que el tablón mantenga publicados.

La portada `info.0` redirigió repetidamente en una consulta directa; no impidió la captura porque el tablón y la portada raíz de la sede respondieron de forma independiente. La consulta de transparencia se hizo solo para comprobar si ofrecía un archivo general de avisos; sus documentos por materia no se añadieron como si fueran anuncios.

## Planeamiento, licencias y horario

La web municipal publica documentación aislada, por ejemplo una modificación puntual de las NUM, y la Junta mantiene el Archivo de Planeamiento Urbanístico (<https://servicios.jcyl.es/PlanPublica/>). No se verificó un inventario municipal completo y vigente que se pueda sincronizar como feed de proyectos. Por ello `proyectos.enabled=false`; la cobertura de proyectos/planeamiento queda fuera de esta captura de anuncios. No se encontró un registro público fiable de licencias concedidas (`licencias.enabled=false`). No se configuró horario de actuaciones (`schedule.enabled=false`).

La modificación puntual localizada en la web municipal es un documento de planeamiento de 2015, no un feed: <https://www.xn--alfozdequintanadueas-l7b.es/sites/quintanaduenas/files/memoria_modificacion_puntual_num_alfoz_quintanaduenas.pdf>.

## Pruebas

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_alfoz_de_quintanaduenas` ejecutó 2 pruebas correctamente. Cubren un aviso de empleo (no urbanismo), conservación de categoría y el recorrido de más de una página con deduplicación.
