# Pradejón — INE 26117

Verificación y captura local: 2026-12-07.

## Anuncios oficiales

Se consultan las tres listas municipales que publican avisos:

- [Tablón de la sede electrónica Gestiona](https://pradejon.sedelectronica.es/board/): 1 página, 4 anuncios vigentes. El lector compartido conserva título, expediente, procedimiento, categoría, descripción, fecha de publicación y enlace de vista previa disponibles en cada fila. No se ofrece archivo histórico en este tablón.
- [Bando Municipal](https://www.pradejon.es/bando-municipal): 1 página con 2 publicaciones documentales enlazadas. Se conserva el título y el PDF oficial; la lista no muestra fechas. La propia página describe este apartado como el canal municipal para informar, anunciar, prevenir o recordar asuntos de régimen municipal.
- [Archivo municipal del B.O.R.](https://www.pradejon.es/bor): archivo específico de publicaciones del Ayuntamiento de Pradejón, con paginación y búsqueda por texto/fecha. Se recorrieron 45 páginas (44 avances) y se capturaron 441 entradas, sin filtro temático o temporal. Cada ficha enlaza el documento oficial mediante `/node/<id>`; las fechas se convierten de la fecha publicada en la ficha. La primera y última fecha disponible en esta captura son 2015-06-15 y 2026-11-23.

El archivo de B.O.R. es el espejo municipal dedicado y sí se incluye. No se consulta el feed general del Boletín Oficial de La Rioja ni plataformas de contratación independientes. Las noticias y notas de prensa del sitio no se tratan como tablones oficiales.

## Resultado de anuncios

Captura real mediante `municipio.anuncios_runner.update`, con `manifest._output_dir` fijado a `evidence/`:

- 447 anuncios únicos: 441 del archivo municipal B.O.R., 4 de Gestiona y 2 de Bando Municipal.
- 47 páginas solicitadas entre las tres fuentes: 45 B.O.R., 1 Gestiona y 1 Bando Municipal. El resultado fue `truncated: false`; la paginación terminó al desaparecer el enlace «siguiente».
- 445 fechas explícitas en formato ISO 8601 (`YYYY-MM-DD`): 441 del archivo B.O.R. y 4 del tablón Gestiona. No se asignan fechas a los dos PDF de Bando porque la página no las publica.
- En Gestiona se capturan 4 expedientes, procedimientos, categorías y descripciones. El archivo B.O.R. ofrece descripción diferenciada en 177 entradas, pero no muestra expediente, procedimiento ni categoría en la ficha de listado. Bando aporta 2 enlaces PDF y la categoría original de sección «Bando Municipal».
- Los 447 IDs son estables y únicos. Las nuevas capturas quedan como `pendiente` para clasificación posterior.

La sede Gestiona responde públicamente con el nombre canónico `pradejon.sedelectronica.es` y devuelve el tablón, aunque el certificado HTTPS presenta un error de nombre de host. El acceso HTTP redirige al mismo host oficial; se usa la opción `insecure_ssl` disponible en el lector compartido para poder leer páginas públicas, sin iniciar sesión ni enviar escrituras.

## Planeamiento y cobertura

La [página municipal del Plan General Municipal](https://www.pradejon.es/plan-general-municipal) publica el PGM y 19 documentos enlazados. El adaptador conserva el PGM como un registro de proyecto, con fecha de publicación explícita 2015-12-17 y sin fecha genérica, geometría ni coordenadas inventadas. La fecha corresponde al anuncio de aprobación definitiva publicado en el documento oficial [B.O.R. de 2015](https://www.pradejon.es/sites/default/files/documents/bor_17diceimbre2015.pdf).

El [Sistema de Información Urbanística de La Rioja](https://www.larioja.org/territorio/es/ordenacion-territorio-urbanismo/siu-sistema-informacion-urbanistica) anuncia consulta de planeamientos vigentes, modificaciones y desarrollos; el [visor SIU](https://siu.larioja.org/) muestra la herramienta y sus capas. La página municipal permite descargar el PGM base, pero el visor interactivo no permitió extraer de forma verificable un inventario municipal de modificaciones y desarrollos en el acceso anónimo usado para esta captura. Por ello, el registro de proyectos conserva el PGM publicado y documenta esa cobertura parcial; no afirma que las 19 láminas sean 19 proyectos ni que el inventario de modificaciones esté completo.

No se verificó un registro público sistemático de licencias concedidas. `licencias.enabled` y `schedule.enabled` quedan en `false`; `geocode.jitter_missing` queda en `false`. La geometría no vinculada al proyecto permanece vacía y `publication_ready` es `false`.

## Validación y evidencia

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_pradejon`: 3 pruebas correctas. Cubren un aviso de empleo (no urbanismo), paginación del archivo con dos páginas, deduplicación y la conservación de dos publicaciones distintas con título y fecha iguales.
- Captura de anuncios: [`evidence/anuncios.jsonl`](../../../evidence/anuncios.jsonl) y [`evidence/anuncios_state.json`](../../../evidence/anuncios_state.json); estado `complete: true`, 447 filas.
- Salida de planeamiento: [`evidence/proyectos.jsonl`](../../../evidence/proyectos.jsonl); 1 registro con 19 documentos enlazados.
