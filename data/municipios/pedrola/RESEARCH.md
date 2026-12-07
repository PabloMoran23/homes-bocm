# Pedrola: fuentes y captura

## Tablón municipal

- Tablón Gestiona oficial: https://pedrola.sedelectronica.es/board/
- Portada de la sede, que muestra el módulo “Tablón de anuncios” y un botón “Más publicaciones”: https://pedrola.sedelectronica.es/info.0
- La web municipal enlaza a la sede electrónica: https://www.pedrola.es/ayuntamiento/sede-electronica/
- La captura usa `municipio.gestiona_board.read_board`; el tablón no requiere un lector adaptado.

Captura local realizada el 2026-12-07 mediante `municipio.anuncios_runner.update`, con `_output_dir` establecido en `evidence/`. El lector visitó `https://pedrola.sedelectronica.es/board/` y obtuvo **9 avisos**, **0** clics de paginación, `truncated=false` y `complete=true`. No había más páginas expuestas en esta lectura. Los nueve registros están conservados en `evidence/anuncios.jsonl`; estado de lectura en `evidence/anuncios_state.json`. Todos quedaron con `clase=pendiente`.

Las fechas de publicación explícitas van de **2026-11-12** a **2026-12-02**. El listado aporta título, descripción, expediente, categoría original, procedimiento original, fecha y enlace de vista previa del documento. Los avisos cubren subvenciones, pleno municipal, visita de contratación, empleo, planeamiento y una instalación energética en información pública; no se aplicó filtro temático. En los datos descargados, la mayoría de categorías originales son “Anuncios”; se conserva esa literalidad. La vista previa del documento es el enlace de adjunto que ofrece cada fila.

La portada de la sede es una vista abreviada del mismo tablón, no una fuente adicional. La consulta del tablón no mostró un archivo histórico de avisos retirados; `complete=true` se refiere a todos los avisos actualmente expuestos, no a publicaciones retiradas. No se halló un espejo oficial de archivo municipal dedicado fuera de Gestiona.

## Planeamiento

- Página oficial del PGOU: https://www.pedrola.es/areas/urbanismo-vivienda-y-obras/pgou/
- Página oficial del área municipal de Urbanismo, vivienda y obras: https://www.pedrola.es/areas/urbanismo-vivienda-y-obras/
- Índice de Planeamiento vigente del Gobierno de Aragón, enlazado desde la página municipal: https://idearagon.aragon.es/
- Aviso municipal sobre aprobación inicial de la modificación aislada 6: https://www.pedrola.es/el-ayuntamiento-de-pedrola-expone-a-informacion-publica-la-modificacion-aislada-no-3-del-pgou-2/
- Anuncio PDF publicado en BOPZ, enlazado en el aviso municipal: https://www.pedrola.es/wp-content/uploads/2026/12/bop_8245_2026.pdf
- Memoria de modificación aislada 6 enlazada en la publicación municipal: https://www.pedrola.es/wp-content/uploads/2026/12/20261110_Otros_5.-MEMORIA-DE-LO-MODIFICACION-AISLADA-No-6-DEL-PGOU-DE-PEDROLA_.pdf

La página municipal del PGOU acredita su aprobación definitiva el **2022-06-10** y publicación del acuerdo/normas el **2022-07-09**, y enlaza el plan y sus documentos. Se conserva como salida de `proyectos`, separada de anuncios. El aviso del 2026-12-02 sobre la modificación 6 aparece en el tablón (expediente 1381/2026) y en la web municipal con su PDF. El lector de proyectos captura el instrumento PGOU y los documentos que la página PGOU enlaza; no produce geometría.

## Fuentes aparte y límites

- El BOPZ general se consulta por fecha/edición y no es un archivo dedicado a Pedrola; queda fuera del universo del tablón municipal: https://bop.dpz.es/
- Perfil del contratante municipal en la Plataforma de Contratación del Sector Público: https://contrataciondelestado.es/ — es un servicio de contratación independiente, no un espejo municipal del tablón.
- Las publicaciones históricas del sitio municipal pueden aportar difusión adicional de avisos concretos, pero no se identificó un índice oficial completo de avisos del tablón distinto del board Gestiona. No se afirma que el listado activo incluya los anuncios retirados ni el BOPZ general.
- La lectura directa de la página PGOU devolvió HTTP 403 en este entorno de captura de investigación; la página y documentos oficiales fueron verificables mediante la página pública indexada y los enlaces visibles. La captura live requerida en este trabajo es la del tablón y sí respondió correctamente.

## Verificación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_pedrola` completó con **2 tests OK**. Las pruebas incluyen un aviso no urbanístico y paginación simulada para el lector Gestiona.
