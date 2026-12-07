# Sant Quirze de Besora — fuentes municipales

Consulta realizada el 2026-12-06. La captura live de `municipio.anuncios_runner.update` guardó sus ficheros en `evidence/`.

## Tablón municipal y cobertura

- El [Ayuntamiento identifica e-Tauler como su tablón oficial](https://www.ajsantquirze.cat/actualitat/anuncis-i-edictes), servicio de publicación certificada del Consorci AOC. La página de [Tauler d'anuncis](https://www.ajsantquirze.cat/ajuntament/informacio-oficial/tauler-danuncis) enlaza al mismo tablero. El enlace público resuelve a [e-Tauler, ens 823780001](https://tauler.seu-e.cat/inici?idEns=823780001).
- La lectura usa la API pública de e-Tauler, consulta `state=0` (activos e históricos), sin texto de búsqueda ni categorías. Sigue `totalEdictes` con `page` y `size=25` hasta completar el total. La ficha de cada aviso aporta enlace de detalle, título, descripción, fechas y clasificaciones; la evidencia oficial asociada aporta expediente y nombre de archivo. Se conservan las categorías y subcategorías originales.
- Captura observada: **394 avisos en 16 páginas** (15 páginas siguientes), 394 activos/históricos combinados: 6 `ACTIU` y 388 `HISTORIC`. Estado del runner: `complete: true`, `truncated: false`. No se detectaron bucles ni fallos de página o ficha.
- Metadatos de esta lectura: fecha de publicación documentada en 394/394, fecha de retirada en 393/394, descripción y categoría original en 394/394, subcategoría/procedimiento en 264/394, expediente, archivo y documento enlazado en 394/394. Fechas de publicación observadas: 2017-12-18 a 2026-11-30. Las fechas ausentes se mantienen vacías. Los avisos se conservan sin filtrar por materia, incluidos contratación, recursos humanos, urbanismo, gobierno, ordenanzas, subvenciones y otras materias.
- El listado de e-Tauler ofrece archivo público y queda incluido en la consulta completa. El [BOP de Barcelona](https://bop.diba.cat/) es un boletín provincial general; no se mezcla como fuente del tablón municipal. El perfil de contratante y la plataforma de contratación tampoco son el tablero municipal. Se citan como fuentes relacionadas, no como omisiones del tablón.

## Planeamiento y proyectos

- Hay una fuente municipal verificable de planeamiento: la ficha oficial del [POUM de Sant Quirze de Besora](https://www.ajsantquirze.cat/ajuntament/plans-i-campanyes/1979-pla-dordenacio-urbanistica-municipal-poum.html?lang=ca) documenta el expediente 2009 / 037690 / N, aprobación 2022-06-15 y publicación 2022-07-29, y enlaza acuerdo y documentos del plan. La transparencia municipal enlaza también el [RPUC](https://seu-e.cat/ca/web/santquirzedebesora/govern-obert-i-transparencia/accio-de-govern-i-normativa/urbanisme/planejament-urbanistic) y el MUC.
- `proyectos.enabled: true`: el adaptador conserva el POUM en la salida normal de proyectos, separada de `anuncios.jsonl`. No se halló geometría enlazada o verificable en esta ficha; el registro deja coordenadas y geometría vacías y `publication_ready: false`. La fuente describe el POUM, no un registro exhaustivo de cada expediente urbanístico, por lo que modificaciones u otros proyectos se capturan cuando se publican en el tablón, sin inferir un inventario completo de actuaciones.
- `licencias.enabled: false`: no se verificó un registro público fiable de licencias concedidas en las fuentes consultadas. `schedule.enabled: false` y `geocode.jitter_missing: false`.

## Artefactos reproducibles

- `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`: captura live (394 avisos, lectura completa).
- `evidence/proyectos.jsonl`: ficha verificada del POUM; sin geometría.
- Tests deterministas: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_sant_quirze_de_besora`.
