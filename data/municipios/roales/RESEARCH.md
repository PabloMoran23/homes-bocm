# Roales (49178): fuentes y cobertura

## Tablón municipal

- Fuente oficial: [Tablón de anuncios de la sede de Roales](https://roales.sedelectronica.es/board/).
- La portada oficial [https://roales.sedelectronica.es/info.0](https://roales.sedelectronica.es/info.0) muestra un aviso y el enlace «Más publicaciones», que lleva al mismo tablón. En la lectura del 2026-12-07 ambas páginas mostraron el mismo aviso.
- Se siguió la lista con «Mostrando: Todos» y no se aplicaron filtros de fecha, categoría o texto. La lectura real visitó 1 página del tablón (0 clics de paginación) y 1 página pública del documento enlazado. El lector compartido Gestiona devuelve `truncated=false`; el estado guardado en `evidence/anuncios_state.json` indica `complete=true`, con 1 aviso.
- Registro capturado: título `06_Anuncio licitación`; publicación `2026-12-03`; expediente `205/2026`; procedimiento `Contrataciones Patrimoniales`; categoría `Anuncios`; descripción `Anuncio barra Nochevieja y San Sebastián`. El documento público enlazado informa creación `2026-12-02`, formato PDF y ofrece «Descargar una copia». Se guardó la URL oficial de vista y el enlace de descarga en el registro de evidencia. El aviso es de contratación, no de urbanismo, y se conserva sin clasificación editorial (`pendiente`).
- La página del documento y su copia: [vista del documento](https://roales.sedelectronica.es/preview-document/23445e96-8db6-4dd5-8a0b-3aa71e2a8f19). La URL de descarga la genera Gestiona en cada sesión, por eso se conserva en la captura y no se fija en este informe.
- No se encontró un archivo histórico propio del tablón: la página anuncia todos los avisos expuestos, no ofrece un selector de archivo y su enlace «Más publicaciones» vuelve a `/board`. La sección de transparencia [https://roales.sedelectronica.es/transparency](https://roales.sedelectronica.es/transparency) es un índice temático de información pública, no un archivo del tablón. La opción «Archivo» de la navegación tampoco lleva a un listado histórico de avisos.
- No se encontró un espejo municipal del tablón alojado por la Diputación. El [BOP de Zamora](https://www.diputaciondezamora.es/) es el boletín provincial general; queda fuera del capture municipal. El [perfil de contratante](https://contrataciondelestado.es/wps/poc?uri=deeplink:perfilContratante&idBp=xSrcKi%2Fctb0%3D) es un servicio separado de contratación, también fuera de esta captura. Se incluyen en este informe como enlaces útiles; la exclusión de esos feeds no hace incompleto el tablón.

## Planeamiento y otros productos

- No se verificó un feed municipal fiable que enumere expedientes o instrumentos de planeamiento vigentes. La página de transparencia tiene una sección temática de urbanismo, pero no es un inventario de planeamiento ni un feed de publicaciones. Por ello `proyectos.enabled=false`; la cobertura de proyectos queda desactivada hasta que exista una fuente municipal verificable.
- `licencias.enabled=false`: no se verificó un registro público de licencias concedidas. `schedule.enabled=false` y `geocode.jitter_missing=false` según el alcance de este municipio.

## Implementación y validación

- El manifest fija el código INE `49178`, Zamora y Castilla y León, y habilita el tablón oficial.
- `RoalesAyuntamientoAdapter` delega la lectura y paginación del tablón en `municipio.gestiona_board.read_board`; además sigue la vista pública enlazada para conservar el enlace PDF de descarga disponible. Los fallos al recuperar una vista de documento dejan los avisos obtenidos, con `truncated=true`.
- Validación: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_roales` pasó (2 tests: aviso no urbanístico y paginación con más de una página).
- Captura en vivo mediante `municipio.anuncios_runner.update` con `_output_dir` apuntando a `evidence/`: `status=ok`, 1 aviso, 0 clics adicionales, `truncated=false`. Evidencia local: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.
