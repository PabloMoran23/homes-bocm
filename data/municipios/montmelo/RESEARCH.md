# Montmeló — INE 08135

Verificación y captura pública: 7 de diciembre de 2026. Se conservaron los
anuncios de todas las materias y categorías. La clasificación posterior queda
pendiente (`clase: pendiente`).

## Tablones y archivos oficiales

- [Índice municipal de Anuncis / Edictes](https://www.montmelo.cat/ajuntament/informacio-oficial/anuncis-edictes/)
  enlaza tanto el tablón vigente como el archivo. Indica que el tablón actual
  publica desde 2026-05-28 y que el e-Tauler conserva publicaciones hasta
  2026-05-27.
- [Tablón municipal e-Administració](https://ajuntamentdemontmelo.eadministracio.cat/board)
  — lector esPublico Gestiona identificado en el HTML oficial. Se usó el lector
  compartido `municipio.gestiona_board.read_board`, con paginación Wicket. En la
  captura visitó la página inicial y pulsó «Veure'n més» 3 veces (4 lotes).
  Resultado: **38 anuncios**; fechas de publicación 2026-07-20 a 2026-12-04;
  38/38 tienen expediente, procedimiento, categoría, descripción y fecha. Los
  títulos, procedimientos y categorías se conservan como los publica la sede.
- [Archivo municipal e-Tauler](https://tauler.seu-e.cat/inici?idEns=813500000),
  enlazado desde el índice municipal para la etapa anterior. Se recorrió su API
  pública sin filtros, con 25 llamadas de listado (25 páginas: 24 avances),
  614 entradas reportadas y 614 IDs únicos. El API incluye etiquetas HISTORIC,
  fechas de publicación y retirada, descripción y las clasificaciones originales
  de materia, tipo documental y procedencia. Se leyeron los detalles públicos
  para conservar las referencias de edicto y adjuntos: **703 enlaces de
  documento/adjunto**. Fechas de publicación observadas: 2023-01-02 a
  2026-07-03; 604/614 tienen fecha de retirada, 613/614 descripción y 614/614
  categoría/clasificaciones. El endpoint de cada documento es un enlace oficial
  estable que resuelve al fichero público, sin guardar URLs firmadas temporales.
- Los IDs son estables y únicos por fuente (`gestiona-…` del lector compartido;
  `montmelo-etauler-<id_edicte>` del archivo). La unión de las dos fuentes dio
  **652 anuncios, 652 IDs distintos**. Fechas no documentadas permanecen vacías.

Captura local a través de `municipio.anuncios_runner.update`, con
`manifest._output_dir` dirigido a `evidence/`: `evidence/anuncios.jsonl` y
`evidence/anuncios_state.json`. Estado observado: 652 filas, 27 avances
combinados de paginación y `complete: true`. No se observaron páginas fallidas,
límites alcanzados ni anuncios vacíos/inaccesibles.

La captura cubre el tablón municipal y su archivo oficial dedicado. El [BOP de
Barcelona](https://bop.diba.cat/) general y el [perfil de
contratante](https://contractaciopublica.cat/ca/perfils-contractant) son feeds
separados; no forman parte del tablón municipal. El portal del ayuntamiento
enlaza ambos como recursos informativos.

## Planeamiento y proyectos

- [POUM de Montmeló](https://www.montmelo.cat/ajuntament/plans-i-projectes/plans/pla-dordenacio-urbanistica-municipal-de-montmelo-poum.html):
  la página municipal acredita la aprobación definitiva del texto refundido por
  la Comisión Territorial de Urbanismo de Barcelona el 2012-03-08. La
  publicación del POUM en DOGC es 2012-05-25. Se conservó como un registro de
  planeamiento normal, separado de los anuncios, con enlaces publicados por el
  ayuntamiento al documento POUM y al [RPUC](https://dtes.gencat.cat/rpucportal/#/inici).
- Captura en `evidence/proyectos.jsonl`: 1 POUM. La página enlaza el documento
  completo en SharePoint y el registro urbanístico catalán. No se verificó una
  geometría enlazable al registro; no se inventan coordenadas. Por eso las
  licencias y la programación están desactivadas, `geocode.jitter_missing` es
  falso y la publicación geométrica no está lista.

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python
-m unittest municipio.test_montmelo -v`: 4 pruebas correctas. Cubren anuncios de
empleo (no urbanismo), paginación de más de una página, IDs/fechas y adjuntos
originales del e-Tauler, y la extracción/rechazo de contenido insuficiente del
POUM. Captura en solo lectura; sin escritura en sitios externos, base de datos,
despliegue o GitHub.
