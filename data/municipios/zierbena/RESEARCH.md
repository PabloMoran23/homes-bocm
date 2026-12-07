# Zierbena: fuentes oficiales y cobertura

## Tablón municipal

La captura usa el tablón público del Ayuntamiento, que permite consultar los anuncios sin iniciar sesión:

- [Tablón de anuncios en castellano](https://www.zierbena.net/es-ES/Ayuntamiento/Tablondeanuncios/Paginas/default.aspx)
- [Iragarki taula en euskera](https://www.zierbena.net/eu-ES/Udala/Iragarkitaula/Orriak/default.aspx)

Ambas páginas indican 135 documentos y ofrecen paginación de 15 elementos. Se recorrieron las nueve páginas de cada versión, desde la portada hasta `?page=9` (16 páginas siguientes en total; no se volvió a solicitar `?page=1`, que equivale a la portada). No hubo páginas fallidas ni límites alcanzados. El lector devuelve la unión bilingüe y elimina duplicados por nombre de documento: 135 documentos por idioma, 111 compartidos y 159 registros únicos. La última captura local, realizada el 2026-12-06, escribió 159 filas y `complete: true`.

Páginas consultadas:

- Castellano: [portada](https://www.zierbena.net/es-ES/Ayuntamiento/Tablondeanuncios/Paginas/default.aspx), [página 2](https://www.zierbena.net/es-ES/Ayuntamiento/Tablondeanuncios/Paginas/default.aspx?page=2), [página 3](https://www.zierbena.net/es-ES/Ayuntamiento/Tablondeanuncios/Paginas/default.aspx?page=3), [página 4](https://www.zierbena.net/es-ES/Ayuntamiento/Tablondeanuncios/Paginas/default.aspx?page=4), [página 5](https://www.zierbena.net/es-ES/Ayuntamiento/Tablondeanuncios/Paginas/default.aspx?page=5), [página 6](https://www.zierbena.net/es-ES/Ayuntamiento/Tablondeanuncios/Paginas/default.aspx?page=6), [página 7](https://www.zierbena.net/es-ES/Ayuntamiento/Tablondeanuncios/Paginas/default.aspx?page=7), [página 8](https://www.zierbena.net/es-ES/Ayuntamiento/Tablondeanuncios/Paginas/default.aspx?page=8), [página 9](https://www.zierbena.net/es-ES/Ayuntamiento/Tablondeanuncios/Paginas/default.aspx?page=9).
- Euskera: [portada](https://www.zierbena.net/eu-ES/Udala/Iragarkitaula/Orriak/default.aspx), [página 2](https://www.zierbena.net/eu-ES/Udala/Iragarkitaula/Orriak/default.aspx?page=2), [página 3](https://www.zierbena.net/eu-ES/Udala/Iragarkitaula/Orriak/default.aspx?page=3), [página 4](https://www.zierbena.net/eu-ES/Udala/Iragarkitaula/Orriak/default.aspx?page=4), [página 5](https://www.zierbena.net/eu-ES/Udala/Iragarkitaula/Orriak/default.aspx?page=5), [página 6](https://www.zierbena.net/eu-ES/Udala/Iragarkitaula/Orriak/default.aspx?page=6), [página 7](https://www.zierbena.net/eu-ES/Udala/Iragarkitaula/Orriak/default.aspx?page=7), [página 8](https://www.zierbena.net/eu-ES/Udala/Iragarkitaula/Orriak/default.aspx?page=8), [página 9](https://www.zierbena.net/eu-ES/Udala/Iragarkitaula/Orriak/default.aspx?page=9).

Los documentos enlazados incluyen asuntos variados —por ejemplo, [un aviso sobre Kantauri Fest](https://www.zierbena.net/es-ES/Ayuntamiento/Tablondeanuncios/Documents/20260928-bando-kantauri-fest.pdf), empleo, ayudas, tributos, cuentas y planeamiento— y se capturan sin filtrar por materia. Se guardan título, URL, nombre de documento, adjuntos por idioma y la fecha `fecha_documento` solo cuando el nombre oficial del archivo empieza con una fecha válida `YYYYMMDD` (149 de 159 registros; rango 2021-03-08 a 2026-11-24). La lista no muestra fechas de publicación o fin, categoría, procedimiento ni descripción; esos campos quedan vacíos, sin inferirlos del contenido o del título. Las filas nuevas quedan pendientes de clasificación en el pipeline.

El portal ofrece además el [perfil municipal de contratante](https://www.zierbena.net/es-ES/Ayuntamiento/Perfil-Contratante/Paginas/Listado.aspx). Es un servicio de contratación separado, no una sección del tablón, y queda fuera de esta captura. No se encontró un archivo de números del Boletín Oficial de Bizkaia dedicado a Zierbena; el boletín provincial general no forma parte del alcance. El Ayuntamiento enlaza anuncios oficiales concretos del boletín desde sus páginas municipales cuando corresponde.

## Planeamiento y proyectos

Se verificó una fuente municipal diferenciada de planeamiento: [Urbanismo](https://www.zierbena.net/es-ES/Ciudadania/Urbanismo/Paginas/default.aspx) enlaza el [PGOU en tramitación](https://www.zierbena.net/es-ES/Ciudadania/Urbanismo/Paginas/plan-general-de-ordenacion-urbana.aspx), con fases desde preavance hasta aprobación definitiva, y su página de [aprobación inicial](https://www.zierbena.net/es-ES/Ciudadania/Urbanismo/Paginas/PGOU_03-Aprobacioninicial.aspx). También se publica la [modificación puntual de las Normas Subsidiarias para la zona de servicio del Puerto de Bilbao](https://www.zierbena.net/es-ES/Ciudadania/Urbanismo/Paginas/2026-modificacion-puntual-de-las-normas-subsidiarias-de-zierbena-relativas-a-la-zona-de-servicios-de-el-puerto.aspx), con anuncio, documentación normativa y ambiental y material de participación. El adaptador conserva estos dos expedientes en el flujo normal de proyectos, sin fechas ni geometría no acreditadas.

La referencia urbanística vigente también está en la página municipal de [Normas Subsidiarias](https://www.zierbena.net/es-ES/Ciudadania/Urbanismo/Paginas/normas-subsidiarias.aspx). No se habilita un registro de licencias porque no se verificó un inventario público fiable de licencias concedidas. `schedule.enabled` y `licencias.enabled` se mantienen en `false`; `geocode.jitter_missing` es `false`.

## Evidencia local y verificación

- Captura de anuncios: [`evidence/anuncios.jsonl`](../../../../evidence/anuncios.jsonl) — 159 registros.
- Estado de anuncios: [`evidence/anuncios_state.json`](../../../../evidence/anuncios_state.json) — `complete: true`, 16 páginas siguientes recorridas.
- Proyectos: [`evidence/proyectos.jsonl`](../../../../evidence/proyectos.jsonl) — 2 registros oficiales de planeamiento.
- Pruebas: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_zierbena` — 3 pruebas correctas, incluida paginación y un aviso no urbanístico.
