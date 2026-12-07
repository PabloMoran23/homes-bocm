# Torreorgaz — INE 10193

Investigación y captura: 6 de diciembre de 2026.

## Anuncios oficiales

Fuente primaria: [Tablón de anuncios de la Sede Electrónica de Torreorgaz](https://torreorgaz.sedelectronica.es/board/), plataforma Gestiona. La [portada de la sede](https://torreorgaz.sedelectronica.es/info.0) enlaza al mismo tablón y muestra una selección de publicaciones recientes. El manifest usa el lector compartido Gestiona y fija la URL oficial del tablón.

La lectura en vivo solicitada mediante `municipio.anuncios_runner.update` visitó la página inicial y realizó un clic AJAX en «Mostrar más». Recuperó **11 anuncios**, terminó sin límite ni error (`truncated: false`, `complete: true`) y los guardó en `evidence/anuncios.jsonl` con su estado en `evidence/anuncios_state.json`. La página inicial no representa todo el listado: fue necesario el clic de paginación.

La captura incluyó todas las categorías expuestas: 6 registros con categoría original «Empleo Público» y 5 con «Ayudas y Subvenciones». Los 11 muestran el procedimiento original «Subvenciones Solicitadas a Otra Administración». La sede proporcionó título, URL de previsualización, expediente y fecha explícita; las fechas observadas van de **2025-12-16** a **2026-12-01**. El lector conserva categoría, procedimiento y descripción, y las nuevas filas quedan `pendiente` de clasificación.

En la portada aparece además un enlace llamado «Archivo» dentro de un listado de áreas de información. Al abrirlo sin autenticación, la sede devuelve «Identificación electrónica» y exige identificarse; no se expone allí un archivo público de anuncios que pueda capturarse en modo de solo lectura. No se halló un archivo municipal independiente adicional. El BOP de Cáceres es un boletín provincial general, no un tablón municipal ni un archivo de ediciones dedicado a Torreorgaz, por lo que queda fuera de esta captura. Enlaces útiles: [BOP Cáceres](https://bop.dip-caceres.es/) y [búsqueda de anuncios del BOP](https://bop.dip-caceres.es/bop/).

## Planeamiento

Fuente oficial diferenciada del tablón: [seguimiento SITEX del Plan General Municipal de Torreorgaz](https://sitex.juntaex.es/SITEX/planeamiento?ptofigura=37074), de la Junta de Extremadura. SITEX expone su inventario municipal a través de la consulta `listadoresultadossigcat`, seleccionando Torreorgaz (`municipioseleccionado=480`), y vincula cada ficha con una URL oficial `viewsigcat`. La extracción visitó esa consulta y registró **15 instrumentos y modificaciones**: 4 en estado `V`, 10 `NV` y 1 `TR`. Once tienen fecha de publicación de aprobación definitiva explícita, entre **1980-05-13** y **2026-01-29**; cuatro no la muestran. Se preservan las fechas documentadas, el título, estado SITEX, identificador estable y enlace a la ficha. Las fichas no se abrieron individualmente y no se atribuyen documentos o geometrías que no se hayan capturado.

Este inventario registral es una fuente fiable de planeamiento publicado y justifica `proyectos.enabled: true`. No es un feed de anuncios generales ni sustituye al tablón. `licencias.enabled` y `schedule.enabled` quedan desactivados, y `geocode.jitter_missing` permanece en `false`.

## Comprobaciones y límites

- Captura municipal de avisos: `evidence/anuncios.jsonl` (11 filas) y `evidence/anuncios_state.json` (`complete: true`).
- Inventario de planeamiento: `evidence/proyectos.jsonl` (15 filas; sin geometrías ni afirmaciones de publicación del anuncio municipal).
- Pruebas: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_torreorgaz`.
- No se consultaron ni incorporaron el DOE, el BOP general, licitaciones independientes ni servicios privados como feeds del tablón municipal. El DOE y el BOP pueden servir para localizar anuncios concretos, pero no son archivos municipales dedicados.
