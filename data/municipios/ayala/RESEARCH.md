# Ayala / Aiara — INE 01010

Verificado el 2026-12-06. Captura pública, de solo lectura.

## Tablón municipal

La web municipal enlaza el **Tablón de anuncios** a la consulta Ayala de eXperta,
alojada por la Diputación Foral de Álava:

- Página municipal y enlace al tablón: https://aiarakoudala.eus/es/ayuntamiento/tablon-de-anuncios
- Tablón dedicado de Ayala: https://udalenegoitza.araba.eus/experta/web/tablonEdictos.do?opcion=0&entidad=AYALA&idioma=1
- Portal de sede de Ayala: https://udalenegoitza.araba.eus/aiara/web/inicioWebc.do?opcion=noreg&entidad=AYALA

La página municipal resuelve al tablón específico de la entidad AYALA. La consulta
pública no requiere iniciar sesión. El formulario del tablón permite fecha, tipo de
publicación, procedencia, descripción y referencia. La captura envía los filtros de
fecha y categoría vacíos; no busca por palabras ni acota por fecha. El rango de 90
días visible por defecto en el formulario no se usa. La respuesta incluye todas las
filas devueltas por esa consulta en una única página, sin control de página siguiente.
En esta lectura se visitó la página de entrada y se envió una consulta de resultados;
no se encontraron páginas posteriores ni un archivo público separado del tablón.

Captura real: **7 avisos**, estado `complete: true`, sin truncamiento. Categoría
original: 5 `TAG` y 2 `URBANISMO`. Fechas de publicación expresas entre
2025-05-21 y 2026-12-03; se registran fechas de retirada solo cuando la fuente las
muestra. Los siete incluyen expediente/referencia. La fuente aporta descripción en
1 aviso, dato de procedimiento/publicación en 1, enlaces directos al BOTHA en 5 y
16 documentos adjuntos en total. El aviso de empleo público y las ordenanzas están
incluidos junto a los anuncios de urbanismo, sin filtro temático. Los identificadores
son `ayala-experta-` más el identificador de documento estable de eXperta.

La página municipal no ofrece un segundo tablón independiente. El índice del BOTHA
enlazado en algunos avisos se conserva como adjunto del anuncio correspondiente; no
se ingiere el BOTHA general ni plataformas provinciales generales de contratación.
La fuente consultada ofrece una consulta de fechas, pero no se identificó un archivo
histórico separado ni paginación. Por tanto, la cobertura completa aquí significa la
respuesta íntegra del tablón público ofrecido al 2026-12-06, no un histórico de avisos
ya retirados que no estén expuestos en esa consulta.

## Planeamiento / proyectos

La página municipal de Urbanismo incluye tres instrumentos bajo “Instrumentos de
ordenación”, con sus documentos vinculados:

https://aiarakoudala.eus/es/ayuntamiento/areas-municipales/urbanismo

La captura de proyectos produjo **3 instrumentos**: el Plan especial “al sitio de
tuba” en Llanteno, el Plan Especial Caserío Los Arcos de Quejana y la 7.ª modificación
puntual de las NNSS municipales para “El Ferial”. La página no documenta fechas de
publicación de esos instrumentos y no se les asignan fechas. Los documentos se
conservan como enlaces de la propia página (Dropbox en los dos planes y PDF municipal
en la modificación). No se verificó geometría asociable a los expedientes.

No se encontró un registro de licencias concedidas con cobertura fiable. Licencias y
agenda/schedule permanecen desactivadas; `geocode.jitter_missing` es `false`.

## Evidencia y validación

La evidencia de la captura en vivo está en:
`/home/pablo/.local/state/homes-luna-municipios/jobs/ayala/1/workspace/evidence/`

Incluye `anuncios.jsonl`, `anuncios_state.json`, la entrada y respuesta HTML del
tablón, `proyectos.jsonl` y la página HTML de Urbanismo. El runner local devolvió
`status: ok`, 7 filas y `truncated: false`. Las cuatro pruebas deterministas pasan
con:
`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_ayala`
