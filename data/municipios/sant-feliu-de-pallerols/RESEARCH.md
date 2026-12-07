# Sant Feliu de Pallerols — fuentes y cobertura

## Anuncios oficiales

El [Tauler d’anuncis municipal](https://santfeliudepallerols.cat/seu-electronica/tauler-danuncis/) remite al [e-TAULER de AOC para el ente 1716160009](https://tauler.seu-e.cat/inici?idEns=1716160009). La página de [tauler d’edictes i anuncis de la Seu-e](https://seu-e.cat/ca/web/santfeliudepallerols/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis) enlaza al mismo tablero. La lectura usa la API pública oficial de AOC (`/api/edictes`), consulta los estados `1` y `2` sin filtros de categoría, texto o fecha, y recorre todas las páginas (`size=100`). Para cada aviso consulta el detalle y su evidencia pública firmada; conserva clasificaciones de origen, fechas, expediente, nombre de fichero y referencias a los documentos.

La web municipal también publica el [listado propio «Edictes BOP»](https://santfeliudepallerols.cat/seu-electronica/edictes/), un espejo dedicado de los edictos del municipio alojado en la web municipal con documentos PDF en `ssl4.ddgi.cat`. El listado consultado expone diez edictos con ejercicio, número de BOP y número de edicto; no mostró paginador ni archivo. Se capturan todos los enlaces que aparecen allí y se deduplica el único aviso cuyo título coincide con e-TAULER, conservando el PDF y sus identificadores BOP como fuente adicional. La página no documenta una fecha de publicación ni categoría/procedimiento para esos edictos; no se infieren.

### Captura local verificada

El 2026-12-06 se ejecutó `municipio.anuncios_runner.update` con `manifest._output_dir` dirigido a `evidence/`:

- e-TAULER: 58 avisos activos en 1 página y 350 históricos en 4 páginas; 408 IDs únicos. Se visitaron las cinco páginas de lista y se leyeron los 408 detalles y evidencias sin error.
- BOP municipal: 10 enlaces PDF visibles; 1 se deduplicó con e-TAULER y 9 aportaron avisos adicionales.
- Total: 417 avisos únicos, todos conservados como `pendiente` por el pipeline común. `truncated=false` y `anuncios_state.complete=true`.
- e-TAULER aporta fecha de publicación en los 408 avisos, entre 2018-11-21 y 2026-12-04; ofrece fecha de retirada en 352. Fechas guardadas en ISO `YYYY-MM-DD`. Los nueve avisos exclusivos del BOP no muestran fecha en la página índice.
- Se preservan las clasificaciones originales de AOC (tipo documental, procedencia y materia, cuando constan), descripción, expediente y nombre de fichero en las 408 evidencias, además de sus URL oficiales; se conservan 765 enlaces a documentos/adjuntos. No hubo errores de detalle.

No se consulta el BOP provincial general ni el servicio independiente de contratación: son fuentes separadas, no listados del tablero municipal. La página municipal de BOP antes citada es el espejo municipal incluido.

## Planeamiento y proyectos

La transparencia municipal ofrece la página [Planejament urbanístic](https://seu-e.cat/ca/web/santfeliudepallerols/govern-obert-i-transparencia/accio-de-govern-i-normativa/urbanisme/planejament-urbanistic), que remite al [Registre de planejament urbanístic de Catalunya (RPUC)](https://territori.gencat.cat/ca/06_territori_i_urbanisme/urbanisme/registre_de_planejament_urbanistic_de_catalunya_intern/) y al [Mapa urbanístic de Catalunya (MUC)](https://dtes.gencat.cat/muc-visor/AppJava/home.do?municipi=17161&set-locale=ca). RPUC proporciona una consulta pública estable per municipi i documents directes dels expedients. El lector de projectes consulta el registre oficial, limita els resultats al municipi per codi INE/nom retornat i conserva els expedients i documents del registre.

La consulta local de RPUC va produir 17 instruments i convenis municipals amb 394 enllaços a documents. La font informa 16 dates de publicació (2004-04-16 a 2022-09-01) i 15 dates d’aprovació, inclou l’expedient POUM i les modificacions/instruments derivats. No es van inventar coordenades ni geometries (`publication_ready=false`).

## Configuración

- `codigo_ine`: `17161`; provincia `Girona`; comunidad autónoma `catalunya`.
- `anuncios.enabled=true`, `anuncios.lector=adapter` y `anuncios.board_url` apunta al e-TAULER oficial. El lector combina ese tablero con el espejo municipal BOP.
- `proyectos.enabled=true` por la consulta verificable del RPUC. `licencias.enabled=false` porque no se encontró un registro fiable de licencias concedidas.
- `schedule.enabled=false`; `geocode.jitter_missing=false`.
