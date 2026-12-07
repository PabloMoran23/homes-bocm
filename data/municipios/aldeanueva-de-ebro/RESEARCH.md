# Aldeanueva de Ebro — INE 26008

Verificación y captura pública de solo lectura: 2026-12-06.

## Tablón oficial y cobertura

- Sede electrónica oficial: https://aldeanuevadeebro.sedelectronica.es/info.0
- Tablón electrónico enlazado desde la sede: https://aldeanuevadeebro.sedelectronica.es/board/
- Web municipal: https://aytoaldeanuevadeebro.larioja.org/

La sede se identifica como espublico Gestiona. Se configuró el lector compartido
`municipio.gestiona_board` con la URL oficial `/board/`, sin filtros de categoría
ni fecha. En la página, el filtro «Mostrando: Todos» despliega las categorías
«Anuncios», «Ayudas y Subvenciones», «Bandos», «Empleo Público», «Ordenanzas y
reglamentos», «Órganos de gobierno», «Presupuesto» y «Urbanismo». La captura se
hizo con «Todos»; incluye avisos no urbanísticos como convocatorias, empleo,
contrataciones, ordenanzas, subvenciones y presupuesto. El tablón tiene control
«Mostrar más» de Wicket, que el lector compartido recorre manteniendo la sesión.

Captura real mediante `municipio.anuncios_runner.update` con `manifest._output_dir`
apuntando a `evidence/`: **19 anuncios**, 1 clic AJAX (dos páginas/respuestas),
`truncated: false`, `complete: true`. Los 19 tienen título, URL de vista previa
del documento, UUID documental, expediente, categoría, procedimiento, descripción
y fecha de publicación documentados por la sede. Las fechas publicadas abarcan
2026-01-01–2026-12-01; no se informó fecha de fin para ninguno. El lector conserva
la URL oficial `preview-document` de cada aviso; en esa página de documento la
sede ofrece «Descargar una copia» mediante un enlace Wicket de sesión, no como una
URL fija de adjunto en la fila del tablón.

Distribución original de categoría observada (19): Ordenanzas y reglamentos 8,
Anuncios 5, Órganos de gobierno 2, Presupuesto 2, Ayudas y Subvenciones 1 y Empleo
Público 1. Se guardó la categoría y procedimiento originales; la clasificación
de la canalización quedó como `pendiente`.

La ficha de inicio `https://aldeanuevadeebro.sedelectronica.es/info.1` redirige a
`/info.0` y muestra un extracto reciente del mismo tablón. Su enlace «Archivo»
abre el catálogo de trámites y «Solicitud de Consulta de Fondos del Archivo»;
no es un archivo de anuncios. El tablón completo no ofrece un listado separado
de avisos archivados en el menú observado. La página institucional enlaza el
perfil de contratante a https://contrataciondelestado.es; es un servicio de
contratación separado y no se incorporó a la captura. El BOR general de La Rioja
también queda fuera; los anuncios municipales que el Ayuntamiento publica en su
tablón electrónico sí quedan incluidos allí.

## Planeamiento y otras fuentes

La página municipal de referencia es
https://aytoaldeanuevadeebro.larioja.org/aldeanueva-de-ebro/planeamiento-urbanistico-y-cartografia
y enlaza el Sistema de Información Urbanística de La Rioja en
http://siu.larioja.org/. El enlace oficial redirigió a HTTPS y devolvió HTTP 403
con un desafío de Cloudflare en el acceso público probado. No se pudo verificar
un feed procesable de actuaciones o expedientes vigentes. El BOR acredita la
aprobación definitiva del Plan General Municipal el 2002-09-19 y su publicación
el 2002-11-19, pero es una publicación histórica individual, no un inventario
actual de proyectos; por ello `proyectos.enabled: false`. Tampoco se verificó un
registro municipal de licencias concedidas (`licencias.enabled: false`).

## Validación reproducible

- Captura: `evidence/anuncios.jsonl` (19 filas) y
  `evidence/anuncios_state.json` (`complete: true`, un clic AJAX).
- Pruebas: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_aldeanueva_de_ebro -v` — 2 pruebas correctas. Cubren configuración de INE y captura y paginación con avisos no urbanísticos.
- No se accedió a sistemas autenticados, no se escribieron sitios externos y no
  se usaron base de datos, despliegue o GitHub.
