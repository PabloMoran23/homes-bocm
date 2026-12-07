# Los Guájares — INE 18906

Verificación y captura pública: 2026-12-06. El manifest fija `codigo_ine: '18906'`, Granada, Andalucía; licencias, calendario y proyectos están desactivados; `geocode.jitter_missing` es `false`.

## Anuncios oficiales

La web municipal enlaza el tablón oficial de Gestiona en <https://losguajares.sedelectronica.es/board/>. Su página de Tablón de Anuncios redirige al mismo tablero. La captura usa `municipio.gestiona_board.read_board` para conservar la lectura compartida del tablero completo.

La sección oficial [Anuncios](https://www.losguajares.es/participacion/anuncios/) es además un archivo municipal dedicado, separado del tablero en vivo. En la consulta su índice no mostró controles de paginación y enlazó tres páginas de aviso; se visitó el índice y las tres páginas de detalle. Se incluyen en la unión sus avisos y adjuntos PDF:

- [Convocatoria Pleno Ordinario](https://www.losguajares.es/participacion/anuncios/Convocatoria-Pleno-Ordinario/), publicada el 2023-07-20.
- [Convocatoria Ordinaria JGL](https://www.losguajares.es/participacion/anuncios/Convocatoria-Ordinaria-JGL/), publicada el 2023-07-05.
- [Inicio expediente potestad de investigación camino](https://www.losguajares.es/participacion/anuncios/Inicio-expediente-potestad-de-investigacion-camino/), publicada el 2023-06-29.

Cada página expone el título, la fecha, un PDF oficial y un enlace “Ver anuncio” de Gestiona. No publica expediente, procedimiento ni descripción distintos de esos datos. Los avisos del archivo conservan IDs deterministas derivados de su URL; los IDs de Gestiona derivan del host y el ID del documento.

## Captura real y cobertura

`municipio.anuncios_runner.update` ejecutado con `manifest._output_dir` apuntando a `evidence/`: estado `ok`, **4 avisos**, `complete: true`, sin páginas fallidas ni límite alcanzado. El tablero Gestiona respondió HTTP 200 y ofreció una página sin control “Mostrar más”: **1 aviso**, 0 clics de paginación. La página acredita título “LISTA DEFINITIVA DE CANDIDATOS A JURADO HASTA 31 DE DICIEMBRE DE 2026”, categoría “Anuncios”, procedimiento “Administración Electrónica”, expediente `862/2024` y fecha de publicación 2025-01-21. Es un aviso no urbanístico y se captura como pendiente de clasificación.

El índice y las tres páginas del archivo municipal respondieron HTTP 200: **3 avisos históricos adicionales** con fechas explícitas 2023-07-20, 2023-07-05 y 2023-06-29. En total se visitaron **5 páginas fuente**: 1 tablero, 1 índice y 3 detalles. El campo `clicks: 4` del estado suma las cuatro peticiones del archivo web (índice + detalles); el tablero tuvo 0 clics de paginación.

La captura local guardada en `evidence/anuncios.jsonl` contiene las cuatro filas y `evidence/anuncios_state.json` marca `complete: true`. No se filtraron categorías o fechas. El capturador marca todos los registros como `pendiente` para clasificación posterior.

## Planeamiento y otras fuentes

La página municipal [Plan de ordenación urbana](https://www.losguajares.es/ayuntamiento/plan-de-ordenacion-urbana/) explica el instrumento de forma genérica y enlaza únicamente un fichero llamado “PLAN DE ORDENACION URBANA (De prueba)”. No es un inventario o feed fiable de instrumentos o actuaciones vigentes; por eso `proyectos.enabled: false`. No se dedujeron registros de ese documento de prueba.

La [página municipal de ordenanzas](https://www.losguajares.es/ayuntamiento/ordenanzas/) y el [Perfil del contratante](https://www.losguajares.es/ayuntamiento/perfil-del-contratante/) son referencias útiles, pero no se identificó un tablero/archivo adicional en ellos. El [BOP de Granada](https://bop.dipgra.es/) es una gaceta provincial general; queda fuera del alcance municipal definido, así como servicios de contratación separados. No se afirma que estas fuentes sean inexistentes ni se reporta su omisión como una brecha del tablón.

## Validación

Con `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_los_guajares -v`: **3 pruebas pasan**. Se cubren un aviso ajeno a urbanismo, la lectura de más de una página Gestiona y el parseo de fechas/adjuntos del archivo municipal. Los tests son deterministas y no hacen solicitudes de red.
