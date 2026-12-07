# Benalúa de las Villas — INE 18028

Investigación y captura: 7 de diciembre de 2026.

## Tablón municipal

Fuente oficial: [Tablón de anuncios de la sede electrónica](https://benaluadelasvillas.sedelectronica.es/board/). La web oficial municipal enlaza a esta sede desde sus apartados de Ayuntamiento y Sede Electrónica: [benaluadelasvillas.es](https://www.benaluadelasvillas.es/). La sede es Gestiona; el manifest fija `anuncios.enabled: true` y la URL oficial del tablón y emplea `municipio.gestiona_board.read_board`.

La lectura pública anónima mostró el filtro «Todos» y una única lista con tres avisos. Se visitó una página de lista; no apareció enlace «Mostrar más», paginación ni archivo histórico. Las variantes `?pagina=1` y `?tipo=` repitieron la misma lista. Se comprobaron las tres fichas públicas `/preview-document/<UUID>`; cada ficha abre el documento PDF. El lector conserva el enlace estable a la ficha oficial del documento. Los enlaces PDF internos cambian entre solicitudes y no se guardan como identificadores estables.

Captura local a `evidence/`: 3 avisos, 0 clics de paginación, `truncated: false`, `complete: true`. La captura está en `anuncios.jsonl` y `anuncios_state.json`; una copia HTML de la lista observada está en `official-board.html`. Todos los avisos conservan su clase inicial `pendiente` y los valores originales `procedimiento: Otros` y `categoria: Anuncios`.

| Fecha de publicación | Título | Descripción | Expediente | URL oficial |
| --- | --- | --- | --- | --- |
| 2026-12-04 | 028-BENALÚA DE LAS VILLAS | Cifra de electores | Mis Documentos | https://benaluadelasvillas.sedelectronica.es/preview-document/6382cbed-b5ee-4126-9d02-4b4642430f7c |
| 2026-11-06 | 028-BENALÚA DE LAS VILLAS | Cifra de electores | Mis Documentos | https://benaluadelasvillas.sedelectronica.es/preview-document/c252247f-317c-4d2e-91a8-9e3d0736f4b8 |
| 2026-10-20 | Lista provisional de candidatos a jurado | Lista candidatos a jurado | Mis Documentos | https://benaluadelasvillas.sedelectronica.es/preview-document/75a1f5e9-f55d-4bb7-b06b-1999c857d1dc |

Las fechas anteriores son las mostradas por el tablón y se normalizaron a ISO. La página no muestra fecha de fin. El aviso de candidatos a jurado confirma que la captura incluye materias no urbanísticas. No se aplican filtros de tema, fecha ni categoría.

No se encontró un archivo histórico del tablón que la sede ofreciera públicamente. La captura completa describe, por tanto, la lista actual expuesta por el tablón, no publicaciones retiradas de esa lista.

## Planeamiento y otras fuentes

Se revisó el [Área de Urbanismo municipal](https://www.benaluadelasvillas.es/area-de-urbanismo/). Presenta información de servicios, trámites y modelos; no publica un registro identificable de expedientes o instrumentos de planeamiento. No hay un feed municipal de proyectos que se pueda verificar, por lo que `proyectos.enabled: false`. Licencias están desactivadas porque no se verificó un registro público de concesiones. `schedule.enabled` y `geocode.jitter_missing` quedan en `false`.

El [Boletín Oficial de la Provincia de Granada](https://bop.dipgra.es/) es un boletín provincial general, sin un archivo dedicado exclusivamente a publicaciones de Benalúa de las Villas; queda fuera del alcance de captura municipal. Se ofrece como enlace útil, al igual que el [perfil del contratante](https://contrataciondelestado.es/wps/poc?uri=deeplink:perfilContratante&idBp=z0RHYqaCdZSrz3GQd5r6SQ%3D%3D), que pertenece al servicio separado de contratación. Ninguno se presenta como un tablón municipal incompleto.

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_benalua_de_las_villas -v`: 2 pruebas correctas. Se cubren la delegación al lector Gestiona, metadatos de un aviso no urbanístico, y la lectura de varias páginas mediante respuestas deterministas. La captura real se ejecutó con `municipio.anuncios_runner.update` y `manifest._output_dir` establecido en el directorio `evidence/`.
