# Ribera Baja / Erriberabeitia — investigación municipal

## Cobertura de anuncios

Fuentes oficiales leídas en modo público y de solo lectura el 2026-12-06:

- [Tablón de Edictos de la sede electrónica eXperta](https://udalenegoitza.araba.eus/erriberabeitia/web/tablonEdictos.do?opcion=0&entidad=RBAJA&idioma=1), enlazado desde la web municipal. La consulta pública se envió con un intervalo amplio desde 1900 para no conservar el filtro inicial de tres meses. La respuesta expuso dos anuncios, ambos publicados el 2026-11-20; fechas de retirada 2026-12-14 y 2027-01-04. Se conservaron descripción, expediente, procedencia, número de boletín y los enlaces directos a los documentos públicos. La respuesta no ofreció páginas adicionales.
- [Archivo municipal de anuncios BOTHA](https://www.riberabaja.eus/botha/), una página de archivo con 52 publicaciones únicas. Fechas visibles: 2025-01-10 a 2026-11-25. Se guardaron título, fecha, número BOTHA/anuncio y PDF oficial de cada entrada. La página no ofrece paginación.
- [Noticias municipales](https://www.riberabaja.eus/noticias/), cuya descripción oficial indica que publica actualidad municipal, convocatorias, licitaciones, bandos y subvenciones. Se recorrieron las 25 páginas enlazadas, sin filtrar por materia, categoría ni fecha: 289 entradas entre 2024-01-22 y 2026-12-03. La lista muestra título, fecha, categoría editorial y enlace al artículo; no expone en sus tarjetas descripción, expediente ni adjuntos.

La captura obtuvo 289 entradas de Noticias, 52 del archivo BOTHA y 2 del tablón eXperta. Se fusionaron cinco coincidencias entre fuentes (tres Noticias/BOTHA y las dos exposiciones eXperta/BOTHA), para un total deduplicado de 341 anuncios. El recorrido visitó 28 páginas/solicitudes en total (25 + 1 + 2); el estado local queda `complete: true`, sin páginas fallidas, bucles ni topes alcanzados. Todos los registros tienen fecha de publicación documentada. Cada fila conserva su enlace público absoluto y su categoría/procedencia original cuando la fuente la muestra. Los registros nuevos quedan como `pendiente` para clasificación posterior.

El archivo BOTHA municipal es una réplica dedicada; no se consultó el buscador general del BOTHA. La web municipal enlaza además el [Perfil del Contratante de Euskadi](https://www.contratacion.euskadi.eus/informacion-general-perfil-contratante/webkpe00-kpeperfi/es/), que es una plataforma de contratación separada y queda fuera de esta captura. Estas fuentes separadas no forman parte del tablón municipal.

## Planeamiento y resto de salidas

La página oficial [Urbanismo](https://www.riberabaja.eus/urbanismo/) publica el PGOU de Ribera Baja, su aprobación inicial y la documentación de la modificación inicialmente aprobada. La aprobación inicial del PGOU está fechada expresamente el 2021-11-08. Se conserva un registro de proyecto con 168 enlaces PDF municipales, sin fecha de publicación inventada ni geometría de actuación validada (`publication_ready: false`). Por ello `proyectos.enabled: true`.

No se verificó un registro público de licencias concedidas (`licencias.enabled: false`). `schedule.enabled: false` y `geocode.jitter_missing: false`.

## Evidencia y validación

- `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`: salida de `municipio.anuncios_runner.update` con 343 filas y `complete: true`.
- `evidence/proyectos.jsonl`: salida de proyecto con un registro PGOU.
- Parser determinista: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_ribera_baja` — 5 pruebas correctas. Incluye anuncio no urbanístico y recorrido paginado.
