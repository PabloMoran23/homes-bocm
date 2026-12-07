# Tavernes de la Valldigna: fuentes y cobertura

## Tablón municipal

- Fuente principal: [Tauler d'anuncis electrónico del Ajuntament](https://tavernesdevalldigna.sede.dival.es/tablondeanuncios/default.aspx), alojado por Sedipualba/Diputació de València. Se leen sus anuncios publicados completos, sin filtros por materia, fecha o categoría. El tablón remite a fichas individuales `anuncio.aspx?id=…`.
- Fuente auxiliar del mismo tablón: [RSS oficial](https://tavernesdevalldigna.sede.dival.es/tablondeanuncios/tablon_rss.aspx). Se combina por identificador con el listado HTML para evitar duplicados. “Mostrar todos los anuncios” y el RSS dieron el mismo conjunto actual en esta captura.
- Archivo legado: la sede actual enlaza el [tablón digital SITAE anterior al 31-12-2021](https://tavernesdelavalldignasitae.sede.gva.es/sitae/). Su navegación pública incluye “Histórico de anuncios”; se consultó la portada y dicho histórico y ambos respondieron, pero informaron que la selección actual no contenía anuncios. El enlace a esa sede se conserva como alternativa oficial histórica. La herramienta anterior ofrecía anuncios municipales y de otras administraciones sometidos legalmente a publicación; esta captura no incorpora ese archivo porque la lista histórica consultada no expuso registros.
- La sede también enlaza la [Plataforma de Contratación del Sector Público](https://contrataciondelestado.es/). Es un servicio de contratación separado, por lo que queda fuera de esta captura. El BOP general provincial tampoco se agrega; la sede ya publica los anuncios municipales y enlaza su ficha oficial.

## Captura reproducible

Se ejecutó `municipio.anuncios_runner.update` con `manifest._output_dir` establecido en `evidence/`. El resultado fue `status=ok`, 24 anuncios únicos, 0 clics de paginación en el HTML y `truncated=false`. Se consultaron dos páginas/listas (HTML y RSS) y las 24 fichas de anuncio, para 26 páginas oficiales en la lectura. Evidencia conservada en `evidence/board.html`, `evidence/board_rss.xml`, `evidence/legacy_board_response.html`, `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

Los 24 avisos publicados tienen fecha explícita de publicación; el intervalo de fechas es `2025-01-27` a `2026-12-04`. La página lista también fechas de fin cuando las publica. El identificador de documento y el enlace a su ficha pública son recuperables en cada registro. Se visitaron las fichas para recuperar los 26 vínculos a documentos del anuncio que exponen. No aparece categoría original ni procedimiento en la lista ni las fichas consultadas. No se asignan fechas no presentes en la lista. Todos los registros nuevos quedan como `pendiente` para clasificación posterior.

La sede muestra un desplegable de áreas y un buscador, pero no se aplican esos filtros: su conjunto de anuncios publicados fue capturado como una sola lista. El RSS da una lista reciente, no un archivo anual; se usa como réplica de verificación/deduplicación del HTML, no para afirmar cobertura histórica más allá de lo mostrado por el tablón vigente. El archivo SITAE histórico no expuso registros en la consulta realizada.

## Planeamiento y otros flujos

La web municipal publica documentación puntual de planeamiento, por ejemplo [Modificación n.º 11 del PGOU](https://www.tavernes.es/va/pagina/modificacio-num-11-del-pgou), y el DOGV publicó el anuncio de consulta pública. Es evidencia documental concreta, pero no se verificó un inventario oficial mantenido o un feed completo de planes/proyectos; por eso `proyectos.enabled=false`. La captura principal sigue incluyendo avisos urbanísticos que aparezcan en el tablón municipal. Licencias y calendario de obras permanecen desactivados al no verificarse registros públicos fiables de esos tipos.
