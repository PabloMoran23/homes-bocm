# Horche: investigación de anuncios y planeamiento

Fecha de captura y revisión: 2026-12-06 (Europe/Madrid).

## Anuncios municipales

Se identificaron dos listas oficiales dentro del alcance municipal:

1. [Tablón de anuncios de la Sede Electrónica de Horche](https://horche.sedelectronica.es/board/), plataforma Gestiona. La sede municipal [confirma este acceso](https://www.horche.org/ayuntamiento/sede-electronica). El tablón mostraba `Todos` y 4 avisos activos en la lectura. Se conservaron documento, expediente, procedimiento, categoría, descripción y fecha de publicación según aparecían en sus filas.
2. Archivo municipal [Anuncios, Bandos y Edictos](https://www.horche.org/ayuntamiento/anuncios), publicación del propio Ayuntamiento. Expone paginación de 20 elementos. Se recorrieron los offsets 0, 20, 40, 60, 80 y 100: 20 + 20 + 20 + 20 + 20 + 5 = 105 avisos, sin enlace a una página posterior. Cada aviso enlaza a su ficha municipal. Se extrajeron fecha efectiva, título, texto y enlaces a adjuntos cuando estaban publicados.

La captura de `municipio.anuncios_runner.update` terminó con `status=ok`, `rows=109`, `clicks=7`, `truncated=false` y `complete=true`. Los 7 listados visitados fueron el tablón activo y las seis páginas del archivo; se consultaron también las 105 fichas enlazadas del archivo. Los dos listados no tenían copias coincidentes por título y fecha. Los identificadores resultaron únicos. La salida está en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`; los HTML recibidos se preservaron en `evidence/horche-source/`.

Metadatos observados en la captura: fechas de publicación en los 109 registros, desde `2022-01-19` hasta `2026-12-04`; el tablón activo aporta categoría, procedimiento y expediente en sus 4 avisos. El archivo municipal no muestra esas tres columnas. Se obtuvieron descripciones en los 109 registros y enlaces de adjunto en 18 fichas. La clasificación quedó en `pendiente` para todos, como dispone el flujo compartido.

No se incorporó el [BOP general de Guadalajara](https://boletin.dguadalajara.es/boletin/), el perfil de contratante ni otros servicios provinciales generales: son feeds separados y no forman parte del tablón municipal. El enlace al [portal de empleo municipal](https://www.horche.org/tramites/listado-de-tramites/empleo/empleo-publico) remite a procesos abiertos en la sede; no es una lista de anuncios distinta.

## Planeamiento y proyectos

El Ayuntamiento publica una fuente temática municipal de [Planeamiento y Disciplina Urbanística](https://www.horche.org/servicios/urbanismo/planeamiento-urbanistico), que describe el Plan de Ordenación Municipal y el Programa de Actuación Urbanizadora de los sectores 22+23+24. La ficha documenta aprobación inicial de las bases el `2025-01-28`, publicación inicial en BOP el `2025-02-21` y publicación definitiva en DOCM el `2025-05-16`. Se conserva como salida de proyectos separada de anuncios, sin geometría ni `publication_ready`; la captura local generó un registro en `evidence/proyectos.jsonl`.

## Estado y límites

No se observaron páginas fallidas, bucles ni topes de paginación en la captura. El archivo municipal permite consulta de los 105 elementos expuestos actualmente; no se interpreta como archivo histórico completo más allá de lo que ofrece su paginador. Los avisos previos retirados de la sede electrónica no se capturan desde el tablón activo. Los avisos que el Ayuntamiento sí mantiene en su archivo municipal se cubren desde la lista anterior.

Licencias y agenda quedan desactivadas porque no se verificó un registro público adecuado para esos conjuntos. `geocode.jitter_missing` permanece en `false`.

## Validación

Comando: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_horche`.

Resultado: 3 pruebas correctas. Cubren el análisis de un anuncio de empleo (no urbanismo), conservación de categoría/procedimiento/expediente/fecha, y recorrido del archivo con dos páginas.
