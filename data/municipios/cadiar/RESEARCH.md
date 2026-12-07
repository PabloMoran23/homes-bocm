# Cádiar — INE 18035

## Fuentes oficiales de anuncios

El manifest habilita la captura de anuncios y apunta al tablón oficial de Gestiona:

- Tablón completo de la sede: https://cadiar.sedelectronica.es/board/
- Sede electrónica y acceso anunciado al tablón: https://cadiar.sedelectronica.es/
- Archivo municipal «Tablón de anuncios y edictos»: https://cadiar.es/ayuntamiento/tablon-de-anuncios-y-edictos/

La sede usa Gestiona; el adaptador llama al lector compartido `municipio.gestiona_board.read_board` y une sus registros con el archivo web municipal. La página antigua del ayuntamiento publica adjuntos descargables enlazados desde tarjetas `.ficha_pdf`; se recorren los enlaces de paginación explícitos cuando existan. La captura observada no tenía enlace siguiente. Los PDF se dejan como adjuntos y no se descargan para crear anuncios adicionales.

## Captura real

Ejecución el 6 de diciembre de 2026 mediante `municipio.anuncios_runner.update`, con `manifest._output_dir = evidence/`:

- Gestiona: una página del tablón, 6 anuncios, 0 clics de «Mostrar más»; fechas explícitas entre 2026-10-29 y 2026-12-04.
- Archivo municipal: una página, 3 anuncios, 0 páginas siguientes; fechas explícitas 2018-12-04, 2019-01-24 y 2019-08-20.
- Unión deduplicada: 9 registros, `truncated: false`, todos pendientes de clasificación. Evidencia local: `evidence/anuncios.jsonl`, `evidence/anuncios_state.json`, `evidence/cadiar_sede_board.html` y `evidence/cadiar_archivo_tablon.html`.

El tablón Gestiona mostró los expedientes 680/2026 y 679/2026 (Empleo Público; Selecciones de Personal y Provisiones de Puestos), 378/2025 y 628/2026 (Anuncios), 404/2025 (Urbanismo; Planeamiento de Desarrollo) y 646/2026 (Anuncios; Procedimiento Genérico). Se conservaron los títulos, descripciones, categoría, procedimiento, expediente, fecha de publicación y enlaces `preview-document` que ofrece el tablón. No se publicaban fechas de fin. El archivo municipal no muestra categoría, procedimiento ni expediente en sus tarjetas; esos campos se dejan vacíos. Sus tres registros tienen enlace PDF oficial, título, descripción cuando está publicada y fecha explícita.

La sede manda desde su portada `/` a `/info` y `/info.0`; la ruta `/info.0` entró en un bucle de redirección HTTP 302 durante la consulta directa. La búsqueda pública devuelve una portada con un extracto de anuncios y «Más publicaciones», pero no un archivo distinto. Se consultó la alternativa oficial accesible `/board/`, que expuso el tablón completo con seis filas y sin paginador «Mostrar más», y el archivo de edictos de la web municipal. Por eso el extracto de portada no se cuenta como una fuente separada ni la incidencia impide capturar los dos listados oficiales accesibles. No se encontró una réplica municipal dedicada en la Diputación. El BOP de Granada general y el perfil de contratante son feeds distintos, por lo que se mencionan como enlaces de consulta y se excluyen de la cobertura municipal del tablón:

- BOP de Granada: https://bop.dipgra.es/
- Perfil del contratante del ayuntamiento, enlazado desde su web: https://cadiar.es/ayuntamiento/

## Planeamiento y otros flujos

El tablón incluye avisos de urbanismo, incluido «Anuncio de consulta previa UE13a» (fecha de publicación 2026-11-13; expediente 404/2025). Esto se conserva en anuncios. No se verificó un inventario o feed municipal fiable y completo de planeamiento independiente, por lo que `proyectos.enabled` permanece en `false`; no se fabrican registros de proyectos desde anuncios. `licencias.enabled` y `schedule.enabled` están desactivados y `geocode.jitter_missing` es `false`.

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_cadiar -v`: correcto (2 tests). Se prueba la conservación de un aviso de empleo no urbanístico y la lectura de más de una página, con deduplicación. La captura en vivo devolvió 9 filas con estado `ok`.
