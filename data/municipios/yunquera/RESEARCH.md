# Yunquera (INE 29100) — fuentes y captura

## Anuncios oficiales

Fuente principal: [Tablón de anuncios de la sede electrónica de Yunquera](https://yunquera.sedelectronica.es/board/), plataforma Gestiona. Se utiliza el lector compartido `municipio.gestiona_board`; el tablón entrega una lista paginada mediante «Mostrar más» cuando hay más resultados. La sede consultada no mostró una sección de archivo histórico independiente ni otra lista municipal de anuncios. El sitio municipal [yunquera.es](https://www.yunquera.es/) y su página de [Gobierno abierto y transparencia](https://www.yunquera.es/gobierno-abierto) sirven como enlaces informativos; no se verificó allí un tablón municipal adicional con publicaciones distintas.

No se incorpora el BOP de Málaga general ni la plataforma de contratación como feed: son servicios de publicación separados, no espejos dedicados del tablón municipal.

## Captura en vivo

Captura ejecutada con `municipio.anuncios_runner.update` el 2026-12-06. URL de lista visitada: `https://yunquera.sedelectronica.es/board/`; páginas consultadas: 1 (primera carga), llamadas de paginación: 0. Resultado: 2 anuncios, `truncated=false`, estado `complete=true`, ambos marcados `pendiente` para clasificación posterior. Los registros completos y el estado están preservados en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

Metadatos observados:

| Título publicado | Fecha de publicación | Expediente | Procedimiento | Categoría original |
|---|---|---|---|---|
| ANUNCIO TABLÓN ACUERDO DE PLENO | 2026-12-02 | 712/2025 | Declaraciones Responsables o Comunicaciones de Actividad | Anuncios |
| ANUNCIO CONVOCATORIA AYUDA POR NACIMIENTO_ NACIDOS 2025 | 2026-11-23 | 1452/2026 | Concesión de Subvenciones | Ayudas y Subvenciones |

Ambos tienen descripción y URL pública individual de documento en el JSONL. La lista se capturó completa según la terminación normal del lector Gestiona; no se detectó una página adicional. La captura describe los anuncios expuestos al momento de lectura, no un archivo retrospectivo.

## Planeamiento y otros datos

No se verificó un feed municipal confiable y estructurado de expedientes de planeamiento; la página de anuncios es un tablón general y no constituye tal feed. Por ello `proyectos.enabled=false`. `licencias.enabled=false` y `schedule.enabled=false`; no se confirmó un registro público adecuado para esos conjuntos. No se asignaron coordenadas.

Prueba local: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_yunquera` — 2 pruebas correctas, incluyendo un anuncio no urbanístico y paginación con deduplicación.
