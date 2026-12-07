# La Pedraja de Portillo — INE 47111

Investigación y captura: 6 de diciembre de 2026.

## Anuncios oficiales

- Tablón municipal de la sede Gestiona: https://lapedrajadeportillo.sedelectronica.es/board/
- Entrada municipal del portal provincial: https://lapedrajadeportillo.ayuntamientosdevalladolid.es/al-dia/tablon-de-anuncios-en-sede-electronica . En la consulta observada redirige al mismo tablón Gestiona; no es una lista independiente.
- Lista municipal «Noticias» (portal oficial alojado por la Diputación): https://lapedrajadeportillo.ayuntamientosdevalladolid.es/al-dia/noticias . Se recorren sus páginas numeradas y se unen sus publicaciones al tablón sin filtrar por tema. La página «Al día» muestra la misma colección; la ruta «Noticias» es el archivo paginado.
- Página «Mi municipio en el BOP»: https://lapedrajadeportillo.ayuntamientosdevalladolid.es/al-dia/mi-municipio-en-el-bop . En la consulta pública devolvió una página sin listado de edictos ni documentos. El BOP provincial general no se captura como un feed distinto.
- La portada oficial de la sede anuncia el módulo «Tablón de anuncios» y enlaza su tablón. El lector compartido Gestiona procesa sus filas, categorías, procedimiento, expediente, descripción y fechas, y sigue el botón AJAX «Mostrar más» mientras exista.

Captura viva del tablón Gestiona: 5 avisos en una página, sin botón de paginación visible. La página contiene cuatro avisos de ayudas/subvenciones (dos convocatorias y dos modelos) y un aviso de servicios; se conservan todos, sin filtrar por materia. Las cinco filas exponen fecha, expediente, procedimiento, categoría y descripción. Los documentos se enlazan mediante sus URLs `preview-document`.

La lista municipal «Noticias» expone 44 publicaciones en 6 páginas durante esta lectura. Se visitaron las seis páginas y se intentó consultar el detalle oficial de las 44 publicaciones: 39 detalles respondieron y documentan fecha de publicación; 5 rutas de detalle devolvieron HTTP 404. Para esas cinco se conserva el título y el enlace oficial desde la lista, y se marca el fallo en cada registro (`detalle_error`); no se inventan fecha ni adjuntos. Entre los detalles accesibles, uno incluía un enlace de documento. El pipeline marca el conjunto `complete=false` por estos cinco detalles inaccesibles. El archivo de noticias incluye avisos, licitaciones/enajenaciones, normas y otras publicaciones, por lo que se captura entero sin usar palabras clave.

La captura ejecutada escribió `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`: 49 filas (5 Gestiona + 44 publicaciones del portal municipal), `complete=false`, 5 pasos de paginación del archivo municipal y 0 clics AJAX del tablón. Las fechas explícitas de ambos portales se normalizan a ISO; las no documentadas quedan vacías. La prueba determinista recorre dos páginas simuladas del lector compartido y conserva un aviso no urbanístico.

## Planeamiento y proyectos

PLAU es el Archivo de Planeamiento Urbanístico y Ordenación del Territorio de la Junta de Castilla y León. La consulta municipal oficial es https://servicios.jcyl.es/PlanPublica/searchVPubDocMuniPlau.do?provincia=47%26municipio=111%26bInfoPublica=N . La página identifica expresamente «Pedraja de Portillo, La» en la selección provincial y devuelve un listado municipal con paginación de 15 filas. En esta revisión indicaba 22 resultados (páginas 1–15 y 16–22). Los registros exponen figura/instrumento, fecha de publicación, fecha del acuerdo, título, documento/listado y, en su caso, enlace al BOCyL. La adapter conserva ambos tipos de fecha, título, referencia oficial y enlaces accesibles, sin coordenadas ni fases inferidas. La salida normal de proyectos se mantiene activa.

La captura de planeamiento tiene alcance de archivo municipal publicado por PLAU; no incorpora el BOCyL general ni servicios de contratación. Licencias siguen desactivadas porque no se verificó un registro público de licencias concedidas. `schedule` está desactivado porque el archivo no acredita cronogramas municipales de ejecución.

## Resultado y límites observados

- Anuncios: el tablón actual expuso 5 filas en una página. El archivo municipal de noticias expuso 44 filas en 6 páginas; cinco páginas de detalle dieron HTTP 404 (ver enlaces y `detalle_error` en `evidence/anuncios.jsonl`), por lo que la unión queda parcial. La entrada provincial del tablón redirige al Gestiona y no genera otra copia.
- Planeamiento: 22 entradas en 2 páginas durante la inspección; el adaptador sigue el total comunicado por el archivo y marca truncamiento ante fallos, repetición de página o discrepancia de páginas.
- La sede conserva únicamente anuncios actualmente visibles; no ofrece un archivo público de retirados identificado durante esta revisión. No se consultaron BOP provincial general, BOCyL como feed de anuncios ni PLACE independiente, por quedar fuera del alcance del tablón municipal.
- Fuente de planificación y fuentes de avisos son independientes; los anuncios se capturan pendientes de clasificación por el pipeline común.

## Comprobaciones

Se ejecutó `python -m unittest municipio.test_la_pedraja_de_portillo`; incluye la lectura de dos páginas del lector Gestiona y la conservación de un aviso no urbanístico. La captura viva se ejecutó mediante `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`.
