# Campanet: fuentes y cobertura

## Tablón municipal

- Fuente oficial configurada: [Tauler d'anuncis de la Seu Electrònica](https://campanet.sedelectronica.es/board/), plataforma Gestiona. La [portada de la sede](https://campanet.sedelectronica.es/info.0) enlaza este tablón.
- Se utiliza el lector compartido `municipio.gestiona_board.read_board`; el manifest activa `anuncios.enabled: true` y fija la URL oficial. El lector conserva los campos publicados de título, expediente, procedimiento, categoría, descripción, fecha de publicación, URL del documento e identificador estable.
- Captura en vivo realizada el 2026-12-06: se visitó `https://campanet.sedelectronica.es/board/`, una página, 0 clics de paginación, 3 avisos, `truncated=false` y `complete=true`. Los tres anuncios tienen fecha publicada: 2026-12-02, 2026-11-26 y 2026-10-19. Hay dos avisos de empleo/edictos de ocupación pública y un anuncio de actos y distinciones; el lector no filtra por tema. La captura completa, con enlaces y metadatos fuente, está en `evidence/anuncios.jsonl`; estado en `evidence/anuncios_state.json`.
- Los metadatos observados incluyen expediente, procedimiento y categoría para los tres registros. No se observó una fecha de fin separada ni un enlace de adjuntos separado en las filas; los enlaces de cada documento sí están incluidos.
- La portada ofrece un enlace «Arxiu», pero al seguirlo desde la sesión pública abre `https://campanet.sedelectronica.es/dossier.1`, catálogo de trámites con «Sol·licitud de Consulta de Fons de l'Arxiu». No es un archivo histórico del tablón. La página del tablón no ofrece filtro histórico ni enlace a publicaciones retiradas. Se captura el listado completo actualmente expuesto; el sitio no ofrece una lista pública histórica que añadir.
- La web municipal también enlaza la sede como acceso directo. El [Butlletí Oficial de les Illes Balears](https://www.caib.es/eboibfront/) es un boletín general, no una réplica dedicada de Campanet; queda fuera del alcance del tablón. La [plataforma estatal de contratación](https://contrataciondelestado.es/) es un servicio separado y tampoco se incorpora. Ninguno se considera una omisión del tablón municipal.

## Planeamiento / salida de proyectos

- La página municipal de [Urbanisme](https://ajcampanet.net/ca/arees-municipals/urbanisme) y su inventario documental son una fuente municipal verificable de planeamiento; por eso `proyectos.enabled=true` y la extracción se mantiene en `proyectos`, separada de anuncios. El lector selecciona los documentos y planos identificados como NNSS, planeamiento o catálogo patrimonial, conserva la URL de ficha y la del documento y no geocodifica.
- Lectura en vivo de una página del inventario: 20 documentos/planos de planeamiento reconocidos. La lista publica documentos de la modificación puntual de las NNSS de Carrer Major-Carrer Creu, la aprobación definitiva de una modificación puntual, las Normes Subsidiàries y sus planos/catálogos. Las 20 tarjetas incluyen fecha documental; se observan 2020-10-15, 2022-02-09 y 2023-05-09, entre otras. El adaptador solo transforma las fechas que aparecen expresamente en ISO. No se infieren fechas de aprobación de los nombres de archivo.
- La lista es un inventario documental municipal, no un registro geográfico de proyectos ni de licencias concedidas. No aporta geometrías verificadas, así que las filas no están listas para publicación cartográfica. `licencias.enabled=false`, `schedule.enabled=false` y `geocode.jitter_missing=false`.

## Pruebas y límites

- `python -m unittest municipio.test_campanet` pasa. Incluye una publicación de empleo ajena a urbanismo y una respuesta simulada de dos páginas del lector Gestiona.
- La captura observada del tablón tenía una página y tres avisos. La prueba de paginación verifica la conducta con varias páginas, pero no afirma que hubiera páginas adicionales en la lectura en vivo.
