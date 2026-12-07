# Campotéjar — INE 18038

Investigación y captura verificadas el 2026-12-06.

## Anuncios oficiales

Fuente principal: [Tablón electrónico de anuncios y edictos de Campotéjar](https://campotejar.sedelectronica.es/board/), sede municipal Gestiona (host `campotejar.sedelectronica.es`). La portada oficial [de la sede](https://campotejar.sedelectronica.es/) enlaza el tablón. Está configurado `anuncios.enabled: true`; el lector común abre la lista y sigue las llamadas “Mostrar más” si aparecen. No hay filtros de materia, categoría ni fecha. Se revisó la primera página y la versión accesible no expuso enlaces de páginas adicionales ni un archivo/histórico de anuncios. El BOP de Granada es el boletín provincial general, no un espejo municipal dedicado, por lo que queda fuera de esta captura. La contratación independiente tampoco forma parte del tablón municipal. La sede puede enlazar documentos relacionados, pero la captura recoge el contenido que presenta el tablero oficial.

Captura local con `municipio.anuncios_runner.update` y `manifest._output_dir` apuntando a `evidence/`: `status=ok`, **2 avisos**, **0 clics de paginación**, `truncated=false`, estado completo. Se generaron `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`. Ambos avisos llevan categoría original `Anuncios`, procedimiento `Procedimiento Genérico`, expediente `9/2026`, y título/enlace de documento Gestiona. La descripción de ambos es relativa a cifras electorales, no urbanismo: “CIFRAS ELECTORES NOVIEMBRE 2026” (publicado **2026-12-04**) y “CIFRAS ELECTORES OCTUBRE 2026” (publicado **2026-11-06**). No se mostró fecha de fin. Identidad estable basada en host de sede y UUID de documento; los enlaces de preview son públicos y absolutos. Captura marcada `pendiente` para clasificación posterior.

El BOP Granada (https://bop.dipgra.es/) publica asimismo anuncios del Ayuntamiento, incluidos los de competencias municipales; es el boletín provincial general, no un tablero o archivo municipal dedicado, y queda deliberadamente fuera del alcance. La sede enlaza archivos concretos cuando los hay.

## Planeamiento y salidas de proyecto

Se revisaron las páginas oficiales [Plan de ordenación urbana](https://www.campotejar.es/ayuntamiento/plan-de-ordenacion-urbana/) y [Ordenanzas](https://www.campotejar.es/ayuntamiento/ordenanzas/). La primera ofrece únicamente un archivo llamado “PLAN DE ORDENACIÓN URBANA DE CAMPOTÉJAR (de Prueba)”; el enlace de descarga se llama `PLAN-DE-ORDENACION-URBANA-DE-AGRON.pdf`, incompatible con un instrumento de Campotéjar y expresamente de prueba. Ordenanzas muestra también una ordenanza “de prueba”. No se encontró un inventario municipal fiable de expedientes de planeamiento ni un feed oficial de planeamiento con anuncios, fechas y documentación que permita una salida normal de proyectos. Por ello `proyectos.enabled: false`; no se generan proyectos o licencias desde estos documentos de muestra. Esto no afecta a la captura del tablón general, que incluye anuncios de todos los temas.

## Pruebas

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_campotejar -v` — 2 pruebas pasan. Cubren la captura de un aviso no urbanístico con categoría, procedimiento y fecha, y el recorrido de una segunda página del lector Gestiona compartido. `licencias.enabled: false`, `schedule.enabled: false` y `geocode.jitter_missing: false`.
