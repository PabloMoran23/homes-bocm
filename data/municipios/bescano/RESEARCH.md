# Bescanó: fuentes y captura

## Fuentes oficiales verificadas

- Tablón oficial AOC e-TAULER, enlazado desde la [web oficial de Bescanó](https://bescano.cat/seu-electronica/e-tauler/): <https://tauler.seu-e.cat/inici?idEns=1702090004>. El portal redirige a la aplicación pública `tauler.seu-e.cat`. La respuesta HTTP consultada (7 de diciembre de 2026) fue una carcasa JavaScript vacía de 1.724 bytes; no expuso filas, datos JSON ni enlaces de documentos en HTML. La búsqueda web pudo verificar su titularidad desde la sede municipal, pero la lectura pública automatizable no expuso publicaciones.
- Archivo municipal [Edictes](https://bescano.cat/lajuntament/dades-generals-ajuntament/edictes/). Es una página municipal que incorpora entradas del BOP de Girona mediante el widget HungryFeed y enlaza directamente los PDF municipales de `ssl4.ddgi.cat`. Se conserva como espejo municipal dedicado. No se consulta el buscador general del BOP ni el perfil independiente de contratación.
- El archivo muestra diez entradas en una página, nueve emitidas por el Ajuntament de Bescanó y una de una comunidad de regantes. La captura retiene las nueve publicaciones municipales de toda materia y omite la entrada de tercero. La página no presenta enlace de paginación; la rutina sigue el enlace `rel=next` si el portal lo ofrece y detecta bucles y límites. No hay un histórico de páginas expuesto en el HTML observado.
- El archivo identifica ejercicio 2026, número de BOP y número de edicto en el texto descriptivo. No ofrece fecha de publicación ni de fin en la ficha; por eso `fecha_publicacion` y `fecha_fin` quedan vacías. Expedientes conservan el número de edicto cuando está presente; categoría y procedimiento no se publican en el resumen. El título y la descripción originales se conservan.

## Captura local

Lectura de `municipio.anuncios_runner.update` contra el manifest de Bescanó, con `manifest._output_dir` apuntando a `evidence/`, el 7 de diciembre de 2026:

- Resultado: `status=ok`, 9 registros, `complete=false`, `truncated=true`.
- Fuente capturada: <https://bescano.cat/lajuntament/dades-generals-ajuntament/edictes/> (una página visitada, cero páginas siguientes; cero clics de paginación). La URL de entrada oficial del adapter sigue siendo <https://tauler.seu-e.cat/inici?idEns=1702090004>.
- Metadatos de archivo presentes: título, descripción del BOP, ejercicio, número de boletín, número de edicto y URL PDF. Ninguna fecha ISO explícita en las entradas capturadas; ninguna categoría/procedimiento. Las nueve filas quedaron `clase: pendiente`.
- Cobertura parcial: el e-TAULER formal no se pudo leer como listado; la página de archivo ofrece solo las diez entradas que el widget muestra y no acredita que el listado esté completo ni su histórico. El estado permanece truncado para evitar presentar el espejo como captura íntegra.

## Planeamiento y otros portales

- La web municipal enlaza “Planejament urbanístic” a la [Generalitat / RPUC](https://territori.gencat.cat/ca/06_territori_i_urbanisme/urbanisme/registre_de_planejament_urbanistic_de_catalunya_intern/), y la sede enlaza a su [ficha de planeamiento](https://seu-e.cat/ca/web/bescano/govern-obert-i-transparencia/accio-de-govern-i-normativa/urbanisme/planejament-urbanistic). La ficha remite a RPUC y MUC, pero sus contenidos visibles recuperados son antiguos y tabulares (actualización indicada 13/02/2018); no se verificó un feed municipal completo y vigente que el adapter pueda recorrer de forma estable. La sede tiene además una [página de información pública de proyectos y planeamiento](https://seu-e.cat/ca/web/bescano/govern-obert-i-transparencia/accio-de-govern-i-normativa/urbanisme/informacio-publica-184) con documentos; no acredita ser un inventario completo de expedientes urbanísticos. Por ello `proyectos.enabled=false`, documentando ambas fuentes para investigación posterior.
- Se identificaron la página municipal de convocatorias de personal, normativa urbanística y el perfil de contratante a través de la [sede de Bescanó](https://seu-e.cat/ca/web/bescano). Son apartados de transparencia o portales independientes, no listados del tablón ni réplicas completas acreditadas; el perfil de contratación queda fuera del alcance de anuncios.
- `licencias.enabled=false`, `schedule.enabled=false` y `geocode.jitter_missing=false` según el alcance y la falta de una fuente pública fiable de licencias/schedule.
