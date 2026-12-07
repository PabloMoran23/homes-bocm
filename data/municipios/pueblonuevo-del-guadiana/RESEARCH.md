# Pueblonuevo del Guadiana: fuentes municipales

## Captura de anuncios

- Tablón oficial Gestiona: <https://pueblonuevodelguadiana.sedelectronica.es/board/>.
  Es el listado oficial de anuncios municipales; el manifest activa el lector
  compartido con `anuncios.enabled: true`. Se consultó la página de listado una
  vez el 2026-12-06. La fuente mostró una fila y no mostró control de páginas
  adicionales; el lector siguió 0 páginas AJAX y declaró la captura completa.
- Aviso capturado: título `LISTA RESULTADOS`; descripción `RESULTADO SELECCION
  PEON MANTENIMIENTO CENTRO JOVEN`; procedimiento `Selecciones de Personal y
  Provisiones de Puestos`; categoría original `Empleo Público`; expediente
  `281/2026`; fecha de publicación `2026-12-04`. Documento:
  <https://pueblonuevodelguadiana.sedelectronica.es/preview-document/d4b1631d-d730-47cd-97a4-266cc6d754bb>.
  La fila quedó con clase `pendiente`. La captura local se escribió en
  `evidence/anuncios.jsonl`; el estado indica 1 fila, 0 clics y `complete: true`.
- No se encontró un archivo histórico del tablón en la sede ni un segundo
  tablón municipal verificable. La sede ofreció una captura vigente, no un
  archivo de anuncios retirados. La integridad de publicaciones históricas
  anteriores a lo visible en este tablón no puede comprobarse.

## Otras páginas oficiales revisadas

- Inicio municipal: <https://pueblonuevodelguadiana.es/>. Publica novedades
  editoriales y enlaces a Sede Electrónica, Transparencia y Plataforma de
  Contratación. No se identificó un índice sistemático de edictos ni un archivo
  de tablón en esta página.
- Transparencia municipal: <https://pueblonuevodelguadiana.es/transparencia/>.
  Página revisada; ofrece secciones de Plenos, Juntas de gobierno, Convenios,
  Decretos, Ordenanzas, Cuentas generales, Presupuestos e Información del
  Gobierno, con documentos de transparencia disponibles. No se presenta como
  un archivo del tablón de anuncios, así que no se incorpora como feed de
  anuncios para evitar duplicar documentación de gobierno distinta de los
  edictos publicados en el tablón.
- Portal de transparencia de la sede: <https://pueblonuevodelguadiana.sedelectronica.es/transparency>.
  Es distinto del tablón. No se halló evidencia de que sea un archivo de los
  avisos del tablón.
- Plataforma de Contratación, enlazada desde el inicio municipal, es un
  servicio separado; queda fuera del feed del tablón. El Boletín Oficial de la
  Provincia de Badajoz es una gaceta provincial general y también queda fuera
  de esta captura municipal. Son enlaces de consulta útiles, pero su ausencia
  no se considera un fallo de cobertura del tablón municipal.

## Planeamiento y licencias

Se revisaron las páginas municipales disponibles y las secciones de
transparencia indicadas arriba. No se encontró un feed vigente o inventario
fiable de instrumentos de planeamiento; `proyectos.enabled` permanece en
`false`. No se verificó un registro público fiable de licencias; `licencias.enabled`
permanece en `false`. `schedule.enabled` es `false` y
`geocode.jitter_missing` es `false`.

## Validación

- `python -m unittest municipio.test_pueblonuevo_del_guadiana`: 2 pruebas
  correctas. Cubren un aviso de empleo (no urbanismo) y paginación Gestiona
  simulada con dos páginas y sin filtrar categorías.
- Captura en vivo mediante `municipio.anuncios_runner.update` con
  `manifest._output_dir = evidence/`: `status: ok`, 1 aviso, 0 clics, sin
  truncamiento. Categoría, procedimiento, expediente, descripción, fecha y
  enlace al documento quedaron presentes en el JSONL.
