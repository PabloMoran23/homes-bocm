# Benamocarra: fuentes y captura

## Tablón municipal

Fuente oficial principal: [Sede Electrónica de Benamocarra](https://benamocarra.sedelectronica.es/), cuyo enlace **Tablón de anuncios** lleva a [https://benamocarra.sedelectronica.es/board/](https://benamocarra.sedelectronica.es/board/). Es una sede Gestiona (`benamocarra.sedelectronica.es`); el manifest configura el lector compartido y no filtra por tema, categoría ni fecha.

Se revisaron la portada oficial y el tablón. Ambas exponen la misma lista, con tres anuncios. El lector compartido no encontró botón «Mostrar más» ni páginas adicionales: 0 clics, 3 avisos, `truncated=false` y `complete=true`. El enlace «Archivo» de la portada pertenece a «Administración general» y lleva a la identificación electrónica, no a un archivo público de anuncios. No se encontró una vista de archivo histórico del tablón. La lectura certifica la lista pública vigente que mostró la sede, no un histórico de avisos retirados.

Captura en vivo mediante `municipio.anuncios_runner.update`, con el directorio de salida fijado a `evidence/`, realizada el 2026-12-06 (UTC: 2026-12-05 23:17). Los tres avisos quedaron como `pendiente` para clasificación posterior:

| Fecha publicada | Título | Categoría | Procedimiento | Expediente | Enlace del documento |
| --- | --- | --- | --- | --- | --- |
| 2026-11-13 | ANUNCIO BOPMA APROBACION INICIAL ORDENANZA REGULADORA PRECIO PUBLICO PUNTOS DE RECARGA | Ordenanzas y reglamentos | Procedimiento Genérico | 24/2026 | [Vista oficial](https://benamocarra.sedelectronica.es/preview-document/febb6e19-7a1d-41ec-a2b4-9d1600eba20e) |
| 2026-11-11 | DECRETO 2026-0353 [APROBACION_DECRETO_FIRMA_ELECTRONICA] | Anuncios | Procedimiento Genérico | 808/2026 | [Vista oficial](https://benamocarra.sedelectronica.es/preview-document/c94a221d-686a-4cbe-b4b9-4fe10b77e749) |
| 2026-03-27 | ANUNCIO APROBACIÓN DEFINITIVA PRESUPUESTO | Presupuesto | Elaboración y Aprobación del Presupuesto | 784/2025 | [Vista oficial](https://benamocarra.sedelectronica.es/preview-document/569a3a73-8be9-48af-95d8-f284db50e10c) |

La sede también entrega descripción y UUID de documento. En las filas no se mostraron fecha de fin ni URL de adjunto aparte de la vista oficial del documento. Los avisos que mencionan su publicación en el BOPMA siguen capturados desde el tablón municipal. El [BOPMA](https://www.bopmalaga.es/) general y el [perfil de contratante](https://benamocarra.sedelectronica.es/contractor-profile-list) son canales distintos, no se suman como feeds independientes de anuncios del municipio.

## Planeamiento y proyectos

La Junta ofrece [SITUA/VITUA](https://www.juntadeandalucia.es/organismos/viviendajuventudyordenaciondelterritorio/areas/urbanismo/situa.html) y su [consulta de planeamiento](https://ws132.juntadeandalucia.es/situadifusion/pages/search2.jsf), con información autonómica sobre planeamiento vigente y en tramitación. El registro permite consultar instrumentos, pero no se verificó un feed municipal recurrente y extraíble para Benamocarra. La web municipal `https://www.benamocarra.es/` no respondió con contenido público utilizable durante la verificación (HTTP 202); no se identificó allí un inventario municipal de proyectos. Por esa razón `proyectos.enabled=false`, sin inventar geometrías ni expedientes. La información oficial de planeamiento disponible en [BOJA sobre el PGOU de Benamocarra](https://www.juntadeandalucia.es/boja/2011/115/45) es un acto individual publicado en el boletín autonómico, no un feed municipal para este flujo de proyectos ni un mirror del tablón.

No se verificó registro público municipal de licencias; `licencias.enabled=false`. `schedule.enabled=false` y `geocode.jitter_missing=false`.

## Pruebas

Con `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_benamocarra`: 3 pruebas correctas. Incluyen un aviso no urbanístico y paginación simulada para el lector compartido. La captura en vivo devolvió 3 filas, 0 clics y lista completa. Los artefactos de captura están en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.
