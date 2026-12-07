# Villanueva del Fresno: fuentes oficiales y cobertura

## Tablones y archivos consultados

- Tablón vigente de la Sede Electrónica municipal (Gestiona):
  [https://villanuevadelfresno.sedelectronica.es/board/](https://villanuevadelfresno.sedelectronica.es/board/).
  La sede municipal también enlaza el tablón desde su [página de inicio](https://villanuevadelfresno.sedelectronica.es/info.0).
  Se usa `municipio.gestiona_board.read_board`; el endpoint de «Mostrar más» de Wicket
  devolvió dos páginas adicionales además de la inicial. `?page=N` no se usa.
- Tablón oficial legado alojado por la Diputación de Badajoz:
  [https://villanuevadelfresno.es/tablon.php](https://villanuevadelfresno.es/tablon.php).
  La página presenta dos publicaciones antiguas y enlaza su archivo Atom:
  [https://villanuevadelfresno.es/atomtablon.php](https://villanuevadelfresno.es/atomtablon.php).
  Se recorren todos los `<entry>` del Atom y se incorporan al conjunto del tablón;
  la página y el archivo coinciden en los dos identificadores disponibles (243 y 244).
  El Atom expone sus enlaces de detalle y los dos documentos PDF publicados.
- La web municipal muestra además un bloque «Anuncios en el BOP» y un enlace a
  [https://villanuevadelfresno.es/bop.php](https://villanuevadelfresno.es/bop.php).
  Es la sección municipal que replica anuncios del Boletín Oficial de la Provincia,
  no un archivo dedicado del tablón municipal. El BOP general se deja fuera del
  conjunto, tal como se deja fuera cualquier servicio general de contratación.

## Captura en vivo y metadatos

Captura de 2026-12-06 (Europe/Madrid; `capturado_at` UTC `2026-12-05T23:02:43Z`)
mediante `municipio.anuncios_runner.update`, con
`manifest._output_dir` dirigido a `evidence/`:

- Estado: `ok`, completo, sin páginas fallidas ni límite alcanzado.
- 25 registros únicos: 23 del tablón Gestiona y 2 del tablón/archivo municipal legado.
- Gestiona: una página inicial y dos respuestas de paginación Wicket; el endpoint
  AJAX usa una URL de petición opaca que se repite, pero las respuestas corresponden
  a páginas distintas y añadieron filas nuevas. Se conserva cada respuesta por
  separado en `gestiona-ajax-page-01.xml` y `gestiona-ajax-page-02.xml`.
- Legacy: dos páginas HTTP consultadas (`tablon.php` y `atomtablon.php`); el archivo
  contiene los dos avisos enlazados desde el tablón visible.
- Fechas de publicación expresas: 25/25, desde `2013-10-08` hasta `2026-12-05`.
  Fechas de fin: 0/25. Expediente, categoría original y procedimiento: 23/25
  (los registros del tablón Gestiona). Descripción: 25/25. Enlaces a adjuntos
  expresos: 2/25 (PDF del archivo legado). Los dos avisos legados no indican
  categoría ni procedimiento en su entrada individual de Atom; esos campos quedan vacíos.
- Las nuevas capturas quedan con `clase: pendiente`; no se filtró por tema ni fecha.

Los documentos de evidencia de la lectura están en el directorio indicado por el
trabajo (`evidence/`): `anuncios.jsonl`, `anuncios_state.json`, respuesta inicial y
respuestas Wicket del tablón, página del tablón legado y Atom. Las URL de anuncio
Gestiona llevan al preview oficial de cada documento.

## Planeamiento y otros límites

La captura de anuncios incluye los avisos municipales aunque sean de urbanismo: en
la lectura hay una entrada de categoría `Urbanismo`, con fecha `2026-06-06`. La web
municipal no ofrece un feed independiente de proyectos. Las búsquedas oficiales
localizaron publicaciones urbanísticas históricas en el [DOE](https://doe.juntaex.es/)
y documentación territorial en SITEX, pero no un inventario municipal incremental
y completo de expedientes/proyectos. Por eso `proyectos.enabled: false`; la
cobertura no debe interpretarse como inventario de planeamiento vigente. `licencias`
y `schedule` también están desactivados, y no se añaden coordenadas.

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_villanueva_del_fresno`
ejecuta dos pruebas: parseo de un aviso de empleo (no urbanismo) con su fecha y PDF,
y unión deduplicada con una captura Gestiona paginada de varias páginas.
