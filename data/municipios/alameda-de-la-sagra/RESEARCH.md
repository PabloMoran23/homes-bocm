# Alameda de la Sagra — captura municipal

Verificación en vivo: 2026-12-07. Acceso público de solo lectura; las fuentes
respondieron sin autenticación.

## Fuentes de anuncios

- [Tablón de anuncios de la sede electrónica](https://alamedadelasagra.sedelectronica.es/board/)
  — Gestiona, HTTP 200. La lectura compartida visitó la página inicial; encontró
  1 anuncio activo y ningún botón `more_results`, así que no había más páginas
  que cargar. Anuncio publicado el 2026-11-24: “report_Pfot-550_Anuncio
  IP_Modificacion_AAP-AAC-DUP”, expediente `277/2022`, procedimiento
  “Licencias Urbanísticas”, categoría “Anuncios”. La descripción y la URL
  oficial de previsualización se conservan. El tablón público expuesto es de
  anuncios vigentes; no se encontró un archivo histórico en la sede.
- [Archivo municipal de publicaciones](https://alamedadelasagra.es/) — el sitio
  oficial expone sus entradas públicas mediante WordPress REST API. Se leyeron
  las 11 categorías y la página 1 de publicaciones públicas
  (`per_page=100`, `status=publish`); la API informó 49 entradas, 1 página,
  HTTP 200. Se recorrieron todas las entradas sin filtrar por categoría, fecha
  o tema. La página permanente `/bandos/` es una de ellas; sus tres documentos
  enlazados se emitieron como registros documentales separados. El resto de
  entradas conserva el título, la fecha de publicación declarada, categorías
  originales, texto y adjuntos disponibles. Hay publicaciones fechadas desde
  2023-04-11 hasta 2026-11-18. Las tres piezas listadas en `/bandos/` no
  acreditan fecha individual; la fecha del índice no se heredó.
- [Archivo de Bandos](https://alamedadelasagra.es/category/bandos/) y
  [página municipal Bandos](https://alamedadelasagra.es/bandos/) — fuentes
  visibles enlazadas desde el sitio municipal y representadas en las entradas
  REST anteriores. El índice `/bandos/` aporta tres adjuntos: bando de cobro
  del cuarto trimestre de 2025, bando de solares 2025 y cartel de abonos de
  piscina 2025. No se asignaron fechas a esos documentos a partir de sus
  nombres o rutas de carga.
- [Bandomovil: aviso municipal sobre ayudas por Filomena](https://www.bandomovil.com/web_widget.php?id=537835&municipio=alamedadelasagra&sec=Bando)
  — HTTP 200. El sitio municipal anuncia su aplicación Bandomovil; el widget
  público consultado muestra una publicación del 2021-01-30, categoría
  “Medio Ambiente”, sección “Bando”, y un PDF adjunto. “Volver a la lista” se
  muestra como texto sin enlace; no se expone paginación en esta página. Se
  captura el único elemento visible y no se presume un archivo adicional.
  El mensaje antiguo enlaza `www.aytoalamedadelasagra.com`, cuyo DNS no
  resolvió durante la comprobación; la sede actual y `alamedadelasagra.es`
  sí respondieron y son las alternativas oficiales vigentes identificadas.

La captura en
`/home/pablo/.local/state/homes-luna-municipios/jobs/alameda-de-la-sagra/1/workspace/evidence/`
produjo 53 registros: 1 de Gestiona, 51 de publicaciones/documentos del sitio
municipal y 1 de Bandomovil. Cincuenta incluyen fecha explícita
(`2021-01-30`–`2026-11-24`); tres documentos del índice de Bandos no la incluyen.
Solo el asiento Gestiona tiene procedimiento y expediente explícitos. Las
categorías originales de la sede y del sitio municipal, los títulos,
descripciones, URLs públicas y adjuntos disponibles se conservan. No se
encontró una página fallida ni un límite de captura; el estado local fue
`complete: true`.

## Planeamiento y límites de alcance

- [Urbanismo municipal](https://alamedadelasagra.es/urbanismo/) — HTTP 200.
  La página agrupa documentos bajo “U.E. 13”, “REPARCELACIÓN” y “Otros
  Documentos”. El adaptador devuelve los 13 PDF enlazados como salida normal
  de proyectos, con enlace individual y sección de origen. La página no declara
  fechas de aprobación/publicación para esos documentos ni publica geometría;
  por eso las fechas y coordenadas se dejan vacías y `publication_ready` es
  falso. La fuente acredita documentos urbanísticos municipales, pero no un
  inventario de todos los expedientes de gestión urbanística.
- La portada municipal enlaza el [Perfil del contratante](https://contrataciondelestado.es/)
  y la sede enlaza el [BOP de Toledo](https://bop.diputoledo.es/). Son, en
  este caso, el servicio general de contratación y el boletín provincial
  general, no tablones municipales dedicados; se documentan como accesos útiles
  y no se mezclan en la captura municipal.
- `licencias.enabled: false`: no se verificó un registro público de licencias
  concedidas. `schedule.enabled: false` y `geocode.jitter_missing: false`.

## Validación

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_alameda_de_la_sagra`
  — 4 pruebas pasaron. Cubren una publicación de empleo (no urbanismo), unión
  y paginación de dos páginas REST con una respuesta Gestiona simulada, adjuntos,
  fechas y documentos de planeamiento sin geometría inventada.
- Captura en vivo mediante `municipio.anuncios_runner.update` con
  `manifest._output_dir` apuntando a `evidence/`: `status=ok`, 53 filas,
  `truncated=false`; el archivo de estado informa `complete=true`.
