# Alfoz: fuentes y captura municipal

## Tablón oficial

- Tablón electrónico oficial de Alfoz (sede Gestiona): https://concellodealfoz.sedelectronica.es/board/
- Sede electrónica y presentación del tablón: https://concellodealfoz.sedelectronica.es/info.0
- Web municipal, que enlaza la sede en «SEDE ELECTRÓNICA» y publica actualidad general: https://www.concellodealfoz.com/
- El apartado municipal de actualidad y noticias es una fuente de información general, no un segundo tablón o archivo de anuncios administrativos: https://www.concellodealfoz.com/novas.html

La sede muestra un tablón municipal Gestiona con «Mostrar máis» y una lista de anuncios de todas las materias. Se activa el lector compartido `municipio.gestiona_board`, que conserva categoría, procedimiento, expediente, descripción y fecha publicada que expone la tabla, y sigue la paginación AJAX con sesión. Cada fila enlaza al documento oficial de vista previa (`/preview-document/<UUID>`). La tabla no expone enlaces separados a adjuntos.

La web municipal remite a la sede como su canal oficial. Se revisó también el archivo público de «Novas» (178 páginas en la página consultada): https://www.concellodealfoz.com/novas.html. Es un archivo editorial de actualidad y agenda general, no otro tablón de anuncios administrativos; los avisos formales revisados están publicados en la sede. El BOP de Lugo es un boletín provincial general y la contratación tiene su servicio propio; no se incorporan como tablones municipales. Como referencia institucional, el BOP de Lugo es https://www.deputacionlugo.gal/areas/novas/bop-lugo.

## Captura en vivo

Ejecutada con `municipio.anuncios_runner.update` y `manifest._output_dir` apuntando a `evidence/` el 2026-12-06. Resultado: **183 anuncios, 9 clics «Mostrar máis», 10 páginas/listados cargados en total, `truncated=false`, estado completo**. No hubo errores de página ni se observó un límite alcanzado. Se conservaron los ficheros `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

Los 183 IDs son únicos y estables, basados por el lector compartido en el host de la sede y el UUID del documento. Los 183 registros tienen fecha publicada, expediente, procedimiento, categoría, descripción y URL absoluta al documento. Las fechas publicadas abarcan de **2011-01-10** a **2026-12-04**. Las categorías originales visibles incluyen Axudas e Subvencións (49), Ordenanzas e regulamentos (33), Anuncios (27), Órganos de goberno (24), Orzamento (21), Emprego Público (20), Bandos (6) y Urbanismo (3). Todos quedan como `pendiente` para clasificación posterior. No se generaron fechas de fin ni enlaces de adjuntos, ya que el listado no los expone.

La página de inicio de la captura contiene, entre otros, avisos sobre una corrección del presupuesto municipal y ayudas para decoración navideña; las páginas siguientes incluyen avisos de gobierno, normativa, empleo, bandos y urbanismo. La captura no filtra por categoría, palabras o antigüedad.

## Planeamiento y cobertura

La web municipal y la sede ofrecen noticias generales, categorías de trámite y avisos del tablón, pero no se verificó un feed fiable de expedientes/proyectos de planeamiento municipal que permita mantener el output normal de proyectos. Por ello `proyectos.enabled=false`. `licencias.enabled=false` y `schedule.enabled=false`; la sede no acredita un registro público de licencias concedidas ni un calendario oficial de ejecuciones de proyectos.

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_alfoz` pasa. La prueba determinista recorre dos páginas simuladas e incluye un aviso no urbanístico para comprobar que la captura no aplica filtros temáticos.
