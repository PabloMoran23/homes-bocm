# Gálvez (45067): fuentes y cobertura

## Tablones capturados

- [Tablón municipal](https://ayto-galvez.es/ayuntamiento/tabl%C3%B3n-de-anuncios): página oficial del Ayuntamiento. Tiene 13 páginas públicas, 10 entradas por página y una última página parcial. El adaptador recorrió las 13 páginas (`start=0` a `start=120`) y sus 127 fichas individuales; conserva título, texto completo, fecha de publicación documentada y los PDF/documentos oficiales enlazados (96 entradas tenían adjuntos). Las fechas van de 2016-01-08 a 2026-12-04. El Ayuntamiento no presenta categoría, expediente o procedimiento en estas fichas.
- [Tablón de la sede electrónica](https://galvez.sedelectronica.es/board/): sede Gestiona oficial, leída por el lector compartido. En la captura se obtuvieron 3 entradas, todas con fechas de publicación, expediente, procedimiento y categoría: 2026-12-04 (643/2026, Elaboración y Aprobación del Presupuesto, Presupuesto), 2026-12-03 (205/2026, Planificación y Ordenación de Personal, Anuncios) y 2026-11-10 (626/2026, Aprobación o Modificación de Ordenanza Fiscal Reguladora, Anuncios). Se guardaron sus enlaces de vista previa oficiales.

La captura local de `municipio.anuncios_runner.update` escribió [anuncios.jsonl](../../../../evidence/anuncios.jsonl) y [anuncios_state.json](../../../../evidence/anuncios_state.json): 130 entradas deduplicadas (127 web + 3 Gestiona), 13 páginas y 127 fichas municipales visitadas, `truncated=false`. Las 130 están pendientes de clasificación. El listado municipal y la sede son tablones dedicados del mismo Ayuntamiento; no se añadió el BOP provincial general ni el perfil de contratación independiente. Esos enlaces pueden resultar útiles, pero no forman parte del tablón municipal capturado.

## Planeamiento y otras fuentes

- La base estatal [Planeamiento urbanístico general municipal (MIVAU, Castilla-La Mancha)](https://cdn.mivau.gob.es/portal-web-mivau/urbanismo-suelo/planeamiento-urbanistico/2024_06_27_Castilla-La-Mancha.pdf#page=21) lista para Gálvez Normas Subsidiarias de 1992. Es un inventario de planeamiento vigente, no un feed municipal de expedientes/proyectos ni una colección actualizada de proyectos publicados. No se verificó un feed fiable de proyectos; `proyectos.enabled=false`.
- La sede incluye las áreas de Urbanismo y Vivienda y Archivo en el catálogo, pero no se identificó un inventario público de licencias concedidas o un feed independiente de proyectos. `licencias.enabled=false`.
- La web municipal enlaza el [Perfil del Contratante](https://ayto-galvez.es/ayuntamiento/perfil-del-contratante), que es un servicio específico de contratación y queda fuera de esta captura. El [BOP de Toledo](https://bop.diputoledo.es/webEbop/) es el boletín provincial general y también queda fuera, salvo que un anuncio municipal aparezca además en los tablones ya descritos.

## Verificación

- Tests: `python -m unittest municipio.test_galvez` (2 tests OK).
- Captura en vivo: ejecutada con el intérprete `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python`, asignando `manifest._output_dir` a `evidence/`. Resultado: 130 filas, 13 páginas municipales, sin truncamiento.
- Sin coordenadas ni fechas inferidas. Fechas del sitio municipal se tomaron del campo publicado de cada ficha; fechas/categoría/procedimiento/expediente de la sede se tomaron de Gestiona.
