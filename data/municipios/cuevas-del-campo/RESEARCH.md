# Cuevas del Campo: fuentes y captura

## Resultado de anuncios

Captura pública en vivo realizada el 2026-12-06 mediante `municipio.anuncios_runner.update`, con `manifest._output_dir` apuntando a `evidence/`. El resultado fue `status=ok`, 11 registros, `clicks=0`, `truncated=false` y `complete=true`. Los 11 registros quedan como `clase: pendiente`.

| Fuente oficial | Filas capturadas | Fechas de publicación visibles |
| --- | ---: | --- |
| [Tablón de anuncios Gestiona](https://ayuntamientodecuevasdelcampo.sedelectronica.es/board/) | 5 | 2026-11-25, 2026-11-24, 2026-11-20 y dos del 2026-11-13 |
| [Anuncios municipales](https://cuevasdelcampo.es/participacion/anuncios/) y su [detalle de Punto Limpio](https://cuevasdelcampo.es/participacion/anuncios/Punto-Limpio-de-Cuevas-Del-Campo-00001/) | 1 | 2024-01-22 |
| [Archivo de Bandos Municipales](https://cuevasdelcampo.es/ayuntamiento/bandos-municipales/) | 2 | La página no documenta fecha de publicación |
| [Archivo de Ordenanzas](https://cuevasdelcampo.es/ayuntamiento/ordenanzas/) | 3 | La página no documenta fecha de publicación |

La tabla de Gestiona expone cinco avisos y no ofrece enlace de archivo ni control de siguiente página en la respuesta consultada. Se recorrió la lista completa expuesta; contiene avisos de órganos de gobierno, empleo público y una ordenanza, sin filtros por materia. Se conservaron título, URL de documento, expediente, procedimiento, categoría, descripción y fecha cuando los proporcionó la sede. Todas las fechas capturadas están entre 2026-11-13 y 2026-11-25.

La sección municipal «Anuncios» mostró un artículo, «Punto Limpio de Cuevas Del Campo», con fecha 2024-01-22 y PDF adjunto. Los dos bandos y las tres ordenanzas se conservan como publicaciones de sus respectivos archivos y con sus enlaces PDF. Los nombres de algunos ficheros incluyen cadenas con apariencia de fecha, pero las páginas no las identifican como fechas de publicación; por eso `fecha_publicacion` queda vacía.

Las páginas de anuncios, bandos y ordenanzas no mostraban paginación. Se incluyeron todas las publicaciones enlazadas en cada página visible. El estado de la captura cubre estas listas expuestas; la web municipal no presenta un archivo histórico adicional ni un control para solicitar páginas anteriores.

## Otras fuentes examinadas

- [Portada municipal](https://cuevasdelcampo.es/inicio/) y [enlace municipal «Tablón de anuncios»](https://cuevasdelcampo.es/ayuntamiento/tablon-de-anuncios-00001): el segundo redirige al tablón Gestiona indicado arriba.
- [Plan de ordenación urbana](https://cuevasdelcampo.es/ayuntamiento/plan-de-ordenacion-urbana/): ofrece documentación estática, incluida `20210406_MEMO JUSTIFICATIVA FINAL.pdf`, no un inventario verificable de expedientes/proyectos.
- [Transparencia, apartado urbanístico de la sede](https://ayuntamientodecuevasdelcampo.sedelectronica.es/transparency/a85b860a-153e-4383-b53a-3b09b8fc3326/): la página informa de 29 entradas en «7.1. Planeamiento urbanístico», pero las entradas se cargan mediante Wicket AJAX. La lectura pública de la acción enlazada devolvió HTTP 200 con un byte de espacio y no expuso los registros. No se usó como feed de proyectos por no poder verificar títulos, expedientes ni estado.
- [Perfil del contratante municipal](https://cuevasdelcampo.es/ayuntamiento/perfil-del-contratante/) enlaza con la [Plataforma de Contratación del Sector Público](https://contrataciondelestado.es/wps/portal/plataforma), un servicio separado de contratación, fuera de esta captura.
- El [BOP general de Granada](https://bop.dipgra.es/) es un boletín provincial general, no un archivo dedicado a Cuevas del Campo. Se excluye como feed independiente. Los avisos y documentos municipales que ya aparecen en los tablones/archivos oficiales sí se conservaron.

Por tanto, `proyectos.enabled=false`: el municipio ofrece una página de documentación urbanística y una categoría de transparencia cuyo contenido no fue extraíble en la consulta pública, pero no se verificó un feed fiable de proyectos. `licencias.enabled=false`; no se encontró un registro público fiable de licencias concedidas. `schedule.enabled=false`.

## Evidencia local

`evidence/anuncios.jsonl` y `evidence/anuncios_state.json` contienen el resultado real del runner. `evidence/source_index.json` enumera URLs, conteos y descargas. Se guardaron las páginas HTML consultadas y los cinco PDF de los archivos de bandos y ordenanzas, además de la respuesta AJAX fallida de la categoría de transparencia.

Prueba determinista: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_cuevas_del_campo`.
