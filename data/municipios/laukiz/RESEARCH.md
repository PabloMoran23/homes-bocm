# Laukiz — INE 48053

Investigación y captura: 6 de diciembre de 2026.

## Tablón municipal y archivo

Fuente oficial consultada: [Exposición pública del Ayuntamiento de Laukiz](https://www.laukiz.eus/es-ES/Ayuntamiento/Exposicion-publica/Paginas/default.aspx).
Es el archivo municipal expuesto, con documentos PDF y paginador. La lectura
recorrió las páginas 1–8 en orden. Las páginas 1–7 contienen 9 enlaces cada una;
la página 8 contiene 1 y no ofrece enlace «>». Resultado: 64 registros únicos,
con ID estable basado en la URL oficial del documento. Captura local:
`evidence/anuncios.jsonl`; estado `complete: false`, 7 páginas siguientes
recorridas (8 páginas visitadas), 64 filas.

Cada entrada del archivo ofrece título y enlace al PDF. La lista no expone fechas
de publicación/fin, categoría ni procedimiento; esos campos se dejan vacíos. Los
PDF enlazados se guardan como adjuntos. No se asignan fechas desde nombres de
archivo ni se infieren categorías a partir del título. Las filas nuevas quedan
`pendiente` para clasificación posterior.

La sede probable de Gestiona, [https://laukiz.sedelectronica.es/board/](https://laukiz.sedelectronica.es/board/),
responde HTTP 200 con la página titulada «Sede Electrónica Indeterminada» y el
mensaje «Por favor, seleccione su sede electrónica»; no presenta un tablón ni
permite comprobar anuncios vigentes. Se conserva la respuesta en
`evidence/source-pages/gestiona-board-response.html`. El archivo de Exposición
Pública es una alternativa oficial y verificable, pero no acredita que contenga
todos los anuncios vigentes del tablón. Por ello, el lector devuelve
`truncated: true` y el estado queda incompleto aunque haya 64 registros.

La web municipal también ofrece noticias y documentos de áreas concretas. No se
tratan como un feed general de anuncios. El BOB es un boletín provincial general
y los portales de contratación son servicios separados; no forman parte de esta
captura municipal. Son referencias útiles: [Boletín Oficial de Bizkaia](https://www.bizkaia.eus/es/bob)
y [Contratación Pública de Euskadi](https://www.contratacion.euskadi.eus/).

## Planeamiento / proyectos

El [área municipal de Urbanismo](https://www.laukiz.eus/es-ES/Ayuntamiento/Urbanismo/Paginas/default.aspx)
publica el documento «Plan parcial Unbe Mendi-ordenación». Se conserva como un
registro de planeamiento en `evidence/proyectos.jsonl`, sin fecha, fase, geometría
ni coordenadas inferidas (`publication_ready: false`). El PDF accesible no expone
texto extraíble en sus primeras páginas; no se atribuye fecha de publicación a la
fecha aparente del nombre del fichero. Este listado documental no permite
identificar expedientes de licencia concedidos.

Licencias: `enabled: false`; no se verificó un registro público fiable de licencias
concedidas. Calendario: `schedule.enabled: false`. Geocodificación: `jitter_missing:
false`; no se inventan coordenadas.

## Evidencia y validación

Se conservaron la página municipal, las ocho páginas del archivo, la respuesta de
Gestiona, la página de Urbanismo y el PDF del Plan Parcial en `evidence/`. La
captura en vivo mediante `municipio.anuncios_runner.update` escribió 64 anuncios
en `evidence/anuncios.jsonl`, marcados pendientes, con 0 fechas disponibles en
los campos de fecha. También generó `evidence/anuncios_state.json` con
`complete: false` por la brecha de cobertura del tablón vigente.

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_laukiz`:
3 pruebas correctas (aviso no urbanístico, recorrido de varias páginas y
metadatos de planeamiento sin fechas/geometría inventadas).

**Estado: bloqueado para aceptar como captura completa del tablón.** Hay 64
anuncios reales del archivo municipal y las pruebas pasan, pero la URL del tablón
Gestiona sigue devolviendo «Sede Electrónica Indeterminada». La captura no se
presenta como completa.
