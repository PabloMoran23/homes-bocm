# Rosalejo — INE 10901

Verificación y captura en vivo: 2026-12-06. La captura conserva las categorías
originales disponibles y queda pendiente de clasificación por el pipeline.

## Fuentes de anuncios

- Tablón oficial Gestiona: https://rosalejo.sedelectronica.es/board/ — HTTP 200.
  Se usó `municipio.gestiona_board.read_board`; la petición inicial mostró 10
  filas y un AJAX «Mostrar más» confirmó el final. Resultado: 10 avisos, lectura
  completa. Cada fila aporta título, expediente, procedimiento, categoría,
  descripción, fecha de publicación y enlace de vista del documento. Fechas:
  2026-11-25 a 2026-12-04.
- Tablón/archivo municipal Liferay:
  https://www.rosalejo.es/tablon-de-anuncios — HTTP 200. La portada enlaza 100
  publicaciones y no expone controles de paginación. Se probaron parámetros
  Liferay de `delta` y `cur`; el servidor devolvió la misma lista de 100. Se
  visitó la portada y los 100 detalles (101 páginas HTTP), con 100 avisos
  extraídos. Fechas acreditadas: 2022-09-21 a 2026-12-03. Los detalles aportan
  texto y 108 enlaces adjuntos en total; 100 registros tienen fecha. La lista no
  muestra categoría ni procedimiento. La entrada más antigua visible es de
  2022-09-21 y no hay paginación para acceder a avisos anteriores: esta fuente
  está limitada y se marca `truncated`.
- El archivo municipal enlaza documentos concretos del BOP de Cáceres, por
  ejemplo https://bop.dip-caceres.es/bop/services/anuncios/contenidoPdfIdAnuncio?csv=BOP-2026-5659.
  Se conservan esos enlaces de documentos como adjuntos. No se captura el BOP
  provincial general ni una plataforma de contratación ajena al tablón
  municipal.

Las dos fuentes de anuncios se unieron en una captura de 110 avisos: 10 de
Gestiona y 100 del tablón Liferay. Hubo 2 solicitudes a Gestiona (tablón más una
respuesta AJAX) y 101 páginas Liferay (índice más 100 detalles). El estado de la
captura es `complete: false` por el límite visible del archivo Liferay, no por
fallo de la lectura Gestiona. No se aplicaron filtros por tema, categoría o
fecha. En Gestiona se preservan categoría/procedimiento originales; el archivo
municipal no los publica en sus tarjetas. Los IDs llevan la identidad de sede o
del documento Liferay.

## Planeamiento y proyectos

SITEX, registro oficial de planeamiento de la Junta de Extremadura:
https://sitex.juntaex.es/SITEX/ptofiguras/viewsigcat/37073 — HTTP 200. Expone el
PGM.M-001 de Rosalejo, vigente, con fecha de aprobación definitiva 2013-04-25,
fecha de publicación en DOE 2013-07-11 y depósito CC/032/2013. El PDF oficial
del DOE se enlaza en
https://doe.juntaex.es/pdfs/doe/2013/1330o/13061087.pdf. Se generó un registro
de proyecto con esas fechas y el documento; no hay geometría ni coordenadas
verificadas, por lo que `publication_ready` queda falso.

No se declara completo el inventario histórico del SITEX: el índice público
también lista CC/002/2020, PGM.M-002 de Rosalejo, en trámite (23/01/2020), y
modificaciones NNSS históricas. Esos registros requieren enlazar sus fichas y
revisarlas antes de representarlos como proyectos completos. PGM.M-001 verifica
que hay un feed oficial de planeamiento, por lo que proyectos queda habilitado.
Licencias y calendario siguen desactivados; no se inventan coordenadas.

## Evidencia y validación

La captura de anuncios ejecutada mediante `municipio.anuncios_runner.update`
escribió `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`; una lectura
directa del feed de proyectos escribió `evidence/proyectos.jsonl`. La captura
real produjo 110 avisos y el proyecto verificado descrito arriba.

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python
-m unittest municipio.test_rosalejo -v`: 4 pruebas correctas. Cubren extracción
de fechas/documento de planeamiento, rechazo de fuente alterada, paginación
Gestiona simulada con un aviso de empleo no urbanístico y extracción de fecha y
adjunto del archivo municipal.
