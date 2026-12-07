# Sant Andreu de Llavaneres — investigación del adaptador

INE `08197`; provincia Barcelona; comunidad autónoma Catalunya. Captura en vivo realizada el 2026-12-07 mediante `municipio.anuncios_runner.update`, con `_output_dir` en `evidence/`.

## Anuncios oficiales

El Ayuntamiento enlaza su **Tauler d'edictes i anuncis** desde la sede municipal al e-TAULER de AOC: <https://tauler.seu-e.cat/inici?idEns=819760009>. La lista pública usa la API JSON oficial <https://tauler.seu-e.cat/api/edictes> y publica el identificador de entidad `819760009`. Se leyó la lista completa, ordenada por publicación, sin filtrar categoría, materia, estado o fecha: 2.789 registros en 14 páginas (200 por página y 189 en la última). Todos exponen una fecha de publicación, entre `2017-06-01` y `2026-12-04`; 67 incluyen fecha de retirada (`2019-01-01` a `2026-11-09`). Se conservaron título, descripción, ID oficial, enlace de detalle y todas las clasificaciones/categorías originales que entrega la lista. Hay registros de empleo, urbanismo, presupuesto, contratos, subvenciones, órganos municipales, normas y otras materias.

También se leyó el archivo municipal **Publicacions oficials**, expuesto en una sola página: <https://ajllavaneres.cat/fitxes.php?format=fitxes&id=47>. Contiene 1.674 fichas con enlace individual y, cuando existe, subtítulo descriptivo. La ficha no da una fecha común de publicación; esas fechas quedan vacías, aunque algunos títulos puedan mencionar fechas. Se hizo la unión por ID estable de fuente y se consolidaron 11 coincidencias de título único entre AOC y el archivo; se conservaron títulos repetidos cuando no se podía probar que fueran la misma publicación. Total capturado: **4.452 registros** (2.789 e-TAULER, 1.663 fichas archivadas tras las coincidencias), todos con IDs únicos. El pipeline marca los registros `pendiente` para clasificación.

El detalle de cada edicto AOC se enlaza directamente mediante `/detall?idEns=819760009&idEdicte=…`; los documentos y referencias que el detalle ofrezca permanecen accesibles desde ese enlace. La lectura no abre los 2.789 detalles, por lo que no indexa individualmente sus adjuntos/referencias. La lista de edictos y el archivo de fichas sí se leyeron completos; el estado del runner es `complete: true`, sin páginas fallidas ni límite alcanzado.

La ficha de transparencia identifica el apartado como tablón de edictos y anuncios y enlaza el mismo e-TAULER: <https://seu-e.cat/ca/web/santandreudellavaneres/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis>. No se añade el BOP de Barcelona general ni un servicio de contratación separado: no son el tablón municipal ni un archivo dedicado del Ayuntamiento. Los anuncios de contratación ya presentes en el tablón se conservan.

## Planeamiento / proyectos

La página municipal del POUM enlaza el Registro de Planejament Urbanístic de Catalunya (RPUC): <https://ajllavaneres.cat/fitxa.php?id=5949>. El registro enlazado es <https://dtes.gencat.cat/rpucportal/#/consulta/detallExpedient/227982>. La ficha municipal dice que el POUM se aprobó definitivamente el `2011-01-27`; se conserva una ficha del plan como salida normal de proyectos, sin coordenadas ni geometría inventadas. La existencia de este registro fiable justifica `proyectos.enabled: true`. No se verificó un registro público consolidado de licencias concedidas (`licencias.enabled: false`). No se configuró calendario de sesiones (`schedule.enabled: false`); `geocode.jitter_missing: false`.

## Evidencia y validación

`evidence/` contiene los 14 JSON originales de las páginas AOC, la página HTML original de Publicacions oficials, la ficha POUM municipal (`poum-fitxa.html`) y `anuncios.jsonl`/`anuncios_state.json` de la ejecución real. La salida contiene 4.452 filas; el estado reporta 13 transiciones de página, 4.452 filas y `complete: true`.

Validación determinista: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_sant_andreu_de_llavaneres -v` — 3 pruebas correctas. Cubren un anuncio de empleo (no urbanismo), lectura de más de una página, categorías originales, fecha explícita y fecha ausente en el archivo municipal.
