# La Roca de la Sierra — INE 06115

Verificación en vivo: 2026-12-06. La captura de anuncios y la salida de
planeamiento son flujos separados.

## Tablón municipal

- [Tablón oficial de la Sede Electrónica](https://larocadelasierra.sedelectronica.es/board/)
  (`https://larocadelasierra.sedelectronica.es/board/`): HTTP 200, Gestiona.
  Es el enlace «Más publicaciones» de la portada oficial. La lectura completa
  recorrió una página, hizo 0 peticiones «Mostrar más» y devolvió 6 filas con
  `truncated=false`.
- La portada oficial (`https://larocadelasierra.sedelectronica.es/`) muestra
  tres tarjetas y enlaza el tablón anterior; no expone una lista adicional. El
  tablón no ofrece enlace de archivo/histórico, filtro por fecha ni paginación
  visible para navegar anuncios retirados.
- Captura: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`. Cuatro
  filas llevan fecha de publicación 2026-11-24 y dos llevan 2026-09-21. Las
  categorías originales presentes son «Órganos de gobierno» (2), «Anuncios»
  (2) y «Ordenanzas y reglamentos» (2); procedimientos «Órganos Colegiados»
  (2) y «Procedimiento Genérico» (4). Se conservan títulos, expedientes,
  descripciones y enlaces oficiales a los seis documentos. La fuente no aporta
  fecha fin ni expediente distinto de los mostrados.
- Entre los avisos no urbanísticos están las dos actas del Pleno (expedientes
  373/2026 y 327/2026). Los dos documentos de la autorización de ocupación
  temporal de vías pecuarias y los dos documentos del reglamento «La Gamonita»
  se conservan como filas diferenciadas, tal como los sirve el tablón.
- El [Bandomóvil municipal](https://www.bandomovil.com/larocadelasierra) ofrece
  publicaciones y páginas históricas de comunicación general. No se identificó
  como tablón oficial ni como réplica dedicada de este tablón; se deja como
  enlace útil, sin mezclar noticias generales con anuncios oficiales. El [BOP
  de Badajoz](https://www.dip-badajoz.es/bop/) es un boletín provincial general,
  por lo que queda fuera de esta captura. No se localizó un espejo municipal
  dedicado alojado por la Diputación.

La captura declara completo el listado que el propio tablón expone hoy; no
representa un archivo histórico que el portal no ofrece.

## Planeamiento municipal

La [consulta oficial SITEX](https://sitex.juntaex.es/SITEX/planeamiento?ptofigura=38832)
expone por XHR el listado municipal y sus fichas. El adaptador inicializa la
consulta, solicita el listado público para el municipio SITEX 160 y sigue los 22
identificadores de ficha que devuelve. Comprueba municipio, título y estado; los
estados originales son 2 vigentes y 20 no vigentes. Se guardan 22 instrumentos
en `evidence/proyectos.jsonl`: 20 muestran fecha de aprobación explícita, 19
muestran además fecha de publicación, y dos no publican ninguna de esas fechas.
Las fechas estructuradas son ISO; `fecha` genérica y coordenadas quedan vacías.
Ejemplos vigentes:

- Plan General Municipal «simplificado»: aprobado 2023-03-30 y publicado en DOE
  2023-08-22. [Ficha SITEX](https://sitex.juntaex.es/SITEX/planeamiento?ptofigura=38832),
  [acuerdo publicado en DOE](https://doe.juntaex.es/pdfs/doe/2023/1610o/23AC0057.pdf).
- Modificación puntual del PGM sobre retranqueos de edificación industrial:
  aprobación municipal 2025-03-03, publicación DOE 2025-04-15. [Ficha
  SITEX](https://sitex.juntaex.es/SITEX/planeamiento?ptofigura=40784),
  [publicación en DOE](https://doe.juntaex.es/pdfs/doe/2025/730o/25080632.pdf).

No se inventan coordenadas. Las fichas SITEX consultadas no aportan geometría
de proyecto enlazable; ambos registros tienen `publication_ready: false`.
`licencias.enabled` y `schedule.enabled` están desactivados, y
`geocode.jitter_missing` es `false`.

## Validación

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_la_roca_de_la_sierra`
  — 3 pruebas correctas: parsing de fechas y documentos SITEX, rechazo de
  respuesta vacía/no municipal y recorrido paginado simulado del lector
  Gestiona con anuncios no urbanísticos.
- `municipio.anuncios_runner.update` con `manifest._output_dir = Path("evidence")`
  — `status=ok`, 6 filas, 0 clics, `truncated=false`.
- `backfill_proyectos` en SITEX — `status=ok`, 22 instrumentos; se visitó el
  índice, el listado municipal y las 22 fichas. Los documentos DOE enlazados se
  conservan por ficha; las fichas sin fecha no reciben fechas inventadas.
