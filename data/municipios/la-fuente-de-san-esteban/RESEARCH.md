# La Fuente de San Esteban — INE 37135

Verificación en vivo: 2026-12-06. La captura de anuncios devuelve registros y la
lectura se completó sin errores.

## Anuncios oficiales

- [Tablón municipal Gestiona](https://lafuentedesanesteban.sedelectronica.es/board/)
  — HTTP 200. Se recorrió la página inicial y una llamada AJAX «Mostrar más»;
  **13 anuncios únicos** en total, con `truncated: false`. Se conserva todo el
  contenido público sin filtrar por materias. La sede expone una lista actual
  con documentos de 2024–2026; no se encontró un archivo histórico distinto en
  la página del tablón.
- [Anuncios del municipio en la Diputación de Salamanca](https://www.lasalina.es/Aplicaciones/GestorInter.jsp?prestacion=anunciosayuntamientos&funcion=lstAnuncios&codmun=135)
  — HTTP 200, página dedicada a este municipio. La respuesta dice «No se dispone
  de anuncios para este municipio»; es un estado vacío explícito, sin filas ni
  paginación. Se consulta junto con el tablón principal. La unión actual sigue
  teniendo 13 registros y es completa para los listados accesibles.
- La ficha de [Información municipal de La Salina](https://www.lasalina.es/Aplicaciones/GestorInter.jsp?codMunicipio=135&funcion=MuestraInformacionMunicipio&prestacion=Cipublico)
  enlaza la sede electrónica y la página municipal específica de anuncios. El
  boletín provincial general y el perfil de contratación son servicios
  independientes y no se incorporan como tablones municipales.

La captura real mediante `municipio.anuncios_runner.update` se escribió en
`evidence/anuncios.jsonl` y `evidence/anuncios_state.json`. Estado: `ok`, 13
filas, un clic de paginación, completo. Las fechas explícitas de publicación van
de **2024-12-18** a **2026-11-10**; la mayoría de filas también aportan título,
expediente, procedimiento, categoría y descripción. No se asignan fechas de fin
cuando el tablón no las da. Los documentos apuntan a URL públicas `preview-document`
con UUID. Los IDs Gestiona son estables por host y UUID del documento. Evidencia
HTML preservada: `evidence/board-first-page.html` y
`evidence/board-page-2-wicket.xml`, además de
`evidence/diputacion-municipal-board.html`; la salida JSONL conserva los registros
obtenidos también desde esa respuesta AJAX adicional.

El manifest usa `anuncios.enabled: true`. `lector: adapter` une la lectura del
tablón hecha por el lector compartido `municipio.gestiona_board.read_board` y la
página de anuncios municipales de Diputación; si esta segunda fuente falla o
cambia su formato, la lectura queda marcada como truncada.

## Planeamiento

- [Urbanismo municipal](https://lafuentedesanesteban.es/urbanismo/) identifica las
  Normas Urbanísticas Municipales y declara su aprobación definitiva el
  **2014-05-19**, enlazando su publicación en BOCYL.
- El [inventario de Información Urbanística Municipal de La Salina](https://www.lasalina.es/Aplicaciones/GestorInter.jsp?codMunicipio=135&funcion=VerNormasUrbanisticas&nombre=Fuente+de+San+Esteban+(La)&prestacion=NormasUrbanisticas)
  — HTTP 200 — contiene 27 documentos asociados, con fechas de **2012-04-19**,
  **2012-09-11** y **2013-02-06**, sus títulos, descripciones, categoría original
  y enlaces documentales. Se conserva como un instrumento (Normas Urbanísticas
  Municipales) con esos documentos adjuntos, no como 27 proyectos distintos.
- Resultado de `backfill_proyectos`: 1 instrumento y 27 documentos; sin
  geometría ni coordenadas verificadas. No se inventan.

La fuente acredita planeamiento y por eso `proyectos.enabled: true`. No se
verificó un registro público de licencias concedidas (`licencias.enabled: false`).
`schedule.enabled: false` y `geocode.jitter_missing: false`.

Evidencia local: `evidence/proyectos.jsonl`,
`evidence/municipal-urbanismo.html` y
`evidence/diputacion-planning-archive.html`.

## Validación

Con `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python`:

- `python -m unittest municipio.test_la_fuente_de_san_esteban` — 3 pruebas
  correctas. Cubren un aviso de empleo (no urbanismo), paginación del lector
  Gestiona y extracción de fechas/documentos del archivo urbanístico.
- Captura en vivo de anuncios: `ok`, 13 filas, lectura completa.
- Captura en vivo del planeamiento: 1 registro, 27 documentos.
