# Trijueque — investigación del tablón y feeds

## Resultado de cobertura

Captura pública y de solo lectura el **2026-12-06**. El lector unió dos fuentes oficiales municipales, sin filtrar por asunto:

| Fuente | Páginas consultadas | Avisos | Resultado |
|---|---:|---:|---|
| [Tablón de la sede electrónica (Gestiona)](https://trijueque.sedelectronica.es/board/) | 1 | 9 | HTTP 200; no mostró paginador «Mostrar más»; `clicks=0`, completo. |
| [Archivo Tablón de la web municipal](https://trijueque.es/index.php?id=10&view=category) | 1 índice + 3 fichas | 3 | Sin controles de paginación en el índice consultado; fichas y documentos accesibles. |
| **Unión capturada** | **5 páginas** | **12** | **12 IDs estables; `truncated=false`.** |

El resultado del paso `municipio.anuncios_runner.update` fue `status=ok`, `rows=12`, `truncated=false`. Los registros y el estado del paso se guardaron en [anuncios.jsonl](/home/pablo/.local/state/homes-luna-municipios/jobs/trijueque/1/workspace/evidence/anuncios.jsonl) y [anuncios_state.json](/home/pablo/.local/state/homes-luna-municipios/jobs/trijueque/1/workspace/evidence/anuncios_state.json). Las capturas marcan los anuncios como `pendiente` para clasificación posterior.

## Fuentes y metadatos observados

### Sede electrónica Gestiona

URL oficial: <https://trijueque.sedelectronica.es/board/>. El lector compartido Gestiona extrajo los nueve registros visibles, sin filtrar temas. Cada registro conserva título, expediente, procedimiento, categoría, descripción, fecha de publicación y URL oficial `preview-document`. La página no proporcionó fecha de fin ni enlaces de adjunto separados. No había paginación ni indicación de más filas en esta lectura.

Avisos y fechas que constaban explícitamente:

- 2026-12-04 — Anuncio BOP 04122026 N233 OEP 2026 (expediente 794/2026; Planificación y Ordenación de Personal; Anuncios).
- 2026-12-02 — Anuncio adjudicación Fim 2026 (689/2026; Contrataciones; Anuncios).
- 2026-11-26 — Anuncio concesión subvenciones 2026 2027 (586/2026; Concesión de Subvenciones; Anuncios).
- 2026-11-05 — 492 Anuncio BOP (492/2026; Disposiciones Normativas; Anuncios).
- 2026-11-05 — 728-Anuncio BOP (728/2026; Aprobación o Modificación de Ordenanza Fiscal Reguladora; Anuncios).
- 2026-11-04 — Anuncio web PUBLICIDAD SUBVENCIÓN (250/2025; Subvenciones Solicitadas a Otra Administración; Anuncios).
- 2026-09-24 — Bando Plan Astra (646/2026; Procedimiento Genérico; Bandos).
- 2026-07-30 — Bando colonias felinas (750/2025; Convenios; Anuncios).
- 2026-01-27 — Calendario fiscal SPR 2026 (49/2026; Calendario Fiscal; Anuncios).

### Archivo municipal

URL índice: <https://trijueque.es/index.php?id=10&view=category>. El índice enlaza tres fichas; se consultaron las fichas `id=103`, `id=102` e `id=101` y sus adjuntos PDF. Sus títulos y metadatos:

- [Adquisición suelo](https://trijueque.es/index.php?view=article&id=103%3Aadquisicion-suelo&catid=10) — fecha de publicación que muestra el CMS: 2024-12-02; adjunto [Publicación BOP 19/11/12024](https://trijueque.es/images/tablon/SwMxWWwkKzvjlkYGh4paJkgvxamAplD8NSMYk_Z13sXiL3e7a43CVJRObFg7hRlKvoe2nLZDljNiSatiLZ9jpmxBcahb6P1Bdm4H3A-xDMwQ-PTOEtBO92FdzxQkCXRSDSwV0qXrz_GMojA_x3Fz2y8Mw-H0CjB4Ak1SYLjEBz0.pdf).
- [Nombramiento auxiliar administrativo](https://trijueque.es/index.php?view=article&id=102%3Anombramiento-auxiliar-administrativo&catid=10) — fecha de publicación que muestra el CMS: 2024-12-02; adjunto [Resolución de alcaldía](https://trijueque.es/images/tablon/SwMxWWwkKzvjlkYGh4paJtrhzk5X1DEL0jTqwWg5jXwZ0y0hDT0vGxbTVNEEiphZX4Y4moON_Q126yMeiaKPu2xBcahb6P1Bdm4H3A-xDMwQ-PTOEtBO92FdzxQkCXRSDSwV0qXrz_GMojA_x3Fz2y8Mw-H0CjB4Ak1SYLjEBz0.pdf).
- [Aprobación definitiva del presupuesto](https://trijueque.es/index.php?view=article&id=101%3Aaprobacion-definitiva-del-presupuesto&catid=10) — fecha de publicación que muestra el CMS: 2024-12-02; adjunto [Publicación BOP 23/10/12024](https://trijueque.es/images/tablon/SwMxWWwkKzvjlkYGh4paJpDPVF-Q51eTjgX40-I2jyxCWe_abkgk-4tvllfFppyIB2T1eCKPoiUcFk8gcN31SGxBcahb6P1Bdm4H3A-xDMwQ-PTOEtBO92FdzxQkCXRSDSwV0qXrz_GMojA_x3Fz2y8Mw-H0CjB4Ak1SYLjEBz0.pdf).

Las leyendas de dos adjuntos contienen cadenas de fecha malformadas (`19/11/12024`, `23/10/12024`); no se trataron como fechas ni se normalizaron. La categoría disponible en las fichas es «Tablón»; no publican procedimiento ni expediente en los metadatos capturados.

## Límites y feeds relacionados

- No se identificó un espejo municipal dedicado alojado por la Diputación. El [Boletín Oficial de la Provincia de Guadalajara](https://boletin.dguadalajara.es/) es una publicación provincial general; queda fuera del conjunto municipal. Las dos publicaciones municipales enlazadas desde el archivo se conservan como adjuntos del propio tablón.
- La sede expone un [perfil de contratante](https://trijueque.sedelectronica.es/). No se incorpora como feed independiente de contratación; los anuncios de contratación que aparecen en el tablón sí se capturan.
- La web municipal expone el archivo Tablón descrito arriba, pero no se verificó un inventario oficial fiable de planeamiento/proyectos. Por ello `proyectos.enabled=false`; el tablón sigue capturando avisos urbanísticos si se publican. No se halló un feed municipal de licencias. No se inventan coordenadas; `geocode.jitter_missing=false`.
- Sin cobertura configurada para licencias ni calendario de actos (`licencias.enabled=false`, `schedule.enabled=false`).

## Validación

Comando: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_trijueque` — 4 tests, todos pasan. Incluyen un aviso de empleo (no urbanístico), paginación de Gestiona con páginas simuladas y paginación del archivo municipal con fichas y adjuntos.
