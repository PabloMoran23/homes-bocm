# Sabero — INE 24137

## Fuentes oficiales verificadas

- [Bandos y Anuncios](https://www.aytosabero.es/ayuntamiento/tablon-de-anuncios/index.html) es el índice municipal y enlaza tanto el tablón web como el [tablón de la Sede Electrónica](https://sabero.sedelectronica.es/board/).
- El tablón web, [página 1](https://www.aytosabero.es/ayuntamiento/tablon-de-anuncios/index1.html), publica títulos, fecha de publicación y enlaces a las fichas de cada aviso. La paginación publica enlaces explícitos `page=1`, `page=2` y `page=3`; se siguieron las tres páginas, 10 anuncios por página. No se presupone que `page=N` funcione en el tablón Gestiona.
- [Sede Electrónica de Sabero](https://sabero.sedelectronica.es/board/) es un tablón municipal Gestiona, alojado en su subdominio oficial `sabero.sedelectronica.es`. El lector compartido abrió el tablón y realizó cuatro llamadas «Mostrar más» hasta llegar al final.
- [Normativa Urbanística municipal](https://www.aytosabero.es/ayuntamiento/normativa-municipal/urbanismo/) enlaza el [Archivo de Planeamiento Urbanístico y Ordenación del Territorio de Castilla y León para Sabero](http://servicios.jcyl.es/PlanPublica/searchVPubDocMuniPlau.do?bInfoPublica=N&provincia=24&municipio=137) y su [consulta de información pública](http://servicios.jcyl.es/PlanPublica/searchVPubDocMuniPlai.do?bInfoPublica=S&provincia=24&municipio=137). El Ayuntamiento identifica las Normas Urbanísticas Municipales y sus modificaciones, pero los endpoints oficiales no respondieron a la consulta anónima (conexión reiniciada); no se verificó un inventario/feed accesible de expedientes de planeamiento individualizados. Por eso `proyectos.enabled` queda desactivado; los anuncios urbanísticos sí forman parte de la captura general.
- El [Perfil del Contratante](https://www.aytosabero.es/perfil-del-contratante/) remite a la plataforma independiente de contratación; no se considera un tablón municipal dedicado. El BOP de León es un boletín provincial general y queda fuera de esta captura.

## Captura y cobertura

Captura local en 2026-12-06 mediante `municipio.anuncios_runner.update`, con `manifest._output_dir` establecido en `evidence/`. Resultado: 72 avisos, `complete: true`, sin páginas fallidas ni bucles. La unión sin duplicados contiene 30 avisos del archivo web (3 páginas) y 42 avisos vigentes del tablón de la sede (página inicial y 4 cargas sucesivas). Los IDs tienen prefijo/firma de la fuente y el identificador de documento o la URL municipal.

En el archivo web, 26 de 30 avisos contienen fecha explícita, entre 2013-06-28 y 2021-08-03; en sede, 42 de 42 tienen fecha, entre 2025-02-11 y 2026-11-27. Los títulos se conservan en ambas fuentes. Las fichas web quedan enlazadas como `url`; no todas ofrecen un adjunto separado en el listado. Gestiona aporta expediente, procedimiento, categoría, descripción, fechas y enlace al documento cuando están presentes. No se infieren fechas ausentes ni se filtra por tema. La salida completa está en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

La sede muestra los avisos expuestos actualmente; el archivo web histórico disponible cubre las tres páginas que la propia paginación expone. No se encontró un archivo histórico adicional del tablón Gestiona. Esta limitación está declarada; no se sustituyeron fuentes oficiales con feeds provinciales generales.

## Configuración y validación

El manifest fija el código INE `24137`, provincia León y comunidad autónoma Castilla y León; anuncios habilitados con lector municipal; licencias y proyectos deshabilitados, `schedule.enabled: false` y `geocode.jitter_missing: false`.

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_sabero`: 2 pruebas correctas. Cubren un bando no urbanístico con fecha explícita, la paginación de varias páginas y la unión del tablón de sede.
