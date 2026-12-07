# Vallbona d'Anoia: fuentes y cobertura

## Tablón municipal

- La sede electrónica municipal enlaza el **Tauler d'edictes i anuncis** al e-TAULER de AOC: <https://seu-e.cat/ca/web/vallbonadanoia/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis>.
- El espejo público enlazado es <https://tauler.seu-e.cat/inici?idEns=829220002>. La página presenta el tablero mediante una aplicación web; su API pública de consulta está en <https://tauler.seu-e.cat/api/edictes>.
- El tablero de transparencia municipal también destaca el mismo Tauler d'edictes. No se encontró otro tablero municipal o espejo dedicado. Las diferentes categorías de transparencia de la sede son índices de información, no tablones paralelos.
- El lector consulta todas las páginas sin parámetros de categoría, estado o fechas. La respuesta incluye tanto `ACTIU` como `HISTORIC`; la consulta complementaria del RSS solo expone una selección reciente y no se usa como archivo completo.
- Captura en vivo solicitada, 2026-12-06: 330 avisos, 330 IDs únicos, cuatro páginas (100 filas por página), tres transiciones de página y `truncated=false`. Incluye 11 avisos activos y 319 históricos. Fechas de publicación expresas en los 330 avisos, entre `2018-11-15` y `2026-11-13`; 328 tienen fecha final. La ficha y la evidencia electrónica oficial proporcionaron expediente y nombre de archivo para 330; se preservan además las URL públicas del aviso, la evidencia y sus documentos adjuntos. Se encontraron 24 valores distintos entre las clasificaciones originales (incluye materias, procedencia y tipo documental); se mantienen sin filtrar y sin reclasificar.
- El resultado completo de la captura y estado están en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`. No se detectaron páginas fallidas ni límites alcanzados.
- La sede ofrece el perfil del contratante como servicio separado. El BOPB es un boletín provincial general, no un archivo dedicado de edictos municipales; ambos quedan fuera de esta captura. Si un anuncio municipal cita el BOPB, su referencia documental continúa enlazada desde el propio aviso del e-TAULER.

## Planeamiento / proyectos

- La página municipal de transparencia enlaza el apartado de planeamiento a la Generalitat: <https://seu-e.cat/ca/web/vallbonadanoia/govern-obert-i-transparencia/accio-de-govern-i-normativa/urbanisme/planejament-urbanistic>.
- Fuente consultada: Registro de Planeamiento Urbanístico de Cataluña (RPUC), filtrado por código municipal `08292`: <https://planejamenturbanisme.territori.gencat.cat/RPUC-portal/rest/consulta/basica?municipi=08292&idioma=ca&firstRecord=0&rpp=1000&sortDirection=desc>. El registro devolvió 25 fichas con identificadores, municipio, instrumento, tema, referencia de expediente, vigencia y fecha cuando constan. El adaptador las mantiene en el flujo normal de proyectos, separado del tablón. No se inventan coordenadas; los registros llevan `publication_ready=false`.
- La página municipal también enlaza el Mapa Urbanístic de Catalunya para el municipio: <https://dtes.gencat.cat/muc-visor/AppJava/home.do?municipi=08292&set-locale=ca>. Se conserva como referencia cartográfica; no se transforma en anuncios ni se derivan geometrías en este adaptador.

## Otros datos

- No se verificó un registro público fiable de licencias concedidas; `licencias.enabled=false`.
- No se configura agenda municipal (`schedule.enabled=false`).
- El adaptador y los parsers se prueban sin red; ejecución: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_vallbona_d_anoia`.
