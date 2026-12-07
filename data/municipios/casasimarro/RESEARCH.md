# Casasimarro: fuentes y cobertura

## Anuncios oficiales

- Tablón principal: <https://casasimarro.sedelectronica.es/board/>. Es el tablón de la sede electrónica municipal, servido por Gestiona. Se utiliza `municipio.gestiona_board.read_board`; la captura conserva todos los registros listados, sin filtrar por materia, categoría ni fecha. IDs `gestiona-` estables del lector incluyen el host de la sede y el identificador de documento.
- Acceso municipal al tablón: <https://casasimarro.sedelectronica.es/>. La portada de la sede expone una muestra y el control «Más publicaciones».
- Página de información consultada: <https://casasimarro.sedelectronica.es/info.0>. Expone tres anuncios recientes y «Más publicaciones»; son una muestra del mismo tablón, no una fuente separada.
- Réplica municipal alojada por la Diputación de Cuenca: <https://casasimarro.dipucuenca.es/index.php/joomla/2014-01-17-01-10-07>. El módulo titulado «Tablón de Anuncios» contiene un iframe cuyo `src` es `https://casasimarro.sedelectronica.es/info.0`; por tanto duplica la muestra de la sede y no añade una lista distinta. La página de inicio de la Diputación también enlaza al perfil de contratación. Ese servicio de contratación independiente queda fuera de esta captura.
- No se encontró un archivo histórico público separado en las páginas municipales y en la réplica inspeccionadas. La captura cubre el listado que Gestiona publica actualmente en el tablón, no anuncios retirados que el sitio no expone.

## Captura y campos

Lectura en vivo de `https://casasimarro.sedelectronica.es/board/` mediante `municipio.anuncios_runner.update` el 2026-12-05 UTC: 13 anuncios, una petición de paginación «Más publicaciones», `truncated=false` y `complete=true`. El board y la respuesta AJAX se leyeron públicamente. No hubo páginas fallidas ni límite alcanzado.

Los 13 registros tienen título, URL pública de vista previa del documento, expediente, categoría original, procedimiento original, descripción y fecha explícita de publicación. Ninguno muestra fecha de fin. Las fechas publicadas abarcan de 2025-01-29 a 2026-11-30. Las categorías presentes en esta lectura son «Anuncios» y «Empleo Público»; entre los procedimientos figuran selección de personal, contrataciones, participación ciudadana, calendario fiscal y planeamiento general. Se conservó, por ejemplo, el anuncio de empleo `https://casasimarro.sedelectronica.es/preview-document/52e41cb0-4107-4d1b-b8ab-33cd4421a8d5` y el anuncio no urbanístico de candidaturas a jurado `https://casasimarro.sedelectronica.es/preview-document/3a7b8275-5c58-455c-8070-9450ef048cd0`.

El registro en `evidence/anuncios.jsonl` contiene las 13 filas pendientes de clasificación; `evidence/anuncios_state.json` acredita la lectura completa. Las URL de vista previa son los enlaces documentales que publica la tabla. No se generaron fechas de fin ni se añadieron datos no expuestos por la fuente.

## Planeamiento, licencias y otros feeds

La sede ofrece trámites de Urbanismo y Vivienda, pero no se verificó un inventario oficial de proyectos/instrumentos en curso o un registro público fiable de licencias concedidas. Por eso `proyectos.enabled=false` y `licencias.enabled=false`. Los avisos de planeamiento que se publiquen en el tablón sí quedan dentro de la captura general de anuncios. El BOP general de Cuenca y el perfil independiente de contratación no se presentan como feeds municipales omitidos. `schedule.enabled=false` y `geocode.jitter_missing=false`.
