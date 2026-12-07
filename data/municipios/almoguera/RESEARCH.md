# Almoguera — fuentes y captura

Revisión y captura en vivo: **2026-12-06**. Municipio: Almoguera, Guadalajara
(INE **19021**).

## Anuncios oficiales

- **Tablón municipal**: [https://almoguera.sedelectronica.es/board/](https://almoguera.sedelectronica.es/board/)
  en la sede oficial Gestiona. Se leyó la lista completa con el lector compartido
  `municipio.gestiona_board.read_board`; la respuesta tenía tres anuncios y no
  ofrecía el botón AJAX «Mostrar más» en esta lectura. Resultado del runner:
  `status=ok`, 3 filas, 0 clics, `truncated=false` (`complete=true`). No se aplicó
  filtro de tema, categoría ni fecha. Los tres registros conservan el UUID del
  documento, título, URL de previsualización, expediente, procedimiento,
  categoría, descripción y fecha publicada que expone la tabla. No se mostró
  fecha de fin.
- **Inicio de la sede**: [https://almoguera.sedelectronica.es/info.0](https://almoguera.sedelectronica.es/info.0)
  muestra los mismos tres anuncios recientes y «Más publicaciones» enlaza al
  tablón `/board`; no es una lista adicional. Su enlace «Archivo» redirige sin
  autenticación a la pantalla de identificación electrónica. No se observó en
  esa pantalla un archivo público de anuncios; por tanto no se trató como feed
  público separado ni se afirma cobertura histórica de anuncios ya retirados.
- La sede no expuso una gaceta municipal ni réplica dedicada alojada por otra
  administración. El **BOP de Guadalajara** ([https://boletin.dguadalajara.es/](https://boletin.dguadalajara.es/))
  es el boletín provincial general y queda fuera de esta captura. Sus avisos
  municipales publicados también se capturan cuando el Ayuntamiento los replica
  en su tablón.

## Filas observadas

| Fecha publicada | Título | Expediente | Procedimiento | Categoría |
| --- | --- | --- | --- | --- |
| 2026-11-30 | VALORACION FINAL CONCURSO ESTABILIZACION PLAZAS AYUDA A DOMICILIO | 169/2022 | Selecciones de Personal y Provisiones de Puestos | Anuncios |
| 2026-11-18 | PUBLICACION BOP ANUNCIO APROBACIÓN INICIAL | 674/2026 | Aprobación o Modificación de Ordenanza Fiscal Reguladora | Anuncios |
| 2026-11-05 | ANUNCIO BOP APROBACION INICIAL MODIFICACION ORDENANZA AYUDAS DE ESTUDIO | 723/2026 | Disposiciones Normativas | Anuncios |

La primera fila es una convocatoria/proceso de empleo, fuera de urbanismo, y se
incluye igual que el resto. Los adjuntos pueden abrirse desde los enlaces
oficiales de previsualización incluidos en `evidence/anuncios.jsonl`; la tabla
del tablón no expone enlaces de adjuntos separados.

## Planeamiento y proyectos

- Sitio municipal: [https://aytoalmoguera.es/](https://aytoalmoguera.es/).
  Se revisaron las páginas y noticias publicadas disponibles en su WordPress
  público (37 páginas y 28 entradas al consultar el API público), además de la
  portada y enlaces visibles. No se encontró un inventario o feed municipal
  fiable de planeamiento/proyectos con actuaciones individualizadas y fechas.
- La página de la corporación menciona urbanismo entre las responsabilidades
  de una concejalía, pero no publica un registro de actuaciones. La fuente
  regional JCCM y el BOP provincial publican expedientes de varios municipios,
  no son feeds municipales dedicados de Almoguera.
- Por esa falta de feed fiable, `proyectos.enabled=false`. `licencias.enabled`
  y `schedule.enabled` también quedan desactivados; no se verificó un registro
  público fiable de licencias ni una programación municipal. `jitter_missing`
  permanece en `false`.

## Validación reproducible

- `python -m unittest municipio.test_almoguera`: 2 pruebas correctas. Cubren
  metadata de un anuncio de empleo no urbanístico y paginación simulada del
  lector Gestiona entre dos páginas, con deduplicación y fin confirmado.
- La captura solicitada con `municipio.anuncios_runner.update` escribió
  `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`; los tres anuncios
  quedaron con `clase=pendiente` para clasificación posterior.
