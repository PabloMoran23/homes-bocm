# Liérganes — INE 39037

Verificación y captura en vivo: 2026-12-06. La captura usa el tablón oficial
Gestiona de Liérganes, sin filtros por materia, categoría o fecha. Cada nueva
fila queda marcada `pendiente` para clasificación por la tubería compartida.

## Fuentes oficiales y cobertura

- [Tablón de anuncios de la sede electrónica](https://lierganes.sedelectronica.es/board/)
  — HTTP 200; página de listado dedicada. El índice de la [sede electrónica](https://lierganes.sedelectronica.es/)
  ofrece «Más publicaciones», que enlaza a este tablón. La página completa
  revisada no mostró controles de paginación ni un archivo/histórico separado.
- [Inicio de la sede](https://lierganes.sedelectronica.es/) — confirma el nombre
  de la entidad y el acceso al tablón; el extracto de portada solo muestra una
  selección y no se usa como inventario alternativo.
- [Web municipal](https://aytolierganes.com/) — redirige al sitio municipal
  `https://aytolierganes.com.es/`; no se encontró allí un espejo dedicado del
  tablón ni un archivo independiente de anuncios oficiales.
- [Archivo de Planeamiento Urbanístico de Cantabria (AUCAN)](https://www.territoriodecantabria.es/urbanismo/aucan)
  — el Gobierno de Cantabria describe el archivo como «actualmente en proceso de
  elaboración». Sus enlaces descargan listados generales de figuras vigentes y
  estado de tramitación con fecha 2023; no se verificó un feed vivo o un detalle
  de expedientes de Liérganes que permita alimentar proyectos con cobertura
  fiable. Las [Normas Subsidiarias publicadas por el Ayuntamiento](https://aytolierganes.com.es/plan-general-de-ordenacion-urbana-de-lierganes)
  son documentos normativos, no un registro de actuaciones. Por eso
  `proyectos.enabled: false`.

No se incorpora el BOC general, el BOE general ni el perfil/plataforma de
contratación como fuentes aparte. Los avisos que esos organismos publican dentro
del tablón municipal sí forman parte del resultado, cualquiera que sea su tema.
No se localizó otro tablón municipal oficial ni una réplica municipal dedicada
alojada por una diputación.

## Lectura y resultado

El manifest fija `anuncios.enabled: true` y la URL oficial `/board/`; se usa
`municipio.gestiona_board.read_board` compartido. Captura en
`evidence/anuncios.jsonl` y estado en `evidence/anuncios_state.json`, generados
por `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a
`evidence/`.

- Visitas: 1 página de tablón, 0 llamadas «Mostrar más»; no había paginador en
  la respuesta. El índice/portada se revisó aparte para descubrir la ruta «Más
  publicaciones».
- El HTML presentó 13 filas. El lector compartido devolvió 12 registros únicos,
  `complete: true`, `clicks: 0`, `truncated: false`. Dos filas de publicación
  (2026-12-02 y 2026-12-03) comparten el mismo UUID y URL de documento, pero
  muestran descripciones/fechas distintas; el lector las deduplica por UUID y
  conserva la primera (2026-12-03). Se documenta esta limitación del lector
  compartido: el JSONL tiene 12 documentos únicos y no 13 ocurrencias de fila.
- Fechas explícitas presentes en el JSONL: 2014-05-23 a 2026-12-03. Todas las
  filas conservan expediente, procedimiento, categoría, descripción y URL de
  previsualización si esos campos aparecen en el origen. No se fabrican fechas
  de fin ni enlaces de adjuntos que no exponga el listado.
- Categorías originales: Anuncios (4), Presupuesto (3), Ordenanzas y
  reglamentos (2), Empleo Público (2), Ayudas y Subvenciones (1). Los
  procedimientos originales también se conservan; las categorías no se usan
  para filtrar.

La respuesta fuente se conserva como `evidence/board.html`, además del JSONL y
el estado. No se usaron credenciales, automatización de escritura, base de
datos, despliegue ni publicación.

## Cobertura de proyectos y licencias

`proyectos.enabled: false`: la fuente autonómica de planeamiento aún se anuncia
en elaboración y las listas accesibles examinadas están fechadas en 2023; no hay
un feed actual y fiable verificado. Esto no afecta a la captura de anuncios
urbanísticos que aparezcan en el tablón. `licencias.enabled: false`: no se
verificó un registro público y estructurado de licencias concedidas. Se dejan
`schedule.enabled: false` y `geocode.jitter_missing: false`.

## Validación

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python
  -m unittest municipio.test_lierganes`: 2 pruebas correctas. Cubren un aviso
  ajeno a urbanismo y recorrido/deduplicación de páginas con el control
  «Mostrar más».
- Captura real con `municipio.anuncios_runner.update`: `status: ok`, 12 filas,
  cero clics de paginación, `complete: true` según el lector compartido.
