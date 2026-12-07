# Badolatosa: investigación de anuncios y planeamiento

Verificación realizada el 2026-12-06 con acceso público de solo lectura.

## Tablón municipal

- Fuente oficial capturada: [e-Tablón de edictos de Badolatosa](https://sede.badolatosa.es/tablon-1.0/do/entradaPublica?ine=41014), alojado en la sede electrónica municipal `sede.badolatosa.es`.
- Es una lista municipal dedicada, identificada con INE `41014`; no es el BOP provincial general. El enlace «Tablón de anuncios» de la [sede electrónica](https://sede.badolatosa.es/opencms/system/modules/sede/elements/secciones/index) lleva a este sistema. Los tres documentos enlazados desde la página respondieron como PDF en el mismo host.
- Página recorrida: 1, con 3 de 3 edictos activos («Registros: 3, mostrando todos»); 0 páginas siguientes, 0 errores, `truncated=false`. IDs/referencias del origen: 400, 399 y 398. No se aplicaron filtros por asunto, fecha o materia.
- Captura en vivo de `municipio.anuncios_runner.update`: `status=ok`, 3 registros, 0 clics de paginación, `complete=true`; los tres quedan con `clase=pendiente` para clasificación posterior.
- Metadatos de fecha explícitos disponibles: publicación y caducidad. Fechas registradas: 400, publicación 2026-12-04 y caducidad 2026-12-15; 399, publicación 2026-12-04 y caducidad 2027-01-15; 398, publicación 2026-11-25 y caducidad 2026-12-07. Se conserva además la fecha/hora de publicación tal como aparece en la tabla. El listado aporta título, referencia/expediente, asunto de origen (`ALCALDIA`), origen/emisor cuando está rellenado, código de publicación y enlace PDF. No muestra descripción del contenido, procedimiento ni una categoría específica distinta del asunto; esos valores no se infieren.
- Cada PDF enlazado desde la fila se conservó como evidencia sin modificar, junto con el HTML de la lista, en `evidence/badolatosa_etablon/`.
- El tablón público observado muestra la lista actual y controles de búsqueda por fecha y asunto; no se encontró un archivo histórico público separado. Por eso se informa la cobertura observada como la lista activa accesible en la fecha de captura, no como un archivo histórico completo.

## Fuentes oficiales relacionadas y límites de alcance

- La web municipal enlaza el [PBOM](https://badolatosa.es/es/pbom/), cuya página consultada publica noticias sobre la redacción del nuevo plan, no un registro descargable de instrumentos, expedientes o documentos de planeamiento vigentes. No constituye un feed de planeamiento verificable para la salida normal de proyectos. Por ello `proyectos.enabled=false`; la cobertura de proyectos/planeamiento no se considera completa.
- El [Perfil del Contratante municipal](https://badolatosa.es/es/municipio/perfil-del-contratante/) contiene publicaciones históricas de licitaciones y adjudicaciones y remite además a la plataforma provincial de contratación. No es un tablón municipal de edictos ni un archivo dedicado de este tablón. Se deja como enlace útil, fuera del capturador de anuncios.
- El [buscador del BOP de Sevilla](https://admbop.dipusevilla.es/publica/buscador-anuncios/) y su [archivo de boletines](https://admbop.dipusevilla.es/publica/consulta-de-bops/) son feeds provinciales generales. No se combinan con el e-Tablón de Badolatosa: el alcance solicitado excluye el BOP general cuando no actúa como tablón municipal dedicado.
- No se verificó un espejo oficial adicional del tablón ni un archivo municipal dedicado accesible aparte de la lista e-Tablón. No se observaron errores de acceso en la página o en los tres PDF activos.

## Implementación y validación

- Lector propio: `municipio.adapters.badolatosa:BadolatosaAyuntamientoAdapter`; sigue enlaces de paginación expuestos, mantiene IDs estables basados en host, INE y referencia, deduplica y marca como truncada una página siguiente repetida, fallida o no recorrible.
- Pruebas deterministas: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_badolatosa` — 2 pruebas correctas, incluida una publicación de empleo (no urbanismo) y un recorrido de dos páginas.
- La captura local solicitada escribió `evidence/anuncios.jsonl` y `evidence/anuncios_state.json` mediante `manifest._output_dir=evidence/`.
