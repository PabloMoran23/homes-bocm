# Ribamontán al Mar: fuentes municipales

Revisión y captura: 2026-12-07. Acceso público de solo lectura.

## Tablón oficial de anuncios

- Fuente consultada: [Tablón de anuncios de la sede electrónica municipal](https://ribamontanalmar.sedelectronica.es/board/), servido por Gestiona. La portada de la sede [muestra el tablón de anuncios](https://ribamontanalmar.sedelectronica.es/info.0).
- Se usa el lector compartido `municipio.gestiona_board`; el manifest mantiene `anuncios.enabled: true` y fija la URL oficial del tablón.
- Captura en `evidence/anuncios.jsonl` y estado en `evidence/anuncios_state.json`, generados con `municipio.anuncios_runner.update` y `manifest._output_dir` asignado a `evidence/`.
- Resultado: 49 avisos, 4 peticiones «Mostrar más» después de la carga inicial (5 páginas/cargas en total), `truncated=false`, `complete=true`. No hubo páginas fallidas ni repetidas.
- La captura contiene avisos de todas las categorías que devuelve la sede: Ordenanzas y reglamentos (26), Empleo Público (10), Anuncios (9), Ayudas y Subvenciones (3) y Órganos de gobierno (1). Se conservan las categorías originales; no se filtró por tema o fecha.
- Fecha de publicación explícita presente en 49/49 avisos: rango 2017-02-22 a 2026-12-02. Fecha fin explícita: 0/49. Expediente, procedimiento, categoría, descripción y UUID de documento presentes en 49/49.
- Ejemplo no urbanístico comprobado: «Segunda Convocatoria de Pruebas de selección LIMPIEZA Y MANTENIMIENTO PLAYAS Y ENTORNOS NATURALES-COLABORACIÓN EVENTOS-INVIERNO 27», categoría «Empleo Público», expediente 437/2026, publicado 2026-12-02.
- La página pública expone paginación dinámica mediante «Mostrar más». No se observó en la página cargada un enlace u opción de archivo histórico separado; por ello solo se reporta el listado accesible por el tablón. No se encontró una réplica oficial municipal adicional.
- El Ayuntamiento ofrece además su [Perfil del Contratante](https://www.ribamontanalmar.es/perfil-del-contratante/), que enlaza a perfiles en PLACSP y a la [lista municipal de contratos](https://ribamontanalmar.sedelectronica.es/contractor-profile-list). Son servicios de contratación separados y no se incorporan a esta captura. El [Boletín Oficial de Cantabria](https://boc.cantabria.es/) es el boletín provincial general y tampoco forma parte del tablón municipal.

## Planeamiento / salida normal de proyectos

- Fuente municipal: [página del Plan General de Ordenación Urbana](https://www.ribamontanalmar.es/area-ciudadana/plan-general-de-ordenacion-urbana/). Publica la carpeta completa de documentación oficial del PGOU y la [guía de criterios interpretativos, fechada en diciembre de 2024](https://www.ribamontanalmar.es/wp-content/uploads/sites/3/2016/02/20241204_Comunicaci%C3%B3n_Comunicaci%C3%B3n_Criterios-Interpretativos-del-PGOU-de-Ribamont%C3%A1n-al-Mar-Diciembre-2024.pdf), con enlace a la [carpeta documental del plan](https://www.dropbox.com/scl/fo/7zvy6peo3vwkyy46cmz7t/AHCXLXKX4zZaECTBSw3SNo4?rlkey=7by6qx64g8up893joku4gywzf&dl=0).
- La salida municipal de proyectos registra el PGOU como planeamiento vigente, sin inventar fecha de aprobación o geometría. La página acredita que es el PGOU municipal y ofrece su documentación oficial.
- No se verificó un feed público completo de expedientes de planeamiento individualizados; la cobertura de proyectos es limitada al instrumento general publicado.
- Licencias y agenda se mantienen desactivadas; no se encontró un registro fiable de licencias concedidas ni una agenda municipal oficial de publicaciones de proyectos. `geocode.jitter_missing` queda en `false`.

## Pruebas

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_ribamontan_al_mar` ejecuta 3 pruebas satisfactorias. Incluyen preservación de una categoría de empleo no urbanística y paginación de dos cargas simulada con el lector Gestiona compartido.
