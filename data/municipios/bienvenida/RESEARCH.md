# Bienvenida: fuentes y captura de anuncios

## Tablón municipal

- Fuente principal verificada: [Tablón de anuncios de la Sede Electrónica de Bienvenida](https://bienvenida.sedelectronica.es/board/), una sede Gestiona. El portal oficial municipal enlaza a esta sede desde su [página del Ayuntamiento](https://ayuntamientodebienvenida.es/ayuntamiento/).
- Se configuró el lector Gestiona compartido con `anuncios.enabled: true` y la URL oficial del tablón en el manifest. El listado permite búsqueda por texto y usa el paginador «Mostrar más» cuando hay más resultados. En la lectura del 2026-12-06 el tablón mostró cuatro filas y no ofreció paginador, así que se visitó una página (cero clics de paginación). La lectura terminó sin errores ni truncamiento.
- Se revisó el HTML del tablón y su navegación visible. No aparece enlace a archivo histórico, edictos caducados ni un segundo tablón municipal. La página de inicio de la sede reproduce las entradas recientes, no un archivo independiente. Por tanto no se detectó una lista pública adicional que se pudiera consultar para avisos archivados.
- El portal municipal también ofrece [Actualidad](https://ayuntamientodebienvenida.es/actualidad-2/) y un [archivo del Perfil del Contratante](https://ayuntamientodebienvenida.es/ayuntamiento/perfil-del-contratante/). Se revisaron como referencias: Actualidad es una sección de noticias y el perfil enlaza el servicio externo de contratación; ninguno se presenta como un tablón o boletín de anuncios municipal. La sede enlazada por el Ayuntamiento ofrece el tablón oficial capturado arriba.
- Cada fila enlaza a un documento oficial `preview-document` en la sede; la vista previa muestra los metadatos del documento y una acción «Descargar una copia» en PDF. Se conserva en la captura el enlace oficial a la vista previa, además del identificador documental de Gestiona.

## Resultado de la captura local

La captura en `evidence/` se ejecutó el 2026-12-06 mediante `municipio.anuncios_runner.update`, con `manifest._output_dir` apuntando a `evidence/`. Se recorrió una página del tablón y se abrió una vista previa de documento para verificar el enlace de descarga. Estado: `status=ok`, 4 avisos, 0 clics, `truncated=false`, `complete=true`. Los cuatro quedan como `clase: pendiente` para clasificación posterior.

| Fecha de publicación | Título | Expediente | Procedimiento | Categoría original |
| --- | --- | --- | --- | --- |
| 2026-11-30 | 56 ACTAS DE ESCRUTINIOS- (CONGRESO Y SENADO) ELECCIONES GENERALES 29-11-2026 | 189/2026 | Elecciones | Anuncios |
| 2026-10-07 | 20261007_Otros_PUBLICIDAD PLAN PROVINCIAL DE EMPLEO 2026-2027 FINANCIADO POR LA DIPUTACION DE BADAJOZ | 121/2026 | Subvenciones Solicitadas a Otra Administración | Anuncios |
| 2026-09-29 | RELACIÓN DE PUESTOS DE TRABAJO PUBLICACION BOP | 212/2023 | Planificación y Ordenación de Personal | Anuncios |
| 2026-07-13 | BOP APROBACION DEFINTIVA ORDENANZA TRAFICO Y SEGURIDAD VIAL | 60/2026 | Disposiciones Normativas | Ordenanzas y reglamentos |

The capture covers non-urbanism material as well as rules and employment. The general [Boletín Oficial de la Provincia de Badajoz](https://www.dip-badajoz.es/bop/) and the [Perfil del Contratante](https://ayuntamientodebienvenida.es/ayuntamiento/perfil-del-contratante/) are useful official references, but are respectively a general provincial gazette and a separate procurement service, so they are not included as feeds in the municipal board capture. Notices that the municipality also places on its own board are captured there.

## Planeamiento y proyectos

No se localizó un feed fiable de expedientes municipales de planeamiento en curso. El [inventario de planeamiento municipal del MIVAU](https://cdn.mivau.gob.es/portal-web-mivau/urbanismo-suelo/planeamiento-urbanistico/Extremadura.pdf) identifica para Bienvenida las Normas Subsidiarias (1994); una [publicación del DOE](https://doe.juntaex.es/otrosFormatos/html.php?anio=2025&doe=1520o&xml=2025063003) también las cita como vigentes. El [visor SITEX de la Junta de Extremadura](https://sitex.juntaex.es/SITEX/) permite consultar figuras de planeamiento; estos son inventario/visor de normativa vigente y no exponen un inventario municipal de nuevos expedientes que se pueda actualizar como feed de proyectos. Por ello `proyectos.enabled` permanece en `false`. Las publicaciones del DOE o BOP de carácter general no se tratan como tablones municipales.

`licencias.enabled` y `schedule.enabled` están desactivados. `geocode.jitter_missing` permanece en `false`.
