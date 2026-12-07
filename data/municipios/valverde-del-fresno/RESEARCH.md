# Valverde del Fresno: fuentes oficiales y cobertura

Consulta y captura en vivo: 2026-12-06. Acceso anónimo de solo lectura.

## Tablón y archivo municipal

- Tablón vigente de la sede electrónica (esPublico Gestiona):
  <https://valverdedelfresno.sedelectronica.es/board/>. Responde públicamente y
  expone expediente, título, procedimiento, categoría, descripción y fecha de
  publicación, además del enlace estable `preview-document`.
- Tablón/archivo del portal oficial municipal:
  <https://www.valverdedelfresno.es/tablon-de-anuncios/>. Es un archivo dedicado
  a avisos municipales, con fichas que enlazan a los originales del BOP de
  Cáceres; se incluye como fuente municipal aunque sus documentos se alojen en la
  Diputación.
- La captura usa `municipio.gestiona_board.read_board` para conservar la sesión y
  recorrer «Mostrar más» en Gestiona; suma las fichas del archivo municipal y
  elimina duplicados por ID estable.

## Evidencia de captura

Ejecución solicitada mediante `municipio.anuncios_runner.update`, con
`manifest._output_dir` en `evidence/`. Resultados guardados en
`evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

- Gestiona: 2 páginas HTTP (página inicial y 1 respuesta «Mostrar más»), 11
  anuncios; categoría original: Anuncios (4), Ayudas y Subvenciones (5) y Empleo
  Público (2). Los 11 conservan procedimiento, expediente, descripción y fecha
  publicada. Procedimientos: Subvenciones Solicitadas a Otra Administración
  (6), Selecciones de Personal y Provisiones de Puestos (2), Procedimiento
  Genérico (2) y Convocatoria de El Pleno (1). Fechas explícitas:
  2026-02-11 a 2026-12-04.
- Archivo municipal: 1 índice y 100 fichas de aviso visitadas (101 páginas HTTP),
  100 avisos. Las fichas exponen fecha de publicación y enlace de documento BOP;
  los 100 tienen fecha explícita entre 2022-05-10 y 2026-11-29, y 99 exponen
  enlace al PDF original. El índice presenta exactamente 100 fichas y no mostró
  control de paginación ni total de resultados. La lectura se limita a estas 100
  entradas; puede haber avisos anteriores en el archivo, por lo que se marca
  `truncated`.
- Unión: 111 registros, 111 IDs distintos. La categoría y el procedimiento no
  aparecen en las fichas archivadas del portal y no se completan por inferencia.
  Todas las capturas quedan como `pendiente` para clasificación posterior.
- Estado guardado: `complete: false`, por el límite visible/no paginado del
  archivo municipal. El tablón Gestiona sí terminó su paginación. No hubo error
  de acceso en la captura en vivo.

La portada municipal apunta al tablón anterior y presenta enlaces separados para
empleo, subvenciones y publicaciones oficiales; esos apartados son navegación o
publicaciones web, no tablones independientes verificados. El perfil del
contratante está en <https://www.valverdedelfresno.es/perfil-del-contratante>;
una plataforma de contratación separada queda fuera del tablón. El BOP general
<https://bop.dip-caceres.es> también es una publicación provincial distinta;
solo se conservan aquí sus documentos enlazados desde el archivo municipal
dedicado. No se cuenta el resto del BOP como una omisión municipal.

## Planeamiento y otros registros

El menú oficial de urbanismo enlaza a
<https://www.valverdedelfresno.es/urbanismo> y a la ficha
<https://www.valverdedelfresno.es/plan-general-de-ordenacion-urbana-pgou->.
La ficha PGOU verificada solo muestra el título y no ofrece documentos, estado,
expedientes ni un registro explotable. Las demás secciones urbanísticas enlazadas
desde el menú no presentan un inventario verificable de actuaciones. Por eso
`proyectos.enabled: false`: no se ha encontrado un feed municipal fiable de
planeamiento; la captura general de anuncios sí conserva los avisos urbanísticos
que publique el tablón.

No se verificó un registro público fiable de licencias; `licencias.enabled` y
`schedule.enabled` son `false`. `geocode.jitter_missing` permanece en `false`.
