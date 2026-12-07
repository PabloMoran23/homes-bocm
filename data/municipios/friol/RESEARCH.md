# Friol — INE 27020

Verificado el 5 de diciembre de 2026. La captura municipal cubre el tablón activo
de la sede electrónica y el archivo histórico del tablón del sitio municipal.

## Anuncios

Fuentes oficiales:

- Sede electrónica, [Taboleiro de anuncios](https://friol.sedelectronica.gal/board/).
  La portada municipal de la sede enlaza al mismo listado; se conserva como
  evidencia de descubrimiento, no se vuelve a contar como fuente aparte.
- [Tablón Municipal del Concello de Friol](https://www.concellodefriol.es/seccion/1/6/Tablon-Municipal.html),
  archivo con paginación y páginas de detalle por anuncio.

El lector usa `municipio.gestiona_board.read_board` para la sede activa mediante
una sesión HTTP con cookies. La sede publica dos entradas en una página, sin
control de paginación visible en la lectura comprobada. El archivo municipal se
recorre siguiendo «Siguiente» hasta el final: **22 páginas de listados** y **213
páginas de detalle**. El último listado devuelve un enlace «Siguiente» a sí
mismo, que se trata como fin normal. IDs de archivo basados en la URL estable del
detalle; IDs de sede basados en su identidad Gestiona.

Captura local a `evidence/` mediante `municipio.anuncios_runner.update`:

- **215 anuncios distintos**: 2 actuales de sede y 213 del archivo histórico.
- Sede activa: ambos son del procedimiento `66/2026`, categoría «Emprego Público»,
  con expediente, descripción y fecha explícita (`2026-12-04`, `2026-11-26`);
  ambos enlazan a su documento de vista previa oficial.
- Archivo: fechas explícitas en las 213 entradas, del `2010-07-16` al
  `2021-06-14`; 192 detalles exponen descripción y 170 exponen enlaces a
  documentos/publicaciones. La lista antigua no aporta universalmente
  expediente, categoría ni procedimiento; estos campos se dejan vacíos cuando
  no aparecen en la fuente.
- Páginas visitadas: **236** (1 tablón activo, 22 listados antiguos y 213 detalles).
  El estado de captura informa `rows: 215`, `clicks: 234` y `complete: true`.
  No se detectaron fallos, topes ni ciclos de paginación. La prueba de regresión
  recorre dos páginas, conserva empleo y subvenciones y confirma que no se filtra
  por urbanismo.
- Evidencia: HTML de tablón y portada, los 22 listados antiguos, los 213 detalles,
  `anuncios.jsonl` y `anuncios_state.json`, todos bajo `evidence/`.

El ayuntamiento publica además referencias a anuncios en el [BOP de Lugo](https://deputacionlugo.gal/).
El BOP general provincial no es un tablón municipal dedicado y queda fuera de esta
captura, como también los servicios de contratación independientes. Las
referencias del BOP enlazadas desde una entrada municipal se conservan como
adjuntos de esa entrada cuando el detalle las expone.

## Planeamiento / proyectos

La página municipal de [PXOM](https://www.concellodefriol.es/seccion/26/81/Plan-Xeral-de-Ordenacion-Municipal--PXOM-.html)
expone un [archivo oficial de documentos](https://www.concellodefriol.es/pxom/archivos/)
con memoria, asentamientos, estudio del medio rural, planos, normas, estrategia,
estudio económico, catálogo y documentos ambientales. La memoria y los planos
identifican el PXOM en fase de aprobación inicial. Se conserva un registro de ese
instrumento en `proyectos.jsonl`; no se halló un índice fiable de expedientes de
proyectos individuales ni geometría vinculada. No se asignan fechas de
publicación o aprobación que la fuente no acredite. El archivo municipal es un
inventario documental de planeamiento, no un registro de licencias concedidas.

`licencias.enabled: false`, `schedule.enabled: false` y
`geocode.jitter_missing: false`.

## Validación

Con `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python`:

- `-m unittest municipio.test_friol -v`: 3 pruebas correctas, incluida la
  protección para no declarar completo un tablón vacío sin confirmación expresa.
- Captura en vivo de anuncios: 215 filas, completa, con la evidencia dirigida a
  `evidence/` mediante `manifest._output_dir`.
- Captura del inventario de planeamiento: 1 registro PXOM.
