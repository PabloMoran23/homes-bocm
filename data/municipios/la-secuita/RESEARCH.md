# La Secuita: fuentes y cobertura

Revisión y captura en vivo: 2026-12-06.

## Anuncios oficiales

- Tablón oficial de la sede electrónica (Gestiona): https://lasecuita.eadministracio.cat/board/
- Sede e inicio municipal: https://lasecuita.eadministracio.cat/info.0
- Ficha municipal de transparencia que remite a la sede: https://seu-e.cat/ca/web/lasecuita/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis
- La web municipal enlaza también el canal eBando/eAgora: https://web.eagora.app/channel/secuita

La captura usa el lector Gestiona compartido, sin filtros por tema, categoría ni fecha. El 2026-12-06, `municipio.anuncios_runner.update` visitó `/board/`, encontró 7 avisos y no encontró botón «Mostrar más» ni una página adicional (0 llamadas AJAX; `complete: true`, `truncated: false`). No hay un archivo histórico ni un paginador expuesto en el tablón consultado; la lectura completa se refiere a los avisos que el tablón muestra entonces, no a una hemeroteca histórica. La sede principal y la ficha Seu-e enlazan este mismo tablón; no se identificó una réplica municipal distinta.

Los 7 avisos conservaron título, URL de vista previa y UUID del documento, expediente, procedimiento, categoría, descripción y fecha de publicación. Las fechas explícitas abarcan 2025-03-28 a 2026-11-30. La fuente no mostró fecha de fin ni nombre de fichero separado; la URL de vista previa es el enlace al documento. Los anuncios incluyen categorías distintas (por ejemplo, Anuncis, Ordenances i reglaments, Urbanisme y Pressupost); se mantienen todos con clasificación pendiente. La captura normalizada y su estado están en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

La web municipal presenta eBando/eAgora como canal de información municipal. Su URL pública fue revisada y sirve la aplicación web de una sola página, pero la respuesta pública no expone un listado de avisos o un archivo verificable en la lectura. No se halló evidencia de que sea un tablón legal o espejo dedicado del tablón de edictos; queda como enlace útil, fuera del conjunto de tablones oficiales verificables. No se pueden confirmar publicaciones históricas de ese canal mediante la página pública examinada. Tampoco se incorporan el BOP de Tarragona general ni el perfil de contratante independiente: son publicaciones o servicios separados, no un archivo municipal dedicado. El perfil de contratante puede consultarse en https://contractaciopublica.cat/es/perfils-contractant/detall/29323593?categoria=0.

## Planeamiento

- Registro de Planejament Urbanístic de Catalunya (RPUC), consulta oficial: https://planejamenturbanisme.territori.gencat.cat/rpucportal/consulta/llistat
- Servicio consultado por el adaptador: https://planejamenturbanisme.territori.gencat.cat/RPUC-portal/rest/consulta/basica?municipi=43144&idioma=ca&firstRecord=0&rpp=100&sortDirection=desc

La respuesta del RPUC para INE 43144 incluyó 36 expedientes en una página (límite de consulta 100; no se necesitó otra página). Es un inventario oficial de planeamiento, no un listado de anuncios. El feed contiene nombre/título, identificador y expediente, instrumento/tipo y vigencia/fase cuando constan, fecha del instrumento para 31 registros y fechas de publicación/aprobación cuando la fuente las da. No aporta geometría en esta consulta. El adaptador conserva fechas explícitas y enlaces al detalle de cada expediente; por ello `proyectos.enabled: true`, pero `publication_ready: false` y las coordenadas/geometrías quedan vacías. Licencias y calendario de sesiones no se activan al no haberse verificado feeds fiables para esos ámbitos.

## Reproducibilidad

Captura de anuncios ejecutada con el manifiesto cargado y `_output_dir` asignado a `evidence/`. La salida observada fue `status: ok`, 7 filas, 0 clics y sin truncamiento. Se conservaron las respuestas públicas consultadas en `evidence/board.html` y `evidence/rpuc.json`, además de `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`. Pruebas deterministas: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_la_secuita` (3 pruebas, OK), incluyendo un aviso de personal ajeno a urbanismo y combinación de dos páginas simuladas.
