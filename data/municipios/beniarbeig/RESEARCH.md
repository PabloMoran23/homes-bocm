# Beniarbeig — INE 03026

Verificación y captura pública en vivo: **2026-12-06**. Las páginas respondieron
sin autenticación. El aviso legal y la navegación identifican la sede municipal
Gestiona y el portal de transparencia como fuentes del Ayuntamiento; este último
está desarrollado con el Servicio de Informática de la Diputación de Alicante.

## Anuncios y alcance

- [Tablón oficial de la sede](https://beniarbeig.sedelectronica.es/board/) — HTTP
  200. Se recorrió con `municipio.gestiona_board.read_board`; una página, 0 clics
  «Mostrar más», 3 anuncios, lectura completa. Se conservan UUID/URL de
  previsualización, título, expediente, procedimiento, categoría, descripción y
  fecha de publicación documentada. Entre ellos hay una convocatoria de ayudas,
  una exposición de ordenanza y una instrucción sobre personal; la captura no
  filtra por tema.
- [Documentos expuestos a información pública](https://transparencia.beniarbeig.es/informacion-de-relevancia-juridica/documentos-expuestos-a-informacion-publica/)
  — HTTP 200, una página sin enlace de siguiente. Se encontraron 12 anuncios BOP
  enlazados dentro de 7 expedientes, con fecha, fase y estado en las tablas del
  portal. La publicación 931/2026 de 2026-11-10 duplica el anuncio del tablón y
  se fusiona con él, conservando el PDF como adjunto. Las otras 11 filas se
  conservan como publicaciones distintas, incluidas las aprobaciones definitivas.
- [Archivo de Bandos de Alcaldía](https://transparencia.beniarbeig.es/bandos-de-alcaldia/)
  — HTTP 200, una página sin enlace de siguiente. 7 bandos con título, PDF y
  fecha del documento escrita en el título. La fecha se registra como
  `fecha_documento`, no como fecha de publicación.

La unión contiene **21 avisos** (3 del tablón, 11 publicaciones únicas de
información pública y 7 bandos), con `truncated: false` y `complete: true`.
Fechas solo se emitieron cuando estaban expresas en la fuente; el tablón da
fechas de publicación, las tablas de exposición dan fechas de cada anuncio BOP
y los bandos dan fechas del propio bando. Los avisos nuevos quedan como
`pendiente` para clasificación posterior. No se leyó un BOP general completo ni
el feed separado de la Plataforma de Contratación: no son tablones municipales.
El portal de transparencia enlaza el [perfil municipal de contratación](https://contrataciondelestado.es/wps/poc?uri=deeplink%3AperfilContratante&idBp=LFFvGv90mEYQK2TEfXGy%2BA%3D%3D)
como referencia separada.

## Planeamiento

La página municipal [Urbanisme – PGE i POP](https://www.beniarbeig.es/lajuntament/urbanisme-pge-i-pop/)
es un feed verificable de los instrumentos vigentes. Se generaron dos registros
distintos y estables con los documentos de publicación oficial del BOP de
Alicante:

- Pla General Estructural: acuerdo de aprobación definitiva 2023-02-21,
  publicación BOP número 90 de 2023-05-11; [documento oficial](https://www.dip-alicante.es/bop2/pdftotal/2023/05/11_90/2023_003606.pdf).
- Pla d'Ordenació Pormenoritzada: acuerdo de aprobación definitiva 2023-05-17,
  publicación BOP número 141 de 2023-07-24; [documento oficial](https://www.dip-alicante.es/bop2/pdftotal/2023/07/24_141/2023_006385.pdf).

La web municipal también describe una delimitación cartográfica de suelo
forestal aprobada en 2023, pero no ofrece en esa página una ficha/documento
completo identificable como instrumento de planeamiento; no se sintetiza como
tercer proyecto. No se verificó geometría enlazable a las fichas del PGE/POP,
por lo que los proyectos declaran `publication_ready: false` y
`geometry_status: unavailable`. Licencias y calendario quedan desactivados;
`geocode.jitter_missing` es falso.

## Implementación, evidencia y validación

`BeniarbeigAyuntamientoAdapter.read_anuncios` usa el lector compartido Gestiona
para la sede y añade los dos archivos municipales oficiales alojados en el
portal de transparencia. Los IDs de documentos archivados derivan de la fuente
y URL canónica; coincidencias por expediente y fecha unen el espejo PDF al aviso
del tablón. Las páginas de archivo se marcan incompletas si aparece paginación o
falla una fuente. No se encontraron enlaces de paginación durante esta captura.

Captura viva mediante `municipio.anuncios_runner.update` con
`manifest._output_dir = evidence/`: 3 páginas fuente de anuncios visitadas (1
tablón + 2 archivos), 21 registros; estado completo. Se consultó además una
página de planeamiento y se escribieron 2 registros. HTML de las cuatro páginas,
`anuncios.jsonl`, `anuncios_state.json` y `proyectos.jsonl` se preservan en el
directorio `evidence/` de esta tarea.

Prueba requerida: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_beniarbeig -v` — **3 pruebas pasan**. Cubren una exposición no urbanística, fechas/adjuntos, bando con fecha escrita y paginación del lector Gestiona con anuncios de empleo en dos páginas simuladas.
