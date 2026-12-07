# Torremejía — fuentes oficiales

## Anuncios

Captura realizada el 2026-12-06 mediante `municipio.anuncios_runner.update`, con
`manifest._output_dir` establecido en `evidence/`. Resultado: 153 anuncios, 153
IDs únicos, 153 fechas de publicación explícitas y `complete: true` (`truncated:
false`). Fechas observadas: 2018-06-14 a 2026-12-04. Cada registro conserva título,
fecha, ID numérico del documento y enlace público absoluto a la publicación. La
clasificación se mantiene en `pendiente`.

Fuentes consultadas:

- Tablón municipal oficial, alojado por Diputación de Badajoz: <https://torremejia.es/tablon.php>.
  La primera página enlaza el archivo completo; el paginador anuncia 16 páginas.
  El lector recorrió sus enlaces de página, incluidos los enlaces de avance y la
  última página, y recogió los 153 documentos disponibles en la lectura. El
  contador de peticiones fue 20 páginas HTTP (incluye destinos de paginación
  solapados); los registros se deduplican por el identificador de publicación.
  Las fechas están publicadas como `dd-mm-aaaa` en cada ficha del listado y se
  normalizan a ISO. También se recorrieron los 153 detalles de aviso; 124
  publicaciones ofrecen 127 enlaces a documentos y 133 conservan descripciones
  publicadas. El tablón no ofrece categoría, procedimiento ni número de
  expediente textual; sí proporciona el ID numérico estable de la publicación.
- Inicio municipal: <https://torremejia.es/index.php>. Su bloque Tablón de
  Anuncios expone 5 avisos recientes, duplicados con el archivo completo y
  comprobados en esta lectura.
- Tablón de anuncios Gestiona: <https://torremejia.sedelectronica.es/board/>.
  Se consultó con el lector compartido. Respondió con el estado oficial de lista
  vacía (“No se han encontrado elementos”), por lo que no añadió registros ni
  produjo un hueco de cobertura. El bloque del tablón en el inicio de la sede
  también indicó que no había elementos.
- RSS/Atom municipal enlazado desde la web: <https://torremejia.es/atomtablon.php>.
  La fuente publica 20 entradas recientes y es una vista limitada del mismo
  tablón; el archivo paginado proporciona una cobertura mayor. Se comprobó el
  RSS como vía de descubrimiento, pero no se cuenta como fuente independiente
  porque replica avisos del archivo.

El portal municipal confirma que el servicio de la web lo presta Diputación de
Badajoz. El banner «Anuncios BOP» dirige al boletín provincial general; queda
fuera del ámbito municipal. El enlace a la Plataforma de Contratación es un
servicio separado y también queda fuera. La cobertura incluye avisos de empleo,
normativa, patrimonio y cualquier otro tema presente en el tablón, sin filtros.

Enlaces oficiales útiles: [inicio municipal](https://torremejia.es/index.php),
[inicio de la sede](https://torremejia.sedelectronica.es/info.0),
[tablón archivado](https://torremejia.es/tablon.php),
[RSS del tablón](https://torremejia.es/atomtablon.php),
[BOP provincial (feed distinto)](https://torremejia.es/bop.php).

## Planeamiento y proyectos

No se activó un feed de proyectos. La web municipal conserva anuncios históricos
del Plan General y modificaciones puntuales —por ejemplo, [anuncio municipal de
modificación del PGM](https://torremejia.es/ver.php?pag=375)—, pero no se verificó
un índice vigente y estructurado que permita mantener el inventario completo de
instrumentos o expedientes. La sede ofrece el catálogo de trámites de Urbanismo,
no un registro público de proyectos. Los anuncios urbanísticos que aparezcan en
los tablones sí entran en la captura general de anuncios.

No se encontró un registro fiable de licencias concedidas; licencias y agenda se
mantienen desactivadas. No se asignaron coordenadas.

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_torremejia`
ejecutó 3 pruebas correctamente, incluidas una publicación de empleo ajena a
Urbanismo, extracción de adjuntos y la paginación/deduplicación de varias páginas. La captura viva
escribió `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.
