# La Fuliola (INE 25096)

## Fuentes oficiales de anuncios

- [Tauler d'anuncis de la seu electrònica](https://lafuliola.eadministracio.cat/board/) — sede Gestiona, leída por `municipio.gestiona_board.read_board` sin filtros.
- [Avisos / Pregons](https://www.fuliola.cat/actualitat/avisos-pregons) — archivo oficial del sitio municipal, paginado mediante `?b_start:int=20`. Se recorre cada página y se visita cada ficha para conservar la descripción y los adjuntos.
- [Altres publicacions](https://www.fuliola.cat/actualitat/altres-publicacions) — segunda lista oficial municipal; sus dos publicaciones actuales se leen junto con sus fichas y documentos enlazados.
- [Tauler d'edictes i anuncis en Seu-e](https://seu-e.cat/ca/web/lafuliola/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis) apunta al servicio de la AOC y confirma el rol del tablón electrónico. La ruta operativa del tablón municipal está en Gestiona.

La web municipal también enlaza el [Perfil del contractant](https://contractaciopublica.cat/ca/perfilscontractant/detall/15290920?categoria=0). Es un servicio de contratación separado, por lo que queda fuera de esta captura. El BOP de Lleida es el boletín provincial general, no un espejo municipal dedicado, y también queda fuera. La página de noticias generales no es un tablón/archivo de anuncios y no se incorporó.

## Implementación

`municipio/adapters/la_fuliola.py` une el lector compartido Gestiona con las dos listas públicas municipales. Deduplica por URL canónica e IDs SHA-256 estables. No limita por contenido, categoría o fecha. Conserva los títulos, descripciones, categoría visible, URL de cada ficha, fechas de publicación solo si aparecen como metadato explícito y enlaces a documentos. En las fichas observadas no se publicó fecha de publicación ni procedimiento/expediente explícito; por ello esos campos no se inventan. Los registros entran como pendientes de clasificación.

La sede Gestiona se leyó correctamente el 2026-12-06: una página, cero filas y cero clics de paginación; la tabla presenta el estado vacío para «Tots». No hubo error de acceso. La captura oficial no se filtró. El archivo Avisos / Pregons se recorrió en dos páginas de lista (página inicial y `?b_start:int=20`) y 31 fichas. Altres publicacions se recorrió en una página de lista y dos fichas. En total fueron 37 solicitudes de páginas públicas, contando la lectura del tablón, las listas y las fichas. La unión contiene 33 registros: 31 de categoría original `Announcement` y 2 de `Altres publicacions`; las fichas aportaron 29 enlaces a adjuntos. Ninguno documentó fecha de publicación explícita. No se detectaron bucles, fallos de página ni topes; `anuncios_state.json` refleja `complete: true` para las fuentes efectivamente expuestas.

La salida viva se guardó en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`. Aunque el archivo municipal alternativo produjo 33 avisos, el tablón oficial principal estuvo vacío en la lectura viva. Por la regla de esta tarea para tableros vacíos, el resultado se reporta como **blocked** y no como listo; URL verificable: <https://lafuliola.eadministracio.cat/board/>.

## Planeamiento y otros feeds

No se verificó un feed oficial municipal de planeamiento/proyectos. El portal ofrece información urbanística y enlaces de transparencia, pero no un inventario fiable y legible de expedientes de planeamiento publicados; `proyectos.enabled` queda en `false`. `licencias.enabled`, `schedule.enabled` y `geocode.jitter_missing` quedan en `false`.

## Validación

Se ejecutó `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_la_fuliola`: 2 pruebas correctas. Cubren la paginación de Gestiona con avisos de distintas materias y la paginación del archivo municipal, incluido un aviso no urbanístico. También se ejecutó `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`; produjo 33 filas pendientes sin truncamiento de las fuentes consultadas.
