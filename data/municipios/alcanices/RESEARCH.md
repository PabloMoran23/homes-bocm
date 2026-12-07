# Alcañices (49003): fuentes y cobertura

## Tablón municipal

Fuente oficial: [tablón de anuncios de la sede electrónica de Alcañices](https://alcanices.sedelectronica.es/board/), una sede esPublico Gestiona. El manifest activa `anuncios.enabled` y fija esta URL; el lector compartido Gestiona conserva categoría, procedimiento, expediente, descripción, fecha publicada, URL de documento e ID estable de cada fila.

Captura local realizada el **2026-12-06** mediante `municipio.anuncios_runner.update`, con `manifest._output_dir` apuntando a `evidence/`:

- Páginas HTML consultadas: 1 (`/board/`); llamadas de paginación «Más publicaciones»: 0.
- Avisos: 2; `truncated: false`, `complete: true` en `evidence/anuncios_state.json`.
- Fechas publicadas: 2026-11-16 y 2025-01-09. El tablón no ofrece un archivo ni una lista histórica adicional en la respuesta pública actual.
- Respuesta original conservada en `evidence/tablon.html`; las dos filas normalizadas están en `evidence/anuncios.jsonl`.

| Título | Publicación | Expediente | Categoría | Procedimiento | Documento |
|---|---|---|---|---|---|
| BOP Juez de Paz Sustituto | 2026-11-16 | 418/2026 | Anuncios | Juzgado de Paz | [Vista oficial](https://alcanices.sedelectronica.es/preview-document/1f3f9c10-ef24-4c84-b0e3-4b45d81d23b5) |
| LISTA | 2025-01-09 | 6/2025 | Anuncios | Procedimiento Genérico | [Vista oficial](https://alcanices.sedelectronica.es/preview-document/bbf57111-6f84-4864-a4fd-eb565edd32ca) |

Los dos avisos se conservan con clasificación `pendiente`; no se filtraron por tema. La página municipal enlazada desde la sede, [aytoalcanices.org](https://www.aytoalcanices.org/), devolvió HTTP 403 a la lectura pública directa. No se encontró allí un tablón alternativo verificable. Se comprobó como alternativa oficial el tablón de la sede, que sí respondió anónimamente. El BOP de Zamora publica avisos municipales, pero es un boletín provincial general, no un espejo municipal dedicado, por lo que queda fuera de esta captura.

## Planeamiento (salida de proyectos)

El [Archivo de Planeamiento Urbanístico y Ordenación del Territorio de Castilla y León (PLAU)](https://servicios.jcyl.es/PlanPublica/searchVPubDocMuniPlau.do?blnfoPublica=N&provincia=49&municipio=003) es la fuente oficial pública y mantiene una página municipal por código INE. La lectura completa de esa página devolvió **7 instrumentos**, todos preservados en `evidence/proyectos.jsonl`; no hay paginación para este resultado. El PLAU indica fechas de publicación y de acuerdo, y ofrece para cada registro la ficha documental por `cDocId`. No expone geometría por expediente; por eso no se inventan coordenadas y `publication_ready` queda en `false`.

La respuesta fuente se conserva en `evidence/plau.html`.

| Código PLAU | Instrumento | Publicación | Acuerdo |
|---|---|---|---|
| PU:PP | PLAN PARCIAL DEL SECTOR URBANIZABLE SAU 3. ACTUAL SECTOR S.2 | 2007-02-28 | 2007-02-01 |
| PU:PP | PLAN PARCIAL SAU-1, SECTOR 122 NORTE. ACTUAL SECTOR S.1 | 2011-03-28 | 2009-09-18 |
| PU:PP | MODIFICACIÓN PUNTUAL DEL PLAN PARCIAL SAU-1. ACTUAL SECTOR S.1 | 2014-09-08 | 2014-03-19 |
| GU:PAU | PROYECTO DE ACTUACIÓN Y REPARCELACIÓN DEL PLAN PARCIAL SAU.1, (SECTOR 122 NORTE) | 2016-11-16 | 2016-10-24 |
| GU:PAU | PROYECTO DE ACTUACIÓN DE LA UA SURD.OD.1 DEL POLÍGONO INDUSTRIAL | 2019-08-27 | 2019-08-20 |
| PU:ED | ESTUDIO DE DETALLE EN LA CALLE DE LA HERRADURA, 16, 18 Y 18A REFERIDO A IMPLANTACIÓN DE EQUIPAMIENTO COMERCIAL. | 2020-10-15 | 2020-09-28 |
| PU:NUM | NORMAS URBANÍSTICAS MUNICIPALES. | 2025-05-08 | 2025-04-03 |

## Otras fuentes y alcance

- También se revisó el [portal de transparencia de la sede](https://alcanices.sedelectronica.es/transparency): organiza documentos por ocho apartados (institucional, normativa, económica, ayudas, patrimonio, contratación, urbanismo y atención ciudadana), no ofrece una segunda lista de anuncios ni archivo del tablón. Su respuesta se conserva en `evidence/transparencia.html`.
- La sede enlaza con la web municipal, Diputación, Junta, transparencia y perfil de contratante. La ficha de Alcañices en la [Diputación de Zamora](https://www.diputaciondezamora.es/opencms/provincia/nuestros-ayuntamientos/detalle-municipio/Alcanices/) enlaza con la sede municipal; no se encontró un tablón municipal duplicado alojado por la Diputación.
- El [Boletín Oficial de la Provincia de Zamora](https://www.diputaciondezamora.es/opencms/export/sites/dipu-zamora/servicios/BOP/.Archivos/documentos/BOP/2026/20260330-40.pdf) es útil como fuente de avisos y anuncios legales municipales, pero se trata de un número del BOP general, no de un espejo o archivo dedicado exclusivamente a Alcañices. No forma parte de este alcance.
- No se verificó un registro público municipal de licencias concedidas; `licencias.enabled` permanece en `false`. El PLAU sí es una fuente verificable de planeamiento y se conserva en la salida de proyectos.

## Verificación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_alcanices` terminó con 3 pruebas correctas. Las pruebas cubren un aviso no urbanístico, la lectura paginada de varias páginas y el parseo de fechas/identidad del PLAU. La captura real del tablón produjo 2 avisos y el parser del PLAU produjo 7 registros.
