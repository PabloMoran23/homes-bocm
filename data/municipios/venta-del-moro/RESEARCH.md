# Venta del Moro — investigación de fuentes

## Fuentes oficiales consultadas

- Tablón electrónico vigente: [https://ventadelmoro.sedelectronica.es/board/](https://ventadelmoro.sedelectronica.es/board/), alojado en la sede electrónica oficial Gestiona. Se usa el lector compartido, que sigue la paginación AJAX de «Mostrar más» y no filtra por tema, categoría ni fecha.
- Sede electrónica y catálogo de trámites: [https://ventadelmoro.sedelectronica.es/](https://ventadelmoro.sedelectronica.es/). La sede enlaza su web municipal y la Plataforma de Contratación del Sector Público; esta última es un servicio independiente y queda fuera de esta captura.
- La sede no expone en la página del tablón una lista o archivo histórico separado. La lectura cubre anuncios visibles en el tablón vigente. El archivo general del Boletín Oficial de la Provincia de Valencia es una fuente distinta, por lo que no se incorpora ni se considera requisito para completar el tablón municipal.
- La sede ofrece procedimientos de Urbanismo y Actividades, pero no se verificó un inventario público de planeamiento actualizado, fiable y dedicado. Por ello `proyectos.enabled=false`; las publicaciones de planeamiento que se publiquen en el tablón sí forman parte de anuncios.

## Captura de verificación

Captura local mediante `municipio.anuncios_runner.update` con `manifest._output_dir` dirigido a `evidence/` (6 de diciembre de 2026): resultado `ok`, **2 anuncios**, 0 clics de paginación y `truncated=false`.

Páginas visitadas: `https://ventadelmoro.sedelectronica.es/board/` (HTML inicial; no había botón «Mostrar más»). Los registros visibles tenían fecha de publicación 2026-10-26 y 2026-10-23. Ambos incluían título/código de aviso, descripción, expediente, procedimiento (`Procedimiento Genérico` y `Celebración Matrimonios Civiles y Uniones de Hecho`), categoría (`Anuncios`) y enlace oficial `preview-document`.

El segundo registro es un anuncio de delegación de matrimonio civil, ajeno a urbanismo, y confirma que la captura no descarta avisos por materia. No se encontró una página pública de archivo del tablón; la cobertura temporal es, por tanto, el contenido que la sede oficial muestra actualmente. La captura de anuncios es completa para esa página vigente, pero no equivale a un histórico del tablón.

## Validación

`python -m unittest municipio.test_venta_del_moro` usa páginas HTML sintéticas para comprobar metadatos de un aviso de empleo y lectura de varias páginas. La captura local real escribió `anuncios.jsonl` y `anuncios_state.json` en `evidence/`.
