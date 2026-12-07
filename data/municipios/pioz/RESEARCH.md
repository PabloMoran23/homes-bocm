# Pioz: fuentes y captura

## Tablón municipal

- Fuente primaria verificada: [Tablón de anuncios de la sede electrónica de Pioz](https://pioz.sedelectronica.es/board/), plataforma Gestiona. Se configuró el lector compartido (`anuncios.enabled: true` y `anuncios.board_url` explícita); no hay filtros por tema, categoría ni fecha.
- Captura en vivo mediante `municipio.anuncios_runner.update`: **5 avisos**, una página visitada, **0** pulsaciones de «Mostrar más», `truncated: false`. La página no presentó enlace de archivo ni páginas adicionales. El lector devuelve la lista activa que publica la sede.
- Los cinco registros incluyen título, URL de previsualización, expediente, procedimiento, categoría, descripción y fecha de publicación documentada. No se expuso fecha de fin. Fechas publicadas: 2026-12-02, 2026-12-01, 2026-11-30, 2026-10-08 y 2026-09-24. Categorías originales: Presupuesto (2), Anuncios (2) y Órganos de gobierno (1). Todos quedan como pendientes de clasificación.
- Evidencia HTML de la respuesta en `evidence/board-page-01.html`; salida y estado en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.
- Se revisó la sede pública y el tablón, incluida la navegación visible. No se encontró un archivo histórico expuesto por la sede. El [Boletín Oficial de la Provincia de Guadalajara](https://boletin.dguadalajara.es/) es un boletín provincial general; queda fuera del alcance de captura porque no se encontró un archivo o tablón dedicado exclusivamente a Pioz. La sede enlaza anuncios de BOP en el propio tablón, que sí quedan capturados allí.
- Cobertura parcial de otros sitios: la antigua web municipal `https://aytopioz.com/` redirige actualmente a `https://alexisbetslot88.com/play/`, dominio ajeno, por lo que no se siguieron sus enlaces. La sede electrónica sí fue accesible y no se identificó un espejo oficial adicional del tablón.

## Planeamiento y proyectos

- Se verificó el documento [PERIM de la urbanización El Bosque de Pioz](https://urbanismo.castillalamancha.es/sites/default/files/expedientes/2%20-%20Pioz-%20PERIM%20URB%20EL%20BOSQUE%20PLAN-24-09%20Ayto.pdf), alojado en el archivo oficial de Planeamiento y Urbanismo de Castilla-La Mancha. La fuente describe el documento como Plan Especial de Reforma Interior de Mejora para Pioz. Se conserva como registro de proyectos; el PDF no acredita aquí fecha de publicación, por eso no se informa ninguna. No se calculó geometría.
- La fuente regional proporciona un documento oficial verificado, no se halló un índice municipal completo y vigente de todos los instrumentos. La salida de proyectos es por tanto parcial y no pretende ser un inventario exhaustivo.
- No se verificó un registro público fiable de licencias concedidas; licencias está desactivado. No se encontró feed de agenda; schedule está desactivado y no se inventan coordenadas.

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_pioz` — 3 pruebas correctas. Incluye conservación de un aviso de empleo (no urbanismo) y paginación simulada de dos páginas.
