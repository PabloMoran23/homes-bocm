# Cabanas — INE 15015

Verificación en vivo: 2026-12-05. Las publicaciones se capturan sin filtrar
por materia y quedan pendientes de clasificación en el flujo común.

## Fuentes oficiales incluidas

- [Taboleiro de anuncios de la Sede Electrónica de Cabanas](https://cabanas.sedelectronica.gal/board/)
  — Gestiona público. La página ofreció 3 anuncios y no mostró control de carga
  adicional. `municipio.gestiona_board.read_board` recorrió 1 página, 0 clics y
  terminó sin truncamiento. Conserva el UUID del documento en un ID `gestiona-`
  estable, su URL pública de vista previa y los metadatos publicados: título,
  expediente, procedimiento, categoría, descripción y fecha de publicación.
  Fechas observadas: 2025-01-13, 2026-11-13 y 2026-12-03. No se publica fecha
  de fin ni enlaces de adjuntos separados en las filas del tablón. La fecha más
  reciente corresponde a una ayuda escolar; también se conservan una disposición
  normativa y un listado de candidatos, sin seleccionar por categoría.
- [Arquivo municipal de Bandos](https://cabanas.gal/bandos/) y su API oficial
  [WordPress, categoría Bandos](https://cabanas.gal/wp-json/wp/v2/posts?categories=42&per_page=50&page=1)
  — fuente histórica municipal adicional. La categoría se verificó en el
  [catálogo oficial de categorías](https://cabanas.gal/wp-json/wp/v2/categories?slug=bandos)
  (ID 42, slug `bandos`, 7 entradas). Se consultó 1 página de 50 elementos;
  `X-WP-Total: 7` y `X-WP-TotalPages: 1` confirman que se obtuvieron las 7
  entradas. Se conservan el ID de post estable, título, URL canónica, fecha
  explícita, categoría, texto y enlaces HTTP(S) de adjuntos presentes en el
  contenido (5 de las 7 entradas tenían enlaces de adjuntos). Fechas observadas:
  2019-12-26 a 2021-01-15. Esta es una sección
  temática de bandos, no sustituye al tablón general de Gestiona.

La captura de `anuncios_runner.update` guardada en `evidence/` devolvió 10 filas,
`complete: true`, sin fallo ni truncamiento; son 3 anuncios del tablón y 7
entradas del archivo. Cada fuente mantiene su prefijo de ID y `fuente_original`;
el runner marca la procedencia común como `tablon_municipal`. No se deducen
fechas de aprobación a partir de modificaciones del CMS ni se generan fechas de
fin ausentes.

## Límites y enlaces relacionados

La [página municipal sobre la sede](https://cabanas.gal/sede-electronica/)
identifica la sede como lugar de publicación de convocatorias y otros anuncios.
Se revisó el directorio provincial de sedes de entidades locales; no se encontró
en él otro espejo dedicado del tablón de Cabanas. No se ha consultado una sesión
autenticada ni se han sorteado controles de acceso.

El [BOP de A Coruña](https://bop.dacoruna.gal/bopportal/accesoBusqueda) publica
anuncios de múltiples administraciones y ofrece búsqueda desde 2009, pero es un
boletín provincial general, no un archivo municipal dedicado; queda fuera de esta
captura. También quedan fuera los servicios independientes de contratación. La
ausencia de esos canales no se considera un fallo del tablón municipal.

No se verificó un feed fiable de proyectos de planeamiento individual. La página
municipal del PXOM aporta documentación del plan, no un registro actualizado de
proyectos. Por eso `proyectos.enabled` permanece en `false`; licencias y agenda
también están desactivadas, y no se inventan coordenadas (`geocode.jitter_missing:
false`).

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_cabanas`
ejecuta 2 pruebas: preservación de un bando no urbanístico y recorrido de dos
páginas del archivo. La captura en vivo se ejecutó con
`municipio.anuncios_runner.update` usando `manifest._output_dir = evidence/`.
