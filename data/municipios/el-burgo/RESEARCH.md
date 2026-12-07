# El Burgo — fuentes municipales

## Tablón oficial de anuncios

- Tablón público Gestiona: <https://elburgo.sedelectronica.es/board/>.
- La página del tablón identifica la sede y muestra el encabezado «Tablón de anuncios». Se leyó directamente con el lector compartido `municipio.gestiona_board`; no se aplican filtros de tema, categoría ni fecha.
- Captura en `evidence/`: `el-burgo-board.html` conserva el HTML público; `anuncios.jsonl` y `anuncios_state.json` conservan la salida de `municipio.anuncios_runner.update`.
- Lectura en vivo del 2026-12-06: una página visitada, cinco anuncios únicos, cero clics de paginación, `truncated=false` y `complete=true`. El tablón no mostró el control «Mostrar más» en esta lectura.
- Los cinco registros corresponden a publicaciones fechadas entre 2026-10-06 y 2026-12-04. La fuente facilita título, enlace individual de previsualización, expediente, procedimiento, categoría original (`Anuncios`), descripción y fecha de publicación. No mostró fecha de fin. Los enlaces de previsualización son las referencias documentales disponibles desde el tablón.
- Se incluyen materias diversas: anuncio de expropiación urbanística, criterios de selección de puestos de trabajo, anuncio relacionado con PFEA, resolución de bases de empleo y ordenanza fiscal. El conjunto no se limita a urbanismo.
- No se encontró un archivo histórico público ni un tablón municipal dedicado adicional. El tablero presenta los avisos expuestos; las publicaciones que hayan dejado de exponerse pueden no aparecer. La ruta de inicio `/info`, `/info.0`, el sitemap `/sitemap` y la normativa `/normative` dieron redirecciones en bucle al consultarse. El enlace directo `/board/` sí es accesible y permite la lectura completa de su lista actual.
- El tablón enlaza un Perfil de Contratante externo. Se conserva como enlace útil, pero el servicio de contratación independiente no forma parte del tablón municipal. Los anuncios publicados en el BOP provincial tampoco constituyen un feed municipal dedicado; no se añade el BOP general a esta captura.

## Planeamiento y proyectos

- No se verificó un inventario municipal fiable y actualizado de proyectos o actuaciones de planeamiento; por eso `proyectos.enabled: false`.
- Hay un anuncio oficial histórico del BOJA relativo a la aprobación inicial del PGOU, publicado el 2019-03-15: <https://www.juntadeandalucia.es/boja/2019/51/107>. Sirve como referencia documental, pero no acredita un feed vigente de proyectos municipales.
- El visor SITUA de la Junta es una fuente territorial regional útil: <https://www.juntadeandalucia.es/organismos/viviendajuventudyordenaciondelterritorio/areas/urbanismo/situa.html>. No se verificó allí un inventario de actuaciones municipales actuales que permitiera una salida de proyectos.
- Licencias y calendario quedan desactivados; no se encontró un registro de licencias concedidas que se pueda capturar de forma fiable. `geocode.jitter_missing` permanece en `false`.

## Verificación

- Ejecutado con `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_el_burgo`: dos pruebas aprobadas. Cubren un aviso no urbanístico y la lectura de más de una página, incluida la deduplicación y el estado de finalización.
- Ejecutada la captura real con `load_manifest('el-burgo')`, `manifest._output_dir = evidence/` y `municipio.anuncios_runner.update(manifest)`: `status=ok`, cinco filas, cero clics, `truncated=false`.
