# Valdeaveruelo — 19300

Investigación y captura: 6 de diciembre de 2026.

## Tablón municipal

Fuente oficial principal: [tablón de anuncios de la sede electrónica](https://valdeaveruelo.sedelectronica.es/board/), una sede Gestiona. La [portada municipal](https://www.valdeaveruelo.com/) enlaza la sede y la página municipal [Anuncios y bandos](https://www.valdeaveruelo.com/anuncios-y-bandos/) ofrece el acceso complementario. La ordenanza municipal de administración electrónica identifica `https://valdeaveruelo.sedelectronica.es` como sede y dispone la existencia de un tablón de edictos electrónico.

La página municipal de Anuncios y bandos se comprobó directamente: devuelve HTTP 200, pero solo presenta el encabezado de la página, sin entradas, enlaces de avisos, archivo, filtros ni paginación. No hay un archivo de avisos alternativo expuesto en esa página. Las secciones de empleo y perfil del contratante del sitio municipal son apartados temáticos, no tablones completos; no se usaron para filtrar ni ampliar la captura. El BOP general de Guadalajara y el servicio independiente de contratación quedan fuera del alcance municipal. El propio título de un aviso actual alude al BOP, pero se captura desde el tablón municipal.

## Resultado de lectura en vivo

`municipio.anuncios_runner.update` se ejecutó con `manifest._output_dir` apuntando a `evidence/`. El lector compartido consultó la URL oficial del tablón una vez: una página, cero clics «Más publicaciones», un aviso y `truncated=false` (`complete=true`). Resultado: `status=ok`, 1 registro, conservado como `clase=pendiente` para clasificación posterior.

Aviso capturado:

- Título: «13.- Anuncio BOP aprobación definitiva».
- URL del documento: https://valdeaveruelo.sedelectronica.es/preview-document/57dcccaa-2714-40f8-9e2d-da51189ea5e6
- Documento Gestiona: `57dcccaa-2714-40f8-9e2d-da51189ea5e6`.
- Expediente: `427/2026`.
- Categoría original: `Presupuesto`.
- Procedimiento original: `Elaboración y Aprobación del Presupuesto`.
- Descripción: `Modificación de crédito del Presupuesto 2026`.
- Fecha de publicación: `2026-11-30`.
- El tablón no ofrece un enlace de adjunto separado en la fila observada; el enlace de vista previa del documento se conserva como `url`.

La respuesta observada contiene un único registro y no presenta el control de carga adicional. El archivo de captura está disponible en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`. Una lectura completa solo demuestra la cobertura del tablón publicado por Gestiona en esta consulta; no permite afirmar que el archivo municipal vacío contenga avisos históricos.

## Planeamiento y otros componentes

El sitio oficial enlaza [POM actualizado en 2022](https://www.valdeaveruelo.com/wp-content/uploads/pom-actualizado-2022.pdf). Es el documento municipal de planeamiento localizado, pero no es un feed de publicaciones ni un inventario de expedientes/proyectos. Por ello `proyectos.enabled=false`; la cobertura de proyectos no está habilitada y no se generan registros sintéticos a partir del documento. No se verificó un registro público de licencias concedidas (`licencias.enabled=false`). El calendario no tiene fuente oficial verificada (`schedule.enabled=false`).

## Validación

Comando: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_valdeaveruelo -v`.

Resultado: 2 pruebas correctas. Se comprueba un aviso de empleo (no urbanismo), su categoría y fecha originales, la URL de documento y la paginación de dos páginas mediante «Más publicaciones». La captura real produjo un aviso; no quedó bloqueada ni truncada.
