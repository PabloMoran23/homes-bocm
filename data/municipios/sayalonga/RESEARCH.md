# Sayalonga: fuentes oficiales y cobertura

## Anuncios

- Fuente principal: [Tablón de anuncios de la sede electrónica municipal](https://sayalonga.sedelectronica.es/board/), plataforma Gestiona. La [web oficial del Ayuntamiento](https://www.sayalonga.es/) enlaza este mismo servicio como “Tablón de edictos” y “Sede Electrónica”; no se encontró un segundo tablón municipal ni un archivo público separado. El tablón Gestiona expone los anuncios en publicación y el botón “Mostrar más”; `?page=N` no es una vía de archivo según la documentación del lector común.
- Configuración: `anuncios.enabled: true`, `anuncios.board_url` explícito, lector Gestiona compartido. Captura del 2026-12-06 mediante `municipio.anuncios_runner.update` con `manifest._output_dir = evidence/`.
- Páginas consultadas durante la captura: página inicial `/board/` y una petición AJAX de “Mostrar más” (1 clic). El lector devolvió `truncated: false`; la lectura terminó sin límite ni fallo. No se encontró un archivo histórico de anuncios expuesto. El servicio refleja los anuncios en curso; no se presume cobertura de retirados/históricos.
- Resultado guardado en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`: 21 avisos, todos conservados sin filtro temático, `complete: true`. IDs Gestiona estables basados en host y UUID de documento. Fechas de publicación expresas presentes en los 21: entre 2013-02-13 y 2026-12-03. No hay fecha de fin en las 21 filas. Categoría, procedimiento, expediente, descripción y enlace de documento disponibles en los 21. Categorías de origen: “Anuncios” (17), “Órganos de gobierno” (3), “Empleo Público” (1). Procedimientos: actuaciones preparatorias de contratos (6), subvenciones solicitadas a otra administración (5), procedimiento genérico (5), prevención de riesgos laborales (2), convocatoria de Junta de Gobierno Local (1), convocatoria del Pleno (1), y procedimiento “JUNTA DE GOBIERNO LOCAL ENERO 01/2013” (1). Las fechas extremas de 2013 y 2024 se conservaron tal como las acredita la columna publicada.
- La captura pendiente de clasificación queda para la canalización común. El BOP de Málaga general y el perfil independiente de contratación no se mezclan en la fuente municipal. La web municipal enlaza el [Perfil del contratante](https://contrataciondelestado.es/) para consulta separada.

## Planeamiento y proyectos

- La [web municipal](https://www.sayalonga.es/) expone enlaces a la documentación de las NNSS: publicación de NNSS urbanizables en el [BOPMA 37 de 2020](https://www.sayalonga.es/wp-content/uploads/2023/09/2020_publicacion_anuncio_bop_nnss.pdf) y edicto de NNSS en suelo no urbanizable en el [BOPMA 69 de 2020](https://www.sayalonga.es/wp-content/uploads/2023/09/bop_nnss_no_urbanizable_sayalonga.pdf). Son documentos oficiales útiles de planeamiento vigente, pero no constituyen un inventario/feed verificable y actualizado de proyectos o expedientes. Por ello `proyectos.enabled: false`; no se generan proyectos desde documentos estáticos.
- No se ha verificado un registro público de licencias concedidas (`licencias.enabled: false`). No se ha verificado programación de actuaciones (`schedule.enabled: false`). `geocode.jitter_missing: false`.

## Validación

- `python -m unittest municipio.test_sayalonga`: 2 pruebas correctas. Incluye captura de aviso de empleo (no urbanismo), categoría de origen y paginación simulada mediante “Mostrar más”.
- Captura local: `municipio.anuncios_runner.update` devolvió `status: ok`, 21 filas, 1 clic, `truncated: false`.
