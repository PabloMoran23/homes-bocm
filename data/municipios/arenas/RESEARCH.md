# Arenas (Málaga) — fuentes y captura

## Tablón municipal

- Fuente oficial consultada: [Sede Electrónica de Arenas](https://arenas.sedelectronica.es/info.0), cuyo pie identifica al Ayuntamiento y cuyos enlaces de navegación llevan al [Tablón de anuncios](https://arenas.sedelectronica.es/board/).
- Captura: `https://arenas.sedelectronica.es/board/` respondió HTTP 200 el 2026-12-06. Gestiona publicó siete filas en la página, todas con enlace oficial `preview-document`. La página no expuso control «Mostrar más» ni una página siguiente; el lector compartido completó con 0 clics, 7 anuncios y `truncated=false`.
- La portada (`/info.0`) expuso tres anuncios recientes, todos presentes también en el tablón dedicado. Se trata de una vista parcial/duplicada y no se suma como fuente separada.
- Se recorrieron todas las filas visibles sin filtros temáticos, de categoría o fecha. Cada registro conserva el ID estable Gestiona, enlace de documento, título, fecha de publicación documentada, expediente, procedimiento, categoría y descripción cuando estaban presentes. La sede enlaza cada documento desde `preview-document`; esa vista permite ver y descargar el PDF publicado. Las fechas de fin no figuraban en las filas consultadas.
- Avisos capturados (categoría · fecha · expediente · procedimiento):
  - Anuncios · 2026-11-06 · 285/2026 · Procedimiento Genérico — modificación de ordenanza fiscal del tanatorio.
  - Anuncios · 2026-11-06 · 286/2026 · Procedimiento Genérico — modificación de ordenanza de caminos rurales.
  - Anuncios · 2026-11-06 · 286/2026 · Procedimiento Genérico — ordenanza de precio público para recarga eléctrica.
  - Anuncios · 2026-11-05 · 2/2021 · Licencias Urbanísticas — aprobación provisional de innovación del PGOU.
  - Anuncios · 2026-09-25 · 187/2026 · Fiestas — pliego de licitación de barras de la Feria de la Mula.
  - Bandos · 2026-08-21 · 240/2026 · Procedimiento Genérico — aviso sobre control del agua en casas rurales y viviendas turísticas.
  - Ayudas y Subvenciones · 2023-03-17 · 111/2023 · Genérico por Concurrencia Competitiva — publicación municipal de ayuda al IBI para placas solares.
- Captura viva con `municipio.anuncios_runner.update` guardada en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`: estado `ok`, siete anuncios, siete pendientes de clasificación, lectura completa. Se incluyen avisos no urbanísticos (bando, licitación y subvención).

## Otras listas y límites de alcance

- El enlace municipal [Portal de transparencia](https://arenas.sedelectronica.es/transparency) publica categorías documentales (incluye Normativa, Ayudas, Contratación y Urbanismo) y recuentos, pero es un catálogo de transparencia separado, no otro tablón ni un archivo de avisos. No se halló un archivo histórico del tablón en la sede; la página `/board/` solo mostró los siete registros indicados.
- [Perfil de contratante](https://arenas.sedelectronica.es/contractor-profile-list) es un servicio independiente de contratación; se registra como enlace útil, pero queda fuera de esta captura de anuncios municipales.
- La sede enlaza al [BOP de Málaga](https://www.bopmalaga.es/), que es el boletín provincial general y queda fuera de alcance. Un aviso del BOP que el Ayuntamiento volvió a publicar en su tablón sí se capturó en la fila de 2023, porque forma parte de la lista municipal.
- La Diputación aloja documentos del PGOU, por ejemplo [ordenanzas del PGOU de Arenas](https://static.malaga.es/municipios/subidas/descargas/archivos/4/4/227944/ars-ad-ordenanzas-municipales.pdf). Es documentación normativa de planeamiento, no un inventario municipal fiable de proyectos activos. La aprobación y publicación histórica del PGOU también consta en el [BOJA de 2011](https://www.juntadeandalucia.es/boja/2011/240/52). El anuncio de innovación del PGOU actualmente expuesto se cubre en el tablón municipal.

No se localizó otro tablón o archivo histórico municipal dedicado. La respuesta en vivo fue accesible y no dejó páginas fallidas; si la sede cambia el esquema de paginación o publica un archivo separado, deberá revisarse la cobertura.

## Planeamiento, licencias y agenda

No se identificó un feed municipal confiable de proyectos o actuaciones de planeamiento. La publicación de avisos urbanísticos se captura en el tablón como anuncios, mientras que los documentos del PGOU alojados por Diputación y BOJA son fuentes normativas/archivísticas, no feed de proyectos. Por ello `proyectos.enabled: false`. No se verificó un registro público de licencias concedidas: `licencias.enabled: false`. No se publica agenda municipal verificada: `schedule.enabled: false`. La geocodificación conserva `jitter_missing: false`.

## Pruebas

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_arenas` ejecutó 2 pruebas correctas: captura de un aviso no urbanístico y paginación del lector Gestiona con fixtures deterministas.
