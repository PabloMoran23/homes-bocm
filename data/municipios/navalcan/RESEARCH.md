# Navalcán — INE 45110

Verificado en vivo el 2026-12-06. La captura recoge el tablón oficial de la sede
y el archivo municipal Bando Móvil enlazado desde la web oficial. Los registros
quedan pendientes de clasificación.

## Anuncios municipales

- Feed 1: [Tablón de anuncios Gestiona](https://navalcan.sedelectronica.es/board/).
  Lector compartido `municipio/gestiona_board.py`; `anuncios.enabled: true` y
  `anuncios.board_url` usa la URL oficial. HTTP 200, una página con tabla, cinco
  filas y formulario de búsqueda por descripción. No muestra paginador ni
  archivo histórico. La raíz de la sede redirigió en bucle al probarla
  directamente; `/board/` funcionó. Captura: **5 anuncios**, 0 clics,
  `truncated: false`.
- Feed 2: [Bando Móvil municipal](https://www.navalcan.com/index.php/ayuntamiento/bando-movil),
  que enlaza al [archivo Navalcán Informa](https://www.bandomovil.com/navalcan).
  Es un canal municipal público distinto del tablón, con entradas de distintas
  materias y paginación histórica. El lector conserva las páginas y combina sus
  registros con los de Gestiona; deduplica por ID y, entre fuentes, por título,
  fecha explícita y expediente cuando coinciden.
- Páginas Bando Móvil recorridas: **142 de 142** (página 1 y `pag=2`–`pag=142`),
  siguiendo el enlace «>>» que declara la última página. La plantilla también
  renderiza números posteriores, pero responden sin registros; no se siguen
  porque el paginador identifica 142 como última página. Captura: **3.510
  anuncios**, 141 páginas adicionales, sin fallos ni truncamiento. Se conservaron
  las respuestas HTML en `evidence/bandomovil-pages/page-001.html` a `page-142.html`.
- Captura combinada vía `municipio.anuncios_runner.update`: **3.515 anuncios**
  (3.510 Bando Móvil + 5 Gestiona), 141 páginas adicionales, `truncated: false`,
  `complete: true`. Evidencia estructurada en `evidence/anuncios.jsonl` y
  `evidence/anuncios_state.json`; respuesta Gestiona en
  `evidence/navalcan-board-source.html`.
- Metadatos de la sede: título, UUID, enlace de vista previa, fecha de publicación,
  expediente, procedimiento, categoría y descripción; no se exponen fin ni
  adjunto separado. Fechas ISO expresas en las cinco filas: 2026-11-23 (3),
  2026-11-04 (1), 2025-01-13 (1).
- Metadatos Bando Móvil: título, ID estable de publicación, URL pública,
  categoría original, descripción visible, fecha de publicación cuando la página
  la da explícitamente y enlaces/imágenes de adjuntos. De los 3.510 registros,
  3.509 tienen fecha explícita y uno usa texto relativo («Publicado ayer»), que
  se conserva como texto sin inventar una fecha. Rango expreso: 2015-11-12 a
  2026-12-05. Hay 2.484 registros con adjuntos, 3.289 enlaces de adjunto. Las
  categorías son Info General (2.986), Deporte (372), Cultura (72), Empleo (62),
  Educación (8), Medio Ambiente (7), Economía (2) y Sanidad (1). También se
  mantienen las categorías originales de Gestiona (incluidos Presupuesto,
  Órganos de gobierno y Anuncios), sin filtros. Todas las filas quedan
  `pendiente`.
- El sitio ofrece además páginas de [Urbanismo municipal](https://navalcan.com/index.php/ayuntamiento/urbanismo)
  y [noticias del Ayuntamiento](https://www.navalcan.com/index.php/19-ayuntamiento).
  El [BOP general de Toledo](https://bop.diputoledo.es/) queda fuera como feed
  provincial general; no se halló un archivo dedicado exclusivamente a Navalcán.

La captura cubre las listas y archivos públicos identificados en los canales
municipales consultados. No se detectaron páginas fallidas, bucles ni topes de
lectura.

## Planeamiento y licencias

El [archivo municipal de Urbanismo](https://navalcan.com/index.php/ayuntamiento/urbanismo)
publica documentación del Plan de Delimitación del Suelo Urbano en tramitación
inicial, no un inventario verificable de proyectos vigentes. El [BOP provincial,
aviso municipal de 2025](https://bop.diputoledo.es/webEbop/DocGet?id=25113714%3B0&insert_number=5736&insert_year=2025#page=1)
indica que Navalcán carece actualmente de planeamiento urbanístico. Por ello
`proyectos.enabled: false`; la documentación del PDSU no se convierte en un
proyecto actual. No se verificó un registro público de licencias concedidas,
por lo que `licencias.enabled: false`. Se mantienen `schedule.enabled: false`
y `geocode.jitter_missing: false`.

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_navalcan`
— 3 pruebas pasan: conserva un aviso no urbanístico, recorre páginas Wicket y
lee el archivo Bando Móvil paginado sin inferir fechas relativas. La captura real
produjo 3.515 registros sin truncamiento.
