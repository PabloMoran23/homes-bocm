# Massalfassar — INE 46163

Verificado en vivo el 2026-12-06. Captura completa del tablón electrónico
municipal Gestiona, sin filtro temático.

## Tablón y alcance

- Tablón oficial: https://massalfassar.sedelectronica.es/board/
- Sede electrónica y listado reciente: https://massalfassar.sedelectronica.es/
- Inicio informativo de la sede: https://massalfassar.sedelectronica.es/info.0

El tablón devuelve un listado común de anuncios de todas las materias. En la
respuesta observada no hay filtros por categoría ni por fecha, ni un enlace o
control independiente de archivo. El listado incluye publicaciones antiguas
(la más antigua capturada es de 2021-02-03). La sede también muestra anuncios
recientes en su portada y ofrece «Més publicacions», que lleva al tablón; no es
un segundo feed. No se encontró un espejo municipal de edictos alojado por la
Diputació. El portal Massalfassar Més Obert (https://www.massalfassarmesobert.es/)
es un portal de transparencia/participación, no otro tablón oficial.

El lector Gestiona compartido recorrió la página inicial y dos peticiones
«Veure'n més»: **25 anuncios**, `clicks: 2`, `truncated: false`, `complete: true`.
Los 25 registros tienen título, expediente, procedimiento, categoría,
descripción, fecha de publicación y URL oficial `preview-document`; ninguno
publica fecha de fin. Todas las fechas de publicación explícitas se normalizaron
a ISO: de **2021-02-03** a **2026-12-04**. Las categorías originales observadas:
Ocupació pública (9), Anuncis (8), Edictes (3), Pressupost (2), Òrgans de govern
(1), Ajudes i Subvencions (1) y Urbanisme (1). Se conservaron también anuncios
de empleo, presupuesto, ayudas, elecciones y otros temas; no hay clasificación
editorial en esta captura (`clase: pendiente`). Los enlaces `url` conducen a la
previsualización oficial del documento. Cuando existe, esta página muestra el
PDF en un visor; no se modificó el lector compartido para copiar aparte la URL
interna del visor.

Evidencia de la captura local del runner:
`evidence/anuncios.jsonl` y `evidence/anuncios_state.json`. El estado indica 25
filas y lectura completa. La petición no alcanzó el límite de 60 páginas; no
hubo páginas fallidas ni bucles. La sede respondió en lectura anónima, sin
autenticación ni escritura externa.

La portada y el tablón son fuentes del mismo sistema. No se combinó el BOP de
Valencia general ni la plataforma independiente de contratación: el primero es
una gaceta provincial general y la segunda queda fuera de este tablón municipal.
Los documentos de esas fuentes que el ayuntamiento incorpora al tablón sí
quedan capturados como anuncios municipales.

## Planeamiento y licencias

El portal municipal de participación publica información sobre el Pla Urbà
d’Actuació Municipal (PUAM): https://www.massalfassarmesobert.es/puam/ . Es un
documento estratégico municipal, no un registro de expedientes/proyectos
urbanísticos con publicaciones individuales, así que no constituye un feed de
proyectos verificable para la ingesta normal. La sede y el portal municipal
consultados no exponen otro feed fiable de proyectos urbanísticos. Por ello
`proyectos.enabled: false`. No se verificó un registro público de licencias
concedidas; las solicitudes de licencia y formularios de trámite no demuestran
concesiones, así que `licencias.enabled: false`. No se emiten proyectos ni
licencias sintéticos ni coordenadas.

## Validación

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_massalfassar` — 2 pruebas pasan.
- Captura en vivo mediante `municipio.anuncios_runner.update` con
  `manifest._output_dir` apuntando a `evidence/`: `status: ok`, 25 filas,
  2 páginas adicionales y sin truncamiento.
- Se prueban identidad y ajustes del manifest, un aviso no urbanístico y la
  lectura de dos páginas con el lector Gestiona compartido.
- `schedule.enabled: false`; `geocode.jitter_missing: false`.
