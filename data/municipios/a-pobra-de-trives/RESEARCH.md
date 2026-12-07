# A Pobra de Trives: fuentes municipales

## Tablones y avisos

La sede oficial enlazada desde el portal municipal es Gestiona:

- Tablón de anuncios: https://apobradetrives.sedelectronica.es/board/
- Sede electrónica: https://apobradetrives.sedelectronica.es/
- Portal municipal: https://www.apobradetrives.es/

La lectura pública del tablón respondió correctamente. La página ofreció una fila y no mostró un control «Mostrar más»: un anuncio, sin clics de paginación. Conserva el UUID del documento en el ID estable y expone título, expediente, procedimiento, categoría, descripción, fecha de publicación y enlace de vista previa. El anuncio visible era el acta de Pleno extraordinario, publicada el 2014-12-30.

También se revisó la ficha municipal de EidoLocal, sección «Tablón de anuncios»:

- Ficha y archivo municipal: https://www.eidolocal.gal/es/guialocal/fichaguia?codigoEELL=32063&tab=5

La ficha expone 15 tarjetas de anuncios, todas presentes en la página, sin controles de paginación. Se capturaron las 15 sin filtrar por materia, incluidas adhesiones a convenios, altas del servicio de eAdministración y eliminaciones de ofertas de empleo. Los títulos incluyen fechas entre 2018-03-09 y 2022-10-24; se conservaron también el rótulo original y la descripción. Los identificadores son los IDs públicos `Anuncio` de la ficha. La página no proporciona expediente, trámite ni adjuntos para esas tarjetas.

La unión del tablón Gestiona y EidoLocal produjo 16 anuncios con 16 IDs distintos. La lectura en vivo terminó con `complete: true`, cero clics y sin errores. La completitud se refiere a todas las filas visibles en estas dos listas públicas; no se afirma que sus páginas conserven todo el histórico municipal. No se encontró una página pública adicional de archivo de Gestiona.

La sede enlaza los boletines generales BOE, DOG y BOP Ourense. El BOP es una publicación provincial general, no un tablón municipal dedicado ni un archivo de ediciones municipales; por eso no se incorporó al conjunto. EidoLocal también informa de la disponibilidad de la Plataforma de Contratación de Galicia para la entidad. Esa plataforma de contratación separada tampoco forma parte de este tablón municipal. Referencias: https://bop.depourense.es/portal/ y https://www.contratosdegalicia.gal/.

## Planeamiento

EidoLocal documenta una ficha municipal de planeamiento: «Normas Subsidiarias de Planeamento», con aprobación explícita el 1994-07-12, y la enlaza al inventario SIOTUGA de la Xunta:

- Ficha municipal y sección de planes: https://www.eidolocal.gal/es/guialocal/fichaguia?codigoEELL=32063&tab=5#enlaces
- Inventario oficial SIOTUGA: https://siotuga.xunta.gal/siotuga/inventario.php

El manifest mantiene `proyectos.enabled: true` y el adaptador genera un registro de planeamiento separado de los anuncios. No se encontró geometría verificable, por lo que coordenadas y geometría quedan vacías y `publication_ready` es falso. No se verificó un registro público de licencias concedidas (`licencias.enabled: false`). La programación municipal no se incluyó (`schedule.enabled: false`).

## Captura y evidencia

Captura en vivo realizada con `municipio.anuncios_runner.update` y `manifest._output_dir` apuntando a `evidence/`:

- Resultado: 16 filas, 0 clics, `truncated: false`.
- Gestiona: 1 fila, fecha disponible 2014-12-30; expediente 366/2014; procedimiento «Pleno extraordinario concelleiros PP novembro 2014»; categoría «Anuncios».
- EidoLocal: 15 filas, fechas explícitas entre 2018-03-09 y 2022-10-24; título, categoría/rótulo y descripción disponibles. Sin expediente, procedimiento ni enlaces de adjuntos en las tarjetas.
- Planeamiento: 1 registro, fecha de aprobación 1994-07-12; sin fecha de publicación ni geometría.

Las respuestas originales se preservaron en `evidence/source_gestiona_board.html` y `evidence/source_eidolocal_archive.html`. La salida de captura y estado está en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`; el registro de planeamiento está en `evidence/proyectos.jsonl`.

## Pruebas

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_a_pobra_de_trives` ejecutó 3 pruebas correctamente. Cubren un aviso ajeno a urbanismo, la paginación de un tablón Gestiona con varias páginas y la fecha explícita del registro de planeamiento.
