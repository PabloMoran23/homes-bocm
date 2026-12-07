# Trazo — INE 15086

Verificado en vivo el 2026-12-06. La captura principal es el tablón oficial de
la sede electrónica municipal, publicado en la plataforma de administración
electrónica de la Diputación da Coruña. La lectura no aplica filtros temáticos,
categorías ni fechas. Los anuncios nuevos quedan `pendiente` para clasificación
posterior.

## Tablón municipal

- [Tablón municipal en castellano](https://sede.concellodetrazo.es/sxc/es/informacion/tablon/index.html)
  — HTTP 200; página 1, 10 avisos.
- [Página 2 del tablón](https://sede.concellodetrazo.es/sxc/es/informacion/tablon/index.html?page=2)
  — HTTP 200; 7 avisos, incluidos los archivos de 2025 y 2022.
- [Página 3 del tablón](https://sede.concellodetrazo.es/sxc/es/informacion/tablon/index.html?page=3)
  — HTTP 200; página oficial del tablón sin avisos. La paginación expone las
  páginas 1–3; no se encontró un selector o archivo anual adicional.
- [Taboleiro municipal en galego](https://sede.concellodetrazo.es/sxc/gl/informacion/tablon/index.html)
  — HTTP 200. Se comprobaron también sus tres páginas: las mismas 17 identidades
  `ANUNCIO_PROG_*` que la versión castellana. Es el espejo lingüístico de esos
  avisos y no añade documentos distintos.
- [Sede electrónica municipal](https://sede.concellodetrazo.es/sxc/es/)
  enlaza el tablón y mantiene el servicio separado “Perfil del contratante”. El
  BOP general y ese perfil de contratación no son este tablón y no se mezclan en
  la captura.

La lectura del 2026-12-06 recorrió las tres páginas castellanas y las 17 páginas
individuales enlazadas; 20 solicitudes en total. Las páginas individuales
siguen el patrón
`https://sede.concellodetrazo.es/sxc/es/informacion/tablon/{año}/ANUNCIO_PROG_{id}.html`.
IDs recogidos: `20261202133000109`, `20261103150000165`, `20261014133006112`,
`20261009113014439`, `20261009113006224`, `20261006150000178`,
`20261006143015039`, `20261006103000120`, `20261005150006150`,
`20261005093015675`, `20260930143021369`, `20260930143012862`,
`20260429120010345`, `20260331110000070`, `20260327123000067`,
`20250421130000222` y `20220513140000111`.

Resultado: 17 avisos, captura completa (`truncated: false`), 17/17 con fecha,
expediente y al menos un enlace adjunto. Fechas publicadas: 2022-05-13 a
2026-12-02. Categorías originales: `EMPREGO` (8), `SERVIZOS SOCIAIS` (4),
`SERVICIOS SOCIALES` (2), `Empleo` (2) y `Urbanismo` (1). Se conserva categoría,
título/resumen del listado, fecha, expediente y enlaces de adjuntos disponibles;
las páginas no publican un campo de procedimiento separado. Un anuncio de
servicios sociales y el aviso de urbanismo de 2022 aparecen en la captura,
confirmando que no se filtra por tema. No se hallaron páginas fallidas ni bucles.

## Planeamiento / proyectos

- El [Portal de Transparencia de Trazo](https://sede.concellodetrazo.es/sxc/es/portal_transparencia)
  enlaza “Planes y Proyectos” directamente con el [inventario municipal SIOTUGA
  de Trazo](https://siotuga.xunta.gal/siotuga/inventario?inv=1&idconcello=15086),
  un servicio oficial de la Xunta de Galicia.
- El inventario público se consultó con INE `15086`. La API pública devolvió un
  Plan Xeral de Ordenación Municipal vigente y un registro histórico; las clases
  de planeamiento de desarrollo y delimitación no devolvieron registros.
- El registro vigente es “PLAN XERAL DE ORDENACIÓN MUNICIPAL DO CONCELLO DE
  TRAZO”, aprobación definitiva 2017-10-26, publicación DOG 2017-11-22 y BOP
  2017-12-07. El histórico “PLAN XERAL DE ORDENACIÓN MUNICIPAL” tiene aprobación
  2000-06-17, DOG 2000-08-10 y BOP 2000-07-28. Esas fechas proceden del inventario,
  no de la fecha de captura.
- Se emitieron 2 registros en `evidence/proyectos.jsonl`; no se halló geometría
  fiable vinculada al inventario. Se dejan `publication_ready: false` y
  `geometry_status: unavailable`; no se inventan coordenadas.
- La [página municipal de Obras y urbanismo](https://www.concellodetrazo.es/es/servicios/obras-y-urbanismo)
  describe el servicio, pero no ofrece un segundo inventario de expedientes.
  Los anuncios de urbanismo del tablón siguen capturándose allí, por separado.

## Evidencia y validación

- El runner local escribió `evidence/anuncios.jsonl` y
  `evidence/anuncios_state.json`: 17 filas, `complete: true`, 2 páginas de
  continuación pulsadas (páginas 2 y 3).
- La salida de proyectos está en `evidence/proyectos.jsonl`: 2 filas SIOTUGA.
- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_trazo`
  — 3 pruebas pasaron: captura multipágina, aviso no urbanístico, fechas no
  inferidas y mapeo estable del inventario de planeamiento.

Cobertura: tablón oficial publicado por la sede municipal y su espejo gallego,
más el inventario municipal SIOTUGA enlazado desde Transparencia. No se incorporan
el BOP provincial general ni el perfil de contratación, que son servicios
separados. No se encontró un archivo anual distinto del archivo que el propio
tablón muestra en sus páginas paginadas.
