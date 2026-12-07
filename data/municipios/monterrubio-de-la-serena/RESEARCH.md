# Monterrubio de la Serena — fuentes de anuncios

## Fuentes oficiales consultadas

- [Tablón municipal](https://monterrubiodelaserena.es/tablon.php): archivo público paginado, con 10 avisos por página y enlace a la última página. Se recorrieron `ini=0, 10, 20, 30, 40, 50, 60, 70` y se intentó la última, `ini=72&pag=9`. Los ocho primeros offsets devolvieron 80 anuncios; la última página redirigió a la página de error 403 de Diputación (`https://www.badajoz.es/errores/error403.php`), por lo que queda una página de archivo sin capturar. El lector marca la captura como truncada.
- [Anuncios en el BOP](https://monterrubiodelaserena.es/bop.php): listado específico de la entidad, servido por la web municipal con enlaces a documentos del BOP de Diputación. Se leyeron los 13 anuncios que muestra actualmente (2025-12-16 a 2026-11-26). La página no expone controles de paginación ni un archivo municipal anterior. No se consultó el buscador general del BOP como feed separado.
- [Feed Atom del tablón](https://monterrubiodelaserena.es/atomtablon.php): 20 entradas recientes. Las entradas coinciden con avisos del listado paginado y aportan el identificador original con fecha, contenido y adjuntos multimedia; se incorporan como metadatos de los mismos avisos, no como duplicados.
- [Tablón de la sede electrónica](https://monterrubiodelaserena.sedelectronica.es/board/): sede Gestiona oficial. La lectura pública devolvió la tabla vacía junto al mensaje “No se han encontrado elementos”; lectura completa, cero anuncios activos.

La portada municipal identifica el [Tablón de Anuncios](https://monterrubiodelaserena.es/tablon.php), los [Anuncios en el BOP](https://monterrubiodelaserena.es/bop.php) y el enlace a la [sede electrónica](https://monterrubiodelaserena.sedelectronica.es/board/). El feed Atom es un listado reciente complementario, no un archivo completo.

## Captura y metadatos

Captura local ejecutada mediante `municipio.anuncios_runner.update`, con `manifest._output_dir` en `evidence/`:

- Resultado: `status=ok`, 93 filas, 8 clics/páginas adicionales, `truncated=true`, `complete=false`.
- 80 filas del tablón municipal, con fechas explícitas entre 2018-06-11 y 2025-10-17.
- 13 filas del listado municipal BOP, con fechas explícitas entre 2025-12-16 y 2026-11-26.
- Las 20 entradas Atom se emparejaron por documento con el tablón; 20 anuncios incluyen descripción y 19 incluyen un enlace de imagen/documento publicado en el contenido.
- Las 93 filas llevan título, URL de documento o anuncio e ID estable; los avisos del BOP llevan además el número de anuncio como expediente. Las fechas se copian de las fechas que muestra el listado o del parámetro oficial `FechaSolicitada` del enlace BOP.
- Las listas no publican categoría ni procedimiento. Las páginas de detalle consultadas devolvieron “Acceso Denegado” de Diputación; se aprovechó el contenido del feed Atom para los 20 registros que ofrece, y no se guardó la respuesta de error como descripción o adjunto. La última página del tablón y los metadatos de detalle restantes son la limitación que deja `truncated=true`.
- `evidence/anuncios.jsonl` y `evidence/anuncios_state.json` conservan la captura. No se asignaron fechas, categorías, descripciones ni adjuntos que las fuentes no acreditan.

## Planeamiento y otros feeds

No se verificó un feed municipal fiable de proyectos o expedientes de planeamiento: las páginas de normas subsidiarias, ordenanzas y reglamentos son información normativa estática, no un registro de expedientes con publicaciones consultables. Por eso `proyectos.enabled=false`. `licencias.enabled=false`, `schedule.enabled=false` y `geocode.jitter_missing=false`.

El portal municipal ofrece un enlace general a contratación y el BOP provincial contiene publicaciones generales, pero no se incorporaron feeds independientes de contratación ni el BOP general. No se observó en la sede Gestiona otro tablón municipal separado del tablero vacío.

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_monterrubio_de_la_serena` — 3 pruebas correctas (incluye aviso de subvención no urbanístico y paginación).
