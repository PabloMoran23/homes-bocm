# Moriles — INE 14045

Investigación y captura verificable: 7 de diciembre de 2026.

## Tablón municipal y cobertura

Fuente oficial: [Tablón de edictos de la Sede Electrónica de Moriles](https://sede.eprinsa.es/moriles/tablon-de-edictos). Es el tablón propio del Ayuntamiento servido por EPRINSA/Diputación de Córdoba. El sitio municipal [moriles.es](https://moriles.es/) devuelve HTTP 403 a la lectura directa, pero el tablón oficial de la sede responde públicamente. Se comprobó el enlace dedicado `/moriles/tablon-de-edictos`, su interfaz identifica los listados de vigentes y caducados y los enlaces de detalle individual. No se encontró una segunda lista de edictos municipal. El listado histórico se consultó en su totalidad; no se usó el BOP provincial general ni el enlace independiente de contratación, que son feeds distintos del tablón dedicado.

La sede renderiza el tablón con JavaScript. El lector usa su API pública de consulta, solicita un token de sesión público de lectura y combina los listados «vigentes» y «caducados» sin criterios de tema ni fecha. Cada anuncio enlaza a su ficha oficial (`/edicto/<id>`); el API incluye nombres e identificadores de los documentos anexos y la ficha permite acceder a su descarga. Se conserva categoría y descripción originales. El API no expuso campos de expediente ni procedimiento en estos registros.

## Captura real

Se ejecutó `municipio.anuncios_runner.update` con `manifest._output_dir` en `evidence/`. Resultado: **680 anuncios únicos**, estado `complete: true`, sin páginas fallidas ni límite alcanzado. El API informó **13 vigentes** y **667 caducados/archivados**. Se visitaron **86 páginas del listado**: 2 vigentes y 84 del archivo, a 8 filas por página. La suma coincide con ambos `meta.totalCount`; la primera y última páginas del archivo y las páginas intermedias se recorrieron.

Los 680 anuncios tenían fecha de publicación documentada, entre **2019-07-05** y **2026-12-04**. Los 680 conservan descripción y categoría; hay 18 categorías publicadas, incluidas selección de personal (371), padrones cobratorios (112), pleno (62), anuncios varias materias (41), elecciones (22), urbanismo/proyectos (11), ordenanzas (8) y contratación administrativa (3). Se encontraron documentos nombrados para 679 anuncios, con **753 referencias de archivo** en total. No se inventan fechas, expedientes ni procedimientos ausentes. El lector conserva los registros nuevos como `clase: pendiente`.

Evidencia local de la captura: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

## Planeamiento / proyectos

No se verificó un índice oficial vivo y completo para recorrer todas las publicaciones de planeamiento; por eso `proyectos.enabled: false`. La web municipal deniega también los documentos directos con HTTP 403. Hay documentos oficiales indexados que sirven como referencias útiles, por ejemplo el [PGOU de Moriles publicado en BOJA (copia enlazada en moriles.es)](https://moriles.es/wp-content/uploads/2017/01/pgou_moriles_.pdf) y un [Estudio de Detalle SUNCO-R1](https://moriles.es/wp-content/uploads/2023/07/ESTUDIO-DE-DETALLE-SUNCO-R1-ERA-CHACON-.pdf), pero son documentos aislados y no constituyen un inventario actual completo. La búsqueda encontró además el [BOP de Córdoba](https://bop.dipucordoba.es/), feed provincial general fuera del alcance de esta captura municipal.

`licencias.enabled`, `schedule.enabled` y `geocode.jitter_missing` quedan desactivados.

## Pruebas

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_moriles`: correcto (3 tests). Se prueban una notificación no urbanística, la lectura de más de una página del archivo y la conservación de filas con estado truncado si falla una página posterior.
