# Investigación de anuncios y fuentes oficiales — Torres de Segre

## Fuente capturada

- **Tablón municipal oficial (Gestiona):** https://torressegre.eadministracio.cat/board
- **Enlace desde la web municipal:** https://www.torressegre.cat/seu-electronica/tauler-electronic (redirige al tablón anterior).
- **La transparencia municipal** identifica la página “Tauler d'edictes i anuncis” y enlaza la sede de Torres de Segre: https://seu-e.cat/ca/web/torres-de-segre/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis
- La página principal de la sede, https://torressegre.eadministracio.cat/info.0, también enlaza “Tauler d'anuncis” en `/board` y muestra parte de los avisos recientes.
- `https://torressegre.sedelectronica.es/board/` redirige al host canónico `torressegre.eadministracio.cat`. En la prueba pública el alias produjo un listado incompleto/truncado; por eso el manifest usa el host canónico y activa `insecure_ssl: true` para el certificado del alias legado. El host canónico sí permitió leer el tablón con el lector Gestiona compartido.

## Captura de verificación

Ejecución el **2026-12-06** mediante `municipio.anuncios_runner.update`, con `manifest._output_dir` establecido en `evidence/`:

- Estado: `ok`; **7 anuncios**, **0** clics de paginación, `truncated: false`, `complete: true`.
- Archivos de evidencia local: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.
- Se capturaron las siete filas vigentes de la lista, sin filtrar por materia. Se incluyen avisos de presupuesto, selección y empleo público, proyecto de energía/calidad ambiental, contratación, servicios, ordenanzas/reglamentos y actividad/urbanismo.
- En las siete filas la fuente proporciona título, URL de previsualización, identificador estable de documento Gestiona, expediente, procedimiento, categoría, descripción y fecha de publicación. No se observó fecha fin ni adjunto individual separado en las filas. Los enlaces documentales disponibles como parte de una descripción se conservaron en ese campo.
- Fechas de publicación observadas (ISO): **2026-11-11**, **2026-11-12** (dos avisos), **2026-11-18**, **2026-11-24**, **2026-11-26** y **2026-12-03**.
- Las clases de captura quedan en `pendiente` para clasificación posterior.

## Alcance, archivos y límites

Se capturó el tablero municipal completo ofrecido por Gestiona; la consulta del tablero no mostró botón “Mostrar más” ni otra página en esta lectura. Se revisó el enlace del tablón en la web municipal, la página principal de la sede y el apartado de transparencia. No se encontró un enlace oficial a un archivo histórico público separado. Se comprobó también `/board/archive`, que respondió como página no encontrada; no se trata como fuente adicional. La ausencia de un archivo separado no amplía la cobertura declarada: la captura comprende todos los avisos actualmente expuestos por el tablón consultado.

El BOP de Lleida y el perfil del contratante son servicios independientes, no espejos dedicados del tablón municipal. Se dejan fuera de esta captura. Enlaces útiles: [BOP de Lleida](https://bop.diputaciolleida.cat/) y [perfil del contractant / plataforma de contratación](https://contractaciopublica.cat/).

## Planeamiento y otros datos municipales

La página municipal de información urbanística, https://www.torressegre.cat/govern-obert/informacio-urbanistica, enlaza a visores y normativa urbanística. La sede enlaza al **Registre de planejament urbanístic de Catalunya (RPUC)**. Es un registro oficial de instrumentos de planeamiento y documentos en vigor, consultable por municipio: https://territori.gencat.cat/ca/06_territori_i_urbanisme/urbanisme/registre_de_planejament_urbanistic_de_catalunya_intern/.

El RPUC es útil para consultar planeamiento, pero no se verificó un feed municipal de proyectos/actuaciones que exponga expedientes y fechas incrementales adecuados para el output normal de proyectos. Por esa razón `proyectos.enabled` queda en `false`; no se sintetizan expedientes o fechas a partir del catálogo. `licencias.enabled` y `schedule.enabled` están desactivados y `geocode.jitter_missing` es `false`.

El sitio del Ayuntamiento incluye otras áreas de gobierno abierto (por ejemplo, actas, normativa y contratación). No son listados adicionales del tablón y no se mezclan con anuncios salvo cuando la sede los publica como avisos.

## Implementación

La sede es Gestiona. Se activa `anuncios.enabled: true` y se fija la URL oficial en `anuncios.board_url`; el lector compartido conserva categorías y procedimientos originales. Los tests deterministas `python -m unittest municipio.test_torres_de_segre` comprueban un aviso no urbanístico y la lectura de más de una página.
