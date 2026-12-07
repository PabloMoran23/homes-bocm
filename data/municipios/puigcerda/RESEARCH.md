# Puigcerdà — INE 17141

Verificación y captura en vivo: 7 de diciembre de 2026.

## Tablón oficial y cobertura

- [Urbanisme, Obres i Activitats — Ajuntament de Puigcerdà](https://www.puigcerda.cat/ca/serveis/urbanisme-obres-i-activitats/)
  enlaza el «Tauler d'anuncis» de la sede, además del perfil del contratante y el
  Mapa Urbanístic de Catalunya.
- [Tauler d'anuncis completo](https://puigcerda.eadministracio.cat/board/)
  — HTTP 200, Gestiona; la vista indica «Mostrant: Tots» y ofrece «Veure'n més».
  Se configuró esta URL sin filtro de categoría.
- [Vista Urbanisme de la sede](https://puigcerda.eadministracio.cat/board/975963e4-f59b-11de-b600-00237da12c6a/)
  — vista de la misma sede limitada a Urbanisme, no una fuente independiente.
  El tablón completo la subsume.

El lector común abrió la página inicial y siguió 3 solicitudes AJAX Wicket con
sesión, hasta detectar el final: **67 avisos**, `truncated: false`, `complete:
true`. La sede no expone en esa navegación un archivo separado. La lista completa
incluye avisos antiguos (desde 2013), por lo que también recoge el histórico que
la interfaz publica en ese mismo tablón. No se detectaron páginas fallidas,
límites alcanzados ni bucles. La identidad estable es el ID de documento Gestiona
combinado con el host; la URL de cada anuncio apunta a su documento oficial.

La captura conservó **67/67** títulos, expedientes, procedimientos, categorías,
descripciones, fechas de publicación y enlaces de documento. Fechas explícitas:
2013-04-29 a 2026-12-04; la fuente no muestra fecha de fin. Categorías originales:
48 «Ordenances i reglaments», 13 «Anuncis», 5 «Ajudes i Subvencions» y 1 «Òrgans
de govern». Entre los procedimientos hay ordenanzas fiscales, selección de
personal, subvenciones, modificaciones presupuestarias, huelgas y actuaciones
urbanísticas. Las capturas nuevas quedan como `pendiente` para clasificación.

El boletín general de la provincia de Girona, CIDO como buscador provincial y el
perfil de contratación de la Generalitat son servicios separados y no se suman a
este tablero municipal. Se anotan como enlaces útiles, pero no son una omisión de
la captura del tablón.

## Planeamiento, proyectos y licencias

El ayuntamiento enlaza el [Mapa Urbanístic de Catalunya](https://ptop.gencat.cat/muc-visor/AppJava/home.do),
un visor oficial de planeamiento; la página municipal no ofrece un feed municipal
estructurado de expedientes de proyectos. Los anuncios urbanísticos publicados
en el tablón sí forman parte de los 67 anuncios capturados, pero no sustituyen un
inventario de proyectos separado. Por eso `proyectos.enabled: false`. Tampoco se
verificó un registro público de licencias concedidas (`licencias.enabled: false`).
La página municipal también enlaza el [perfil del contratante](https://contractaciopublica.gencat.cat/),
servicio de contratación separado.

## Evidencia y validación

- Evidencia local del lector `municipio.anuncios_runner.update`:
  `/home/pablo/.local/state/homes-luna-municipios/jobs/puigcerda/1/workspace/evidence/anuncios.jsonl`
  y `anuncios_state.json` (`rows: 67`, `clicks: 3`, `complete: true`).
- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_puigcerda -v`
  — 2 pruebas correctas: preservación de aviso no urbanístico/metadatos y unión
  de registros a través de paginación.
- Captura en vivo mediante el mismo intérprete y `anuncios_runner.update`:
  estado `ok`, 67 avisos y 3 páginas adicionales, sin truncamiento.
