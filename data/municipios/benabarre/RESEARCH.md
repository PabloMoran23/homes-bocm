# Benabarre — INE 22053

Verificado el 2026-12-06. La captura incluye el tablón vigente de la sede
electrónica y las dos listas históricas municipales de la web oficial.

## Fuentes de anuncios

- [Tablón de la Sede Electrónica de Benabarre](https://benabarre.sedelectronica.es/board/)
  (Gestiona). El listado se muestra con `Todos`; se leyó mediante
  `municipio.gestiona_board.read_board`, sin filtros de categoría, texto ni fecha.
  Visita en vivo: 1 página inicial, 0 clics AJAX y 2 anuncios; no había control
  «Mostrar más» en la respuesta. IDs UUID estables, URLs preview oficiales,
  fechas de publicación, expediente, procedimiento, categoría y descripción.
- [Tablón de anuncios municipal](https://www.benabarre.es/tabl%C3%B3n-de-anuncios)
  y [Bandos](https://www.benabarre.es/sala-de-prensa). Ambas listas Liferay
  muestran los mismos 3 documentos (IDs 7171930, 7171898 y 1591751). Se recorrió
  1 página en cada lista y se abrieron sus 3 detalles en cada fuente; no exponen
  paginación. Los IDs basados en el identificador de contenido deduplican los
  espejos entre ambas listas. Dos anuncios enlazan PDFs municipales.
- Se comprobó también el [tablón del Instituto Municipal de Servicios
  Asistenciales y Residencia de Mayores](https://residenciabenabarre.sedelectronica.es/board/).
  La respuesta oficial declara «No se han encontrado elementos». Es una sede de
  un organismo autónomo diferente, no una réplica del tablón del Ayuntamiento,
  por lo que queda fuera de esta captura municipal.

Resultado del lector: **5 anuncios únicos**, `status=ok`, `truncated=false`,
`anuncios_state.complete=true`. Recorrido de la captura: 1 página Gestiona,
2 páginas de lista Liferay y 6 visitas a detalles Liferay (3 documentos en cada
espejo); el segundo espejo duplica documentos y no añade filas. No hubo errores,
bucles ni topes. Las páginas HTML consultadas y el JSONL/estado se conservan en
`evidence/source-pages/` y `evidence/`.

### Filas capturadas y metadatos fuente

| Fecha de publicación | Título | Exp. | Categoría | Procedimiento | Adjuntos |
| --- | --- | --- | --- | --- | --- |
| 2026-11-20 | CARTEL PUBLICIDAD TALUD | 424/2026 | Anuncios | Procedimiento Genérico | URL preview del documento |
| 2026-11-10 | PUBLICIDAD SUBVENCION DPH PARA DOTACION BIBLIOGRAFICA | 106/2026 | Anuncios | Subvenciones Solicitadas a Otra Administración | URL preview del documento |
| 2022-02-26 | Aprobación inicial presupuesto municipal 2022 | — | Ayuntamiento | — | PDF de publicación del presupuesto |
| 2022-02-26 | Anuncio Pleno | — | Ayuntamiento | — | PDF del anuncio de pleno |
| 2009-11-26 | Actualización de contenidos de la página web | — | Tablón de anuncios | — | — |

Las fechas de la tabla son las que muestran las listas. Los detalles de 2022
indican sesión plenaria el 2022-02-10; esa fecha de sesión no sustituye la fecha
de publicación. En las entradas Liferay no se publican campos independientes de
expediente o procedimiento, así que quedan vacíos; se conservan las categorías
CMS que la lista muestra. Los enlaces a los dos PDF y las descripciones están en
los registros JSONL. Las cinco filas quedan
`pendiente` para clasificación posterior.

El [BOP de Huesca](https://www.boa.aragon.es/) y la Plataforma de Contratación
del Sector Público son publicaciones/servicios generales e independientes,
fuera de esta captura del tablón municipal. Se pueden usar como fuentes
complementarias, pero su ausencia no hace incompleto el resultado municipal.

## Planeamiento, licencias y horario

La web municipal enlaza [Urbanismo y obras](https://www.benabarre.es/urbanismo-y-obras)
y [PGOU](https://www.benabarre.es/pgou), pero no expone en esas páginas un
inventario de expedientes de planeamiento en curso ni un feed consultable; la
página PGOU revisada no ofrece contenido de expedientes. El Gobierno de Aragón
mantiene información de planeamiento (por ejemplo, el [Sistema de Información
Urbanística de Aragón](https://idearagon.aragon.es/inventarioSIUa/)), pero no se
ha verificado allí un feed municipal completo y vigente que permita generar un
inventario de proyectos de Benabarre. Por ello `proyectos.enabled=false`;
planeamiento y anuncios de urbanismo siguen cubiertos por el tablón general.
No se localizó un registro fiable de licencias concedidas:
`licencias.enabled=false`. `schedule.enabled=false` y
`geocode.jitter_missing=false`.

## Validación y evidencia

Pruebas deterministas: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_benabarre`
(3 pruebas OK: aviso no urbanístico, recorrido de página 2 y deduplicación de
espejos). Captura local ejecutada con `municipio.anuncios_runner.update` y
`manifest._output_dir=evidence/`; estado completo, 5 filas.

Las páginas fuente conservadas incluyen el tablón Gestiona, ambas listas
municipales, los tres detalles de anuncios, el tablón vacío del organismo
autónomo, el mapa web, Urbanismo y PGOU. No se escribieron sitios externos.
