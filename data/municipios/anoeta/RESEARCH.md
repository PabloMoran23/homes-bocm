# Anoeta — INE 20010

Verificación y captura local: 2026-12-06. Lectura anónima y de solo lectura.

## Tablones y cobertura

- Tablón municipal: https://www.anoeta.eus/es/pagina/tablon-de-anuncios-1 .
  Enlaza el archivo completo https://www.anoeta.eus/es/seccion/tablon-de-anuncios,
  bandas municipales, ofertas de empleo, vivienda tasada y huertas municipales,
  además de documentos publicados directamente en el tablón.
- El archivo municipal se recorrió en **3 páginas**, siguiendo sus enlaces
  «Siguiente» hasta el final visible. Contenía 13 publicaciones enlazadas; se
  visitaron sus fichas y se conservaron sus adjuntos oficiales.
- También se recorrieron las listas enlazadas de bandos de 2023, 2024, 2025 y
  2026. El contenido publicó 14 documentos de bando. Las fechas explícitas de
  ocho publicaciones se normalizaron a ISO: 2023-01-25 (4), 2023-06-27,
  2023-07-11, 2024-06-13 y 2026-01-12. No se asignaron fechas a las demás filas.
- Se consultaron las páginas dedicadas de empleo, vivienda y huertas. La lista
  de empleo enlaza «El Ayuntamiento de Anoeta abre la convocatoria para cubrir
  de forma interina una plaza de Técnico/a de Administración General», pero su
  ficha https://www.anoeta.eus/es/el-ayuntamiento-de-anoeta-abre-la-convocatoria-para-cubrir-de-forma-interina-una-plaza-de-tecnicoa-de-administracion-general
  responde HTTP 200 con la página municipal «Ez dugu aurkitu bilatzen duzuna»
  (no se encontró el contenido). Se conserva el título y el enlace del índice,
  sin descripción ni adjuntos, y se marca la captura truncada por esta ficha
  inaccesible. No se halló un documento alternativo en las listas municipales
  visitadas. Las categorías de empleo, bandos y huertas quedan cubiertas por
  sus listados y enlaces expuestos.
- Fuente dedicada de la sede de Gipuzkoa: https://erakunde.egoitza.gipuzkoa.eus/?De=01015
  (tablón de expedientes en exposición pública) y página inicial municipal
  https://udal.egoitza.gipuzkoa.eus/WAS/AYTO/USCServicioCiudadanoVer15WEB/home.do?De=CA010
  para iniciar la sesión pública. El tablón devolvió el mensaje explícito «No
  se han encontrado expedientes»; no añadió registros a la lectura. Es una
  lista de exposición activa, no un archivo histórico. El tablón general de la
  Diputación y los servicios de contratación no se incorporaron: no son feeds
  dedicados de publicaciones municipales de Anoeta.

## Resultado de anuncios

La captura real mediante `municipio.anuncios_runner.update` escribió
`evidence/anuncios.jsonl` y `evidence/anuncios_state.json`: **32 avisos únicos**,
todos en estado `pendiente`; 28 incluyen uno o más enlaces de adjuntos, 18
conservan una categoría publicada y 8 tienen fecha explícita. Los registros
incluyen los avisos no urbanísticos del archivo, por ejemplo convocatorias de
empleo, bandaos, agenda y colonias. Los ID se derivan de la URL oficial estable.
`clicks: 2` corresponde a las dos páginas siguientes al primer archivo;
`complete: false` / `truncated: true` refleja la ficha de empleo inaccesible.

La evidencia HTML de las páginas leídas se conserva en
`evidence/anoeta-sources/`, con índice URL/HTTP en `sources.jsonl`.
Los documentos se enlazan desde las filas, sin alterar ni interpretar su
contenido como instrucciones.

## Planeamiento / proyectos

Página oficial de Urbanismo: https://www.anoeta.eus/es/pagina/urbanismo . Publica
los documentos del Plan General de Ordenación Urbana de Anoeta, incluido el
Texto Refundido, y enlaza el Plan Especial del ámbito A1 centro. Se mantienen
dos entradas separadas en `evidence/proyectos.jsonl`; no se infieren fechas,
geometrías ni coordenadas. El enlace del Plan Especial
http://www.anoeta.eus/eu/a-1-eremuko-plan-berezia redirige a la página municipal
de contenido no encontrado, por lo que su ficha requiere revisión. La publicación
cartográfica no queda verificada; `publication_ready` es false y la geometría no
está disponible. El feed de planificación municipal permanece habilitado porque
la página oficial ofrece el documento del PGOU y nombra el instrumento A1.

Licencias y agenda se dejan deshabilitadas; `geocode.jitter_missing` es false.

## Validación

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_anoeta`
  — 3 pruebas correctas (archivo multipágina, aviso no urbanístico con adjunto,
  fechas explícitas y ausencia de fecha inventada).
- Captura en vivo de anuncios: `status: ok`, 32 filas, `truncated: true` por la
  ficha oficial de empleo indicada arriba.
- Captura de proyectos: 2 filas, `publication_ready: false`.
