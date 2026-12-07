# Artajona — INE 31038

Verificación de fuentes y captura en vivo: 6 de diciembre de 2026.

## Tablón municipal y archivo

- [Tablón oficial de la sede electrónica](https://sedeelectronica.artajona.net/tablondeanuncios/default.aspx) — HTTP 200. La portada municipal enlaza “Tablón de anuncios” a esta misma sede.
- [Archivo de anuncios retirados](https://sedeelectronica.artajona.net/tablondeanuncios/default.aspx?pub=false) — HTTP 200. El selector está en “Todos los años” y “Todas las áreas”; se recorrieron las 8 páginas mediante el postback público del selector, sin filtrar por fechas, materias o categorías.
- [RSS oficial](https://sedeelectronica.artajona.net/tablondeanuncios/tablon_rss.aspx) — HTTP 200; confirma “No hay anuncios” en el tablón vigente. La página vigente también confirma que no se han encontrado anuncios.
- [Sitio municipal](https://www.artajona.net/) — su enlace “Tablón de anuncios” lleva al tablón anterior; no se identificó un segundo tablero municipal independiente.

La captura del archivo devolvió **235 anuncios únicos**, en páginas de 30, 30, 30, 30, 30, 30, 30 y 25 filas. Las fechas iniciales de exposición abarcan **2023-02-07 a 2026-05-22**; las fechas finales abarcan **2023-03-09 a 2026-06-12**. Por año de fecha inicial: 2023: 87, 2024: 40, 2025: 66 y 2026: 42. La lista vigente estaba vacía al capturar. Se siguieron los 235 detalles y se encontraron **471 enlaces a documentos**. El resultado `anuncios_state.json` indica `complete: true`, 7 cambios de página y 235 filas; no hubo fallos ni límites.

Cada ficha expone título, identificador, comienzo y fin de exposición, hora de sello y descargas oficiales. Las fechas de comienzo se guardan como `fecha_publicacion` porque la lista las rotula como el primer extremo de “Fecha”; el fin se guarda como `fecha_fin`. No se fabrican valores para expediente, descripción, categoría o procedimiento: aunque el formulario lista opciones de área, la ficha individual no asigna ni muestra una categoría o procedimiento. En la lectura verificada, esos cuatro campos no estaban expuestos por anuncio. Los detalles sí exponen Código de anuncio y sello temporal. Los adjuntos son referencias a documentos de la misma sede.

El archivo ofrece “Todos los años” y opciones 2011–2026; la vista sin filtro visitada devolvió los 235 registros indicados, con fechas únicamente desde 2023. No se usaron búsquedas por texto ni filtros por año o área. No se contaron como tablón municipal el [Boletín Oficial de Navarra](https://bon.navarra.es/es/inicio/) general ni los servicios de contratación enlazados desde la sede: son fuentes provinciales o de contratación separadas, no un espejo municipal dedicado. La réplica municipal identificada es la misma sede enlazada desde la web de Artajona.

## Planeamiento municipal

- [SIUN — Sistema de Información Urbanística de Navarra](https://administracionelectronica.navarra.es/SIUN_Consulta/Index.html#/instrumentos/PG) es el buscador público oficial que permite consultar instrumentos de planeamiento municipal, sus fases, fechas y documentación. La API pública utilizada por la propia aplicación es `https://administracionelectronica.navarra.es/SIUN_Consulta/api/`.
- La consulta `POST /Instrumentos/PG/default/false/{offset}/100`, con municipio SIUN 38 (ARTAJONA) y sin limitar por fecha ni por relación cronológica con el plan general, devolvió **141 instrumentos en 2 páginas**. Se visitaron los detalles oficiales de los 141; conservan las fechas definitivas (1977-08-10 a 2026-09-04), trámites, identificadores, URLs SIUN y 335 referencias documentales.
- La página municipal de [planes de ordenación urbana y convenios](https://www.artajona.net/transparencia/urbanismo-obras-publicas-y-medioambiente/planes-de-ordenacion-urbana-y-convenios-urbanisticos/) solo describe los documentos que deberían estar disponibles y no publica un inventario estructurado. SIUN sí ofrece un feed consultable y detalles por instrumento, por lo que `proyectos.enabled` queda activado.

No se dispone de geometrías parcelarias enlazadas a cada instrumento. Las coordenadas y geometría quedan vacías, `publication_ready` es false y no hay geocodificación sustitutiva. No se verificó un registro público de licencias concedidas; licencias y programación permanecen desactivadas.

## Captura y validación

- Captura municipal ejecutada con `municipio.anuncios_runner.update`; salida en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.
- Captura SIUN ejecutada mediante el adaptador y `load_portal_adapter`; `evidence/proyectos.jsonl` contiene 141 filas. La evidencia de origen queda en `evidence/source/` (HTML de listados y detalles, respuestas JSON de páginas e instrumentos SIUN).
- Pruebas: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_artajona` — **5 tests passed**, incluidos anuncio no urbanístico, recorrido multipágina, páginas fallidas, enlaces de documentos y fechas SIUN.
- La anotación local de entidades señaló `unknown_entity_spike` en 119/141 proyectos. El enriquecimiento de entidades requiere revisión posterior; no afecta al estado completo de la captura de anuncios.
