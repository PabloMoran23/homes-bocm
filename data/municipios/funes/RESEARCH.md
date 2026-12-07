# Funes — INE 31107

## Cobertura de anuncios

La fuente jurídica identificada es el tablón de la sede electrónica oficial de
Funes, alojada en Gestiona:

- https://funes.sedelectronica.es/board/ — consultada en directo el 2026-12-06;
  respuesta HTTP 200. La tabla expone Documento, Expediente, Procedimiento,
  Categoría, Descripción y Fecha de Publicación, con enlace individual de
  previsualización del documento.
- https://funes.sedelectronica.es/info.0 — URL oficial de inicio localizada,
  pero devolvió una redirección en bucle al probarla sin navegador. La raíz
  `https://funes.sedelectronica.es/` tuvo el mismo problema. El tablón directo
  respondió correctamente y se usó como alternativa oficial verificable.

El manifest usa el lector compartido Gestiona y fija `anuncios.enabled: true` y
`anuncios.board_url: https://funes.sedelectronica.es/board/`. La captura en
directo leyó 9 anuncios, hizo 0 peticiones «Más publicaciones» y no detectó un
control de paginación en el HTML del tablón. El lector declaró `truncated: false`
y el estado guardado indicó `complete: true`. No se encontró un archivo histórico
ni paginador expuesto en el tablón consultado; por tanto, la completitud se
refiere a los registros que la tabla pública expone en esta lectura, no a avisos
ya retirados del tablón.

El capturador conservó todos los registros que mostraba la tabla, sin filtro de
tema, categoría o fecha. Hay anuncios de personal/plantilla, huertos comunales,
padrón, cesión de terrenos, ordenanzas, tasas y otros asuntos. Los 9 registros
tienen título, URL oficial de previsualización, expediente, procedimiento,
categoría y descripción. La fecha explícita de publicación se conservó como ISO;
no se mostró fecha de fin en estas filas. Fechas de publicación observadas:
2025-02-05, 2025-12-30, 2026-10-28, 2026-11-16, 2026-11-18, 2026-11-24,
2026-11-27 y 2026-11-30. Los ID Gestiona se derivan de la sede y el UUID del
documento.

## Otras páginas oficiales revisadas

- https://www.villadefunes.com/portal/ — sitio municipal enlazado desde la
  sede. Publica actualidad municipal y enlaces a secciones temáticas.
- https://www.villadefunes.com/portal/seccion.aspx?S=24 — sección «Actualidad»,
  con cinco páginas de publicaciones municipales que incluyen noticias,
  convocatorias, pliegos y otros anuncios.
- https://www.villadefunes.com/portal/seccion.aspx?S=34 — sección «Bandos»; el
  enlace resuelve a una publicación individual (Bando municipal sobre animales
  domésticos), no a un tablón íntegro alternativo.
- https://www.villadefunes.com/portal/seccion.aspx?S=32 — sección
  «Subvenciones», archivo temático de publicaciones.
- https://www.villadefunes.com/portal/seccion.aspx?S=35 — sección «Ofertas de
  empleo», con publicaciones municipales.
- https://bon.navarra.es/es/ — Boletín Oficial de Navarra. El portal ofrece
  búsqueda y números generales, pero no se identificó un espejo municipal
  exclusivo de Funes; se excluye el BON general del tablón municipal.
- https://portalcontratacion.navarra.es/ — Portal de Contratación de Navarra,
  enlazado por la sede como servicio independiente, no como tablón municipal.

Las secciones del sitio municipal son archivos de actualidad por tema y mezclan
noticias y publicaciones; la revisión no verificó que sean espejos íntegros del
tablón electrónico ni que constituyan tablones o boletines oficiales autónomos.
Se documentan como enlaces útiles, pero no se fusionan con la lectura Gestiona
ni se declara incompleto el tablón por no incluirlos. Tampoco se incorporan el
BON general ni el portal de contratación independiente.

## Planeamiento y licencias

No se verificó un inventario municipal fiable de proyectos o expedientes de
planeamiento que permita producir registros de proyectos separados. Los
anuncios urbanísticos que aparezcan en el tablón se conservan allí como avisos
municipales. Por ello `proyectos.enabled: false`; no se generan geometrías ni
fechas de aprobación a partir de avisos. No se verificó un registro público de
licencias concedidas (`licencias.enabled: false`). La programación queda
desactivada y `geocode.jitter_missing` permanece en `false`.

## Captura y validación

- Captura en directo realizada el 2026-12-06 con
  `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python`,
  usando `municipio.anuncios_runner.update` y `manifest._output_dir` apuntando a
  `evidence/`.
- Resultado: `status: ok`, 9 filas, 0 clics, `truncated: false`, 9 avisos con
  `clase: pendiente`; `anuncios_state.json` contiene `complete: true`.
- Evidencia conservada en `evidence/funes-board.html`, `evidence/anuncios.jsonl`
  y `evidence/anuncios_state.json`.
- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python
  -m unittest municipio.test_funes`: 2 pruebas aprobadas. Prueban el
  mantenimiento de categoría, procedimiento, expediente, URL y fecha de un
  aviso general, además de la lectura de más de una página y deduplicación.
