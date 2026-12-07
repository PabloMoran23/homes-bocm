# Turégano: fuentes oficiales y captura

Verificación realizada el 7 de diciembre de 2026, con lectura pública y de solo
lectura.

## Anuncios municipales

- Tablón oficial: [Sede Electrónica de Turégano — tablón](https://turegano.sedelectronica.es/board/).
  Es la sede Gestiona del municipio (`turegano.sedelectronica.es`). La portada de
  la sede también enlaza el mismo tablón. Se configuró `anuncios.enabled: true` y
  esa URL en `anuncios.board_url`; el pipeline usa `municipio.gestiona_board`.
- Captura en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`: 7 anuncios,
  1 página HTTP visitada, 0 acciones «Más publicaciones», `truncated: false` y
  `complete: true`. La respuesta consultada no contenía botón de más resultados;
  se leyeron los 7 registros visibles. El listado aporta título, URL de previsualización,
  fecha de publicación y, según el aviso, expediente, descripción, procedimiento y
  categoría originales. Hay 5 registros con categoría «Anuncios», 1 «Presupuesto»
  y 1 «Urbanismo». Las fechas de publicación documentadas van de 2026-01-01 a
  2026-12-03. Las fechas de fin no estaban expuestas.
- Evidencia de origen: `evidence/board-page-01.html`, `evidence/board-pages.json`
  y `evidence/board-first-page-url.txt`. Cada aviso conserva su UUID de documento
  Gestiona en el ID estable y su enlace oficial de previsualización.
- Se revisó la [web oficial municipal](https://www.turegano.es/) y su página de
  [Publicaciones oficiales](https://www.turegano.es/publicaciones-oficiales/).
  Esta última enlaza los boletines BOP, BOCYL y BOE generales, pero no ofrece un
  segundo tablón municipal ni un archivo dedicado del tablón. Esos boletines generales
  no se incorporan como feeds independientes. La sede enlaza el [perfil de contratante
  en la Plataforma de Contratación del Sector Público](https://contrataciondelestado.es/wps/portal/!ut/p/b0/DcqxCoAgEIDhRzpag4ZoaaqxdLvslCM95bDAt8_t_-AHCydYwY8DVs6CsdvcRCWyPGMh9RyXLFWxolSCAyzY92KHru-7BpTeYLjp1rwOqzMTlJTmH-kaRaE!/);
  ese servicio independiente queda fuera de esta captura.
- No se encontró un archivo histórico del tablón separado del propio listado. Por
  tanto, la cobertura de anuncios corresponde al contenido que el tablón oficial
  expone en su lectura pública actual; no se afirma cobertura de avisos ya retirados.

## Planeamiento / salida de proyectos

- La página municipal de [Urbanismo](https://www.turegano.es/urbanismo) enlaza el
  listado vigente de Turégano en el [Archivo de Planeamiento Urbanístico y Ordenación
  del Territorio de Castilla y León (PLAU)](https://servicios.jcyl.es/PlanPublica/searchVPubDocMuniPlau.do?bInfoPublica=N&provincia=40&municipio=208&bIncluirHist=S).
  Es una fuente oficial y dedicada al municipio; por ello `proyectos.enabled: true`.
- El listado se sirve en 2 páginas de resultados (15 y 1 registro). El adaptador
  sigue el offset publicado por la propia página, deduplica por `cDocId` y captura
  los históricos al marcar `bIncluirHist=S`. La captura produjo 16 registros; el
  inventario incluye 10 entradas PGOU, 5 estudios de detalle (ED) y 1 PORN. Sus
  fechas de publicación documentadas van de 1998-03-31 a 2026-10-02; una entrada
  no acredita fecha de publicación y otra no acredita fecha de acuerdo. Las fechas
  ausentes quedan vacías. Los registros conservan instrumento y grupo originales,
  fechas de publicación/acuerdo, título y enlaces al índice/listado oficial de ficheros.
- Evidencia de origen y salida: `evidence/planning-page-01.html`,
  `evidence/planning-page-02.html`, `evidence/planning-inventory.html` y
  `evidence/proyectos.jsonl`.
- La página municipal apunta al inventario de planeamiento vigente; el registro PLAU
  consultado incluye el historial que muestra bajo «Mostrar históricos». No se
  infieren geometrías ni expedientes que la ficha no publique. La captura normal de
  proyectos representa los documentos urbanísticos del registro, no solicitudes de
  licencias individuales.

## Configuración de alcance

- `codigo_ine`: `40208`; provincia: Segovia; comunidad autónoma: Castilla y León.
- `licencias.enabled: false`: no se verificó un registro público y fiable de licencias
  concedidas.
- `schedule.enabled: false` y `geocode.jitter_missing: false`.
- La captura en vivo de anuncios se ejecutó mediante `municipio.anuncios_runner.update`
  con `manifest._output_dir` apuntando a `evidence/`. Los nuevos anuncios quedan
  marcados como pendientes de clasificación por el pipeline compartido.
