# Casatejada — fuentes y cobertura

Verificación realizada el **2026-12-06**. Las URLs de captura y consulta son públicas y se leyeron sin autenticación ni escrituras externas.

## Tablón municipal

- Fuente principal: [Tablón de anuncios de la sede electrónica de Casatejada](https://casatejada.sedelectronica.es/board/), plataforma Gestiona (`casatejada.sedelectronica.es`). Se configuró `anuncios.enabled: true` y esa URL oficial en el manifest; el lector compartido `municipio.gestiona_board.read_board` recoge todas las filas, sin filtro temático.
- El tablón mostraba el selector **“Mostrando: Todos”**, búsqueda libre y las columnas Documento, Expediente, Procedimiento, Categoría, Descripción y Fecha de Publicación. El listado entregó seis registros en una página; no expuso un botón «Mostrar más» ni una página siguiente. El lector hizo **1 petición de listado, 0 clics de paginación**, devolvió **6 avisos**, `truncated=false` y estado `complete=true`.
- Se comprobó una URL [de vista previa documental](https://casatejada.sedelectronica.es/preview-document/1196d086-7652-42fb-9c9a-2597bcfbfd4f): muestra el PDF y el control «Descargar una copia». Los seis registros conservan sus URL oficiales `preview-document` en `evidence/anuncios.jsonl`; no se infieren fechas ni adjuntos que no figuren en el listado.
- Categoría original en los seis casos: `Anuncios`. Se conservaron los títulos, expedientes, procedimientos, descripciones y fechas publicados en la tabla. El tablón mezcla materias y años; por ejemplo, contiene una convocatoria de elección del Juez de Paz, anuncios de subvención y el catálogo de caminos públicos. Todos quedan como `clase: pendiente` para clasificación posterior.

### Registros obtenidos

| Fecha de publicación | Título del tablón | Expediente | Procedimiento |
|---|---|---|---|
| 2026-11-26 | Convocatoria Junta Ordinaria | 282/2026 | Procedimiento Genérico |
| 2026-11-18 | Anuncio Elección Juez de Paz Titular BOP-2026-5405 | 260/2026 | Juzgado de Paz |
| 2026-11-09 | ANUNCIO publicidad suvención Plan Extraordinario II Diputación Provincial | 217/2026 | Subvenciones Solicitadas a Otra Administración |
| 2026-11-06 | Anuncio | 280/2025 | Inventario o Catálogo de Bienes |
| 2026-03-17 | ANUNCIO publicidad subv | 232/2025 | Subvenciones Solicitadas a Otra Administración |
| 2024-12-30 | Candidatos a jurado bienio 2025-2026 | 248/2024 | Actuaciones Judiciales |

La sede no ofrecía en el tablón una ruta o control separado de archivo histórico. No se encontró una segunda réplica municipal oficial del tablón. Por ello, `complete=true` describe el listado íntegro que la sede expuso, no un archivo histórico que la sede no enlaza.

## Publicaciones oficiales relacionadas, fuera de este tablón

- La sede enlaza al [Boletín Oficial de la Provincia de Cáceres](https://bop.dip-caceres.es/) y al [Diario Oficial de Extremadura](https://doe.juntaex.es/). Ambos son boletines generales, no archivos municipales dedicados; sus anuncios municipales no se suman a esta captura. Ejemplo de publicación oficial en el BOP: [BOP-2026-5304, catálogo de caminos públicos](https://bop.dip-caceres.es/bop/services/anuncios/contenidoPdfIdAnuncio?csv=BOP-2026-5304). La referencia al BOP ayuda a encontrar documentos oficiales, pero no constituye un feed municipal aparte.
- La sede también enlaza el perfil del contratante. No se incorporó: es un servicio de contratación separado, no el tablón municipal.

## Planeamiento / proyectos

- El registro oficial [SITEX — ficha 37054](https://sitex.juntaex.es/SITEX/ptofiguras/viewsigcat/37054) identifica un **Plan General Municipal de Casatejada**, estado **En trámite**, ámbito Casatejada. La ficha no define trámites, fechas ni geometría. Se habilitó `proyectos.enabled: true` y el adaptador emite ese único registro en `evidence/proyectos.jsonl`, sin fechas inventadas ni coordenadas.
- SITEX es el registro de planeamiento de la Junta de Extremadura, no una lista completa de publicaciones del tablón. Para anuncios sobre planeamiento que el Ayuntamiento publique en su sede, la captura del tablón los incluye junto con las demás categorías. El DOE y el BOP pueden contener aprobaciones o modificaciones, pero no se incorporaron como feeds del tablón.
- La ficha oficial de SITEX permite consultar el expediente y sus trámites cuando se registren. El resultado actual no ofrece una geometría municipal del PGM; `publication_ready` permanece `false`.

## Limitaciones y validación

- Cobertura de anuncios: captura completa de las seis filas que la sede expuso el día de consulta. No hay fallo de página, cap ni bucle en esta lectura. No se afirma cobertura de archivos históricos no enlazados, del BOP general, del DOE general ni del servicio separado de contratación.
- Licencias y calendario: `licencias.enabled: false`, `schedule.enabled: false`; `geocode.jitter_missing: false`.
- Validación: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_casatejada` ejecutó y aprobó **2 pruebas**. Se probó un aviso no urbanístico, la unión de dos páginas simuladas y el parseo del registro SITEX sin fechas. La captura en vivo vía `municipio.anuncios_runner.update` terminó con `status=ok`, 6 filas y `truncated=false`.
