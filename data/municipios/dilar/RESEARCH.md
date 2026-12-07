# Dílar — INE 18068

Verificación y captura pública: 6 de diciembre de 2026.

## Anuncios oficiales

- Tablón oficial Gestiona: <https://dilar.sedelectronica.es/board/>. La portada
  de la sede enlaza al tablón. `anuncios.enabled: true`, URL oficial explícita y
  lectura mediante `municipio.gestiona_board.read_board`; el adaptador añade el
  archivo municipal descrito abajo. Captura en dos páginas Gestiona (una carga
  «Mostrar más»): 15 avisos, sin filtros por tema, categoría o fecha.
- Archivo municipal de anuncios: <https://www.dilar.es/participacion/anuncios/>.
  Listado dedicado enlazado desde la web municipal, con dos fichas visibles y
  detalle oficial para cada una. Se visitó una página del índice y las dos fichas;
  ambas incluyen su enlace PDF. No se encontró paginación en el índice observado.
  Captura: 2 avisos históricos adicionales, sin duplicados con los vigentes del
  tablón de la sede.
- Resultado live de `municipio.anuncios_runner.update`: **17 avisos**, completos,
  17 con fecha explícita. Fechas publicadas entre 2023-07-06 y 2026-12-04. Los
  15 registros Gestiona conservan categoría `Anuncios`, procedimiento y
  expediente; los dos del archivo web conservan título, fecha, ficha y PDF. La
  sede aporta la fecha de publicación y enlaces de vista previa del documento.
  Todos quedan `clase: pendiente` para clasificación posterior.

No se amplía esta cobertura con el BOP de Granada general ni con la plataforma
general de contratación: son publicaciones/servicios provinciales separados, no
un espejo municipal dedicado. El archivo municipal visitado solo expone sus dos
avisos; no se presenta como un archivo histórico exhaustivo de anuncios ya
retirados del tablón Gestiona. No hay un archivo histórico adicional expuesto en
la ruta oficial `/board/` revisada. Las rutas oficiales relevantes de navegación
son <https://www.dilar.es/ayuntamiento/tablon-de-anuncios-00001> (redirige al
tablón activo de la sede) y <https://dilar.sedelectronica.es/transparency>.

## Planeamiento, licencias y salida normal

La página municipal <https://www.dilar.es/ayuntamiento/plan-de-ordenacion-urbana/>
afirma que el PGOU de Dílar está vigente y que su documento de aprobación
definitiva se publicó en el BOP de Granada n.º 149 el 2014-08-07. La página ofrece
documentos municipales del PGOU, incluidos normas refundidas y parcelarios. Se
mantiene la salida normal de proyectos: un registro verificable del PGOU con esos
documentos. No se infieren fechas adicionales ni geometría, coordenadas o una
fase de ejecución; `publication_ready` es false y la geometría no está disponible.
La página no constituye un inventario de actuaciones de planeamiento en curso.

No se verificó un registro público de licencias concedidas: `licencias.enabled`
es false. `schedule.enabled` es false y `geocode.jitter_missing` es false.

## Evidencia local y validación

La evidencia de captura está preservada en `evidence/`: `anuncios.jsonl`,
`anuncios_state.json`, `proyectos.jsonl` y las respuestas fuente
`board-initial.html`, `web-announcements.html` y `planning.html`. Respuestas
fuente: HTTP 200. No se inició sesión, no se escribieron sitios externos y no se
usaron BOP general, PLACE ni bases de datos para completar el tablero.

Validación determinista con el intérprete solicitado:

```text
/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_dilar -v
Ran 4 tests — OK
```

Las pruebas cubren aviso no urbanístico con categoría/procedimiento/expediente,
fechas y adjuntos del archivo, descubrimiento de una página siguiente y lectura
Gestiona de más de una página con IDs deduplicables. La lectura real llegó al
final de las dos páginas Gestiona y al final del índice municipal inspeccionado;
`anuncios_state.json` declara `complete: true`.
