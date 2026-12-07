# Baños de la Encina: fuentes y captura

## Anuncios municipales

- Fuente oficial capturada: [tablón de anuncios de la sede electrónica](https://banosdelaencina.sedelectronica.es/board/).
- La sede identifica el tablón de anuncios como un servicio municipal y cada fila enlaza al documento de la sede en `https://banosdelaencina.sedelectronica.es/preview-document/<UUID>`.
- Plataforma Gestiona; se configura `anuncios.enabled: true` y `anuncios.board_url` y se usa `municipio.gestiona_board.read_board`, que conserva categoría, procedimiento y metadatos originales sin filtrar por materia.
- Comprobé los controles del tablón: ofrece “Mostrar más” paginado por sesión y búsqueda, pero no expone un enlace separado a un archivo histórico ni un listado público de edictos archivados. La búsqueda no se presenta como un feed enumerado, así que no la traté como un archivo recuperable. La sede del ayuntamiento es la cobertura disponible; no se encontró una réplica municipal adicional.
- El BOP de Jaén es un boletín provincial general, no un tablón municipal dedicado. No se incorpora como feed y su omisión no limita la cobertura del tablón municipal. Enlace útil: [BOP Jaén](https://bop.dipujaen.es/).

## Captura local

Captura final ejecutada mediante `municipio.anuncios_runner.update` con `manifest._output_dir` establecido en `evidence/`, el 2026-12-06. Resultado `ok`, `complete: true`, 17 anuncios y 1 clic en “Mostrar más”; se visitaron 2 páginas/respuestas: la URL del tablón y una respuesta Wicket de continuación ligada a la sesión. No hubo truncamiento ni páginas fallidas. Los archivos de evidencia local son `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

| Metadato de origen | Registros disponibles |
| --- | ---: |
| Título y URL de documento | 17/17 |
| Fecha de publicación explícita | 17/17 |
| Fecha de fin explícita | 0/17 |
| Expediente | 17/17 |
| Procedimiento original | 17/17 |
| Categoría original | 17/17 |
| Descripción | 17/17 |
| UUID del documento | 17/17 |

Las fechas de publicación observadas abarcan de `2025-01-02` a `2026-11-23`. Categorías publicadas: “Empleo Público” (10), “Ayudas y Subvenciones” (6) y “Anuncios” (1). Los 17 registros quedan con `clase: pendiente`; no se filtraron anuncios por tema. La URL de documento es el enlace público de vista previa que proporciona cada fila. No se inventan fechas de fin ni enlaces de adjuntos no expuestos en el tablón.

## Planeamiento y otros flujos

No encontré un feed fiable y enumerable de expedientes de planeamiento para producir proyectos. La web oficial publica noticias sobre la elaboración del PBOM, pero no un registro de proyectos ni un archivo de sus documentos por expediente; por eso `proyectos.enabled: false`. Referencias municipales informativas: [impulso a la ordenación urbanística](https://www.banosdelaencina.es/impulso-a-la-ordenacion-urbanistica-y-la-proteccion-del-patrimonio-historico-de-banos/) y [participación para elaborar el PBOM](https://www.banosdelaencina.es/el-ayuntamiento-inicia-la-participacion-ciudadana-para-elaborar-el-nuevo-plan-basico-de-ordenacion-municipal/). Los anuncios urbanísticos que se publiquen en el tablón sí entran en la captura general.

`licencias.enabled`, `schedule.enabled` y `geocode.jitter_missing` quedan desactivados: no se verificó un registro público fiable de licencias, una agenda oficial pertinente ni geometrías para las que se necesite jitter.
