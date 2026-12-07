# Olazti / Olazagutía — INE 31189

Verificación y captura pública en vivo: 2026-12-06. La sede se identifica como
OLAZTI, código P3118900D, en su pie oficial; el código INE configurado es 31189.

## Fuentes oficiales y alcance

- [Sede Electrónica de Olazti](https://sedeelectronica.olazti.es/) enlaza el
  «Tablón de Anuncios Electrónico» y muestra los anuncios más recientes.
- [Anuncios publicados](https://sedeelectronica.olazti.es/tablondeanuncios/default.aspx)
  es el tablón oficial. En la lectura verificada mostró 18 avisos en 1 página.
- [Histórico de anuncios retirados](https://sedeelectronica.olazti.es/tablondeanuncios/default.aspx?pub=false)
  ofrece un selector de año (2011–2026) y una lista paginada. Se recorrieron las
  22 páginas del listado «Todos los años» sin filtrar por fecha, asunto ni área.
  La respuesta contenía 645 anuncios retirados.
- [RSS oficial del tablón](https://sedeelectronica.olazti.es/tablondeanuncios/tablon_rss.aspx)
  devolvió 18 anuncios; sus IDs coincidieron con registros del tablón actual.
- Para cada anuncio de la unión se leyó su detalle oficial, por ejemplo
  [anuncio 28463](https://sedeelectronica.olazti.es/tablondeanuncios/anuncio.aspx?id=28463),
  incluidas las páginas de documentos enlazadas desde allí.

La captura deduplicada contiene **663 avisos**: 18 actuales y 645 retirados.
Las áreas oficiales se obtuvieron recorriendo el selector de cada listado; cada
aviso quedó asociado con su categoría publicada. Conteo: Edictos 360, Acuerdos y
resoluciones municipales 85, Bando 72, Convocatorias y concursos 59, Otros
anuncios 43, Empleo público 40, Otras AAPP – Gobierno de Navarra 3 y Otras AAPP –
Otros 1. También se recorrieron categorías vacías de la lista actual, cuyo portal
confirmó expresamente «No se han encontrado anuncios».

La lista publica fecha inicial y final de exposición. Los 663 registros tienen
ambas fechas ISO, fecha del sello de publicación, código de anuncio y al menos un
documento adjunto; se recopilaron 1.185 enlaces documentales en total. Las fechas
de inicio observadas abarcan 2023-06-26–2026-12-01 y las finales
2023-07-05–2028-10-13. El detalle identifica el código como «Código de anuncio»,
no como expediente. La página no expone un campo de procedimiento. No se asignó
uno ni se infirió fecha de acuerdo. Cada registro queda `pendiente` para la
clasificación compartida.

La lectura pública terminó completa: 57 resultados de páginas/listas (incluidas
las consultas de áreas y la paginación) más 663 páginas de detalle. Se hicieron
además 16 cargas de formulario para consultar áreas y una llamada RSS. El contador
del runner fue 720, con 663 filas y `truncated: false`. Evidencia local:
`evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

El BON de Navarra y el Portal de Contratación de Navarra aparecen como fuentes
externas útiles, pero son publicaciones/servicios generales y no se suman al
tablón municipal. La sede publica enlaces a [trámites](https://sedeelectronica.olazti.es/catalogoservicios.aspx)
y [actas municipales](https://www.olazti.com); no se verificó en ellos un feed
fiable de instrumentos de planeamiento o proyectos. Por ello
`proyectos.enabled: false`; los avisos municipales de planeamiento que se
publiquen en el tablón sí están incluidos. No se encontró un registro público de
licencias concedidas (`licencias.enabled: false`).

## Adaptador y validación

El lector propio usa el acceso anónimo de solo lectura y las páginas ASP.NET
paginadas de Sedipualba. La categoría se asocia mediante los filtros de área
oficiales; los avisos se deduplican por el ID estable `olazti-anuncio-{código}`.
Ante error de página, vuelta de paginación o categoría/lista no interpretable,
devuelve `truncated: true`.

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_olazti -v`:
2 pruebas correctas. Cubren un edicto no urbanístico, fechas explícitas y lectura
de una lista paginada de más de una página.
