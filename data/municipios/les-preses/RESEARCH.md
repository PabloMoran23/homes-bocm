# Les Preses — INE 17139

## Fuentes oficiales revisadas

- [Web oficial municipal](https://lespreses.cat/) enlaza el tablón de la sede.
- [Ficha municipal del Tauler d'edictes i anuncis](https://seu-e.cat/ca/web/lespreses/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis) identifica el espacio oficial municipal y enlaza el e-TAULER.
- [e-TAULER de Les Preses](https://tauler.seu-e.cat/inici?idEns=1713900000) es el espejo oficial dedicado del Consorci AOC. La SPA usa el endpoint público `https://tauler.seu-e.cat/api/edictes`, con `ens=1713900000`. El interfaz ofrece pestañas de anuncios activos e históricos.
- [Seu electrònica](https://seu-e.cat/ca/web/lespreses/seu-electronica) publica accesos separados al perfil de contractant y a información urbanística. El perfil de contractant es un servicio de contratación separado y no se suma al tablón; el BOP de Girona es un boletín provincial general, también fuera de esta captura.
- La sede cataloga páginas de planeamiento urbanístico y proyectos ejecutivos, pero no se verificó un feed público completo y fiable de proyectos para una extracción normalizada. `proyectos.enabled` queda desactivado; esto no afecta al tablón.

## Captura y cobertura

Lectura en vivo el 2026-12-06 mediante `municipio.anuncios_runner.update`; el manifest apuntó el directorio de salida a `evidence/`. El lector consultó ambas pestañas API sin filtros por materia o fecha, 19 páginas en total: 1 activa y 18 históricas. El API informó 10 anuncios activos y 449 históricos. La unión, deduplicada por identificador estable AOC, produjo 459 anuncios; estado `complete: true`, sin páginas fallidas ni límite alcanzado. Se recorren todos los resultados paginados disponibles en el tablón activo e histórico.

Los 459 registros traen fecha de publicación explícita. El lector conserva también fecha de retirada cuando está disponible, título, descripción, identificador oficial, URL pública de detalle y todas las clasificaciones originales (materia y tipo de documento). La página de lista no expuso referencias de expediente, procedimiento ni adjuntos en la inspección; por eso quedan vacíos. No se inventan fechas. Las nuevas capturas se marcan `pendiente` para clasificación posterior.

La captura verificable queda preservada en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`. Son páginas de lista del e-TAULER y no incluyen anuncios retirados que el propio histórico ya no exponga ni notificaciones sujetas a restricciones de privacidad. No se detectó una lista municipal paralela separada que sustituya este e-TAULER. Las publicaciones de planeamiento que aparezcan en el tablero sí se capturan como anuncios, aunque no exista feed de proyectos normalizado.

## Validación

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_les_preses`: 2 tests passed; comprueba metadata de anuncio no urbanístico y paginación.
- Captura en vivo con el runner: `status=ok`, 459 filas, 17 páginas adicionales, `truncated=false`.
