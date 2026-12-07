# Trujillanos: fuentes municipales

## Tablón oficial

- Entrada de la [Sede Electrónica del Ayuntamiento de Trujillanos](https://sede.trujillanos.es/portal/entidades.do?ent_id=43&idioma=1&pes_cod=-1). La portada anuncia el «TABLÓN DE ANUNCIOS» y enlaza el tablón virtual municipal.
- Espejo municipal alojado por la Diputación de Badajoz: [Tablón Virtual de Trujillanos](https://accede.dip-badajoz.es/portal/noEstatica.do?ent_id=43&idioma=1&opc_id=268&pes_cod=6). El lector consulta el listado público en `https://accede.dip-badajoz.es/sede/tablonElectronico.do`.
- La sede muestra una única lista pública, «1. - Ayuntamiento». No aparece otro apartado ni un archivo independiente. La consulta del listado devuelve los 94 documentos disponibles, desde 2022-06-21 hasta 2026-11-05. La tabla de la web pagina en el navegador; su API entrega todos los documentos en una respuesta, así que no hay páginas remotas que recorrer.
- Se guarda un registro por documento con ID estable basado en su `docId`, título, enlace oficial de verificación del documento, fecha de publicación documentada y los códigos fuente disponibles. El endpoint no ofrece categoría, procedimiento, expediente, descripción ni fecha de caducidad para estos documentos; esos campos quedan vacíos. `docFca` también está vacío en los 94 registros. No se asignaron fechas no acreditadas.
- Lectura de captura: HTML inicial del tablón y 2 consultas del API (raíz de secciones y lista Ayuntamiento). Resultado: 94 documentos únicos, 94 con título, ID de documento, URL verificable y fecha de publicación; 0 con categoría, procedimiento, expediente, descripción o fecha de fin; `truncated=false`. Prueba de acceso a un enlace de verificación confirmó que es público.
- La captura viva se conservó en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`; se obtuvo mediante `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`.

## Fuentes relacionadas y límites de alcance

- La web municipal indicada como [Ayuntamiento](http://www.aytotrujillanos.es/?page_id=19) es una entrada útil. No se identificó allí un tablón municipal distinto del de la sede.
- La sede indica que los nuevos expedientes de contratación se publican en la [Plataforma de Contratación del Sector Público](https://contrataciondelestado.es/). Es un servicio de contratación separado, por lo que no se incorpora al tablón municipal.
- El [Boletín Oficial de la Provincia de Badajoz](https://www.dip-badajoz.es/bop/) es un boletín provincial general, sin un archivo de ediciones dedicado exclusivamente a Trujillanos; queda fuera del lector municipal.
- No se encontró un inventario municipal fiable de planeamiento ni expedientes urbanísticos con publicaciones enlazadas. La sede ofrece un trámite de entrada de Urbanismo, que no es un feed de publicaciones. Por ello `proyectos.enabled` permanece en `false`; licencias y calendario también están desactivados.

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_trujillanos` ejecuta 2 pruebas: conservación de un aviso de contratación no urbanístico y recorrido de todos los registros en varias secciones con una lista que excede una página visual.
