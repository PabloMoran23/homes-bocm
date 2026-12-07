# Velada: investigación de anuncios y planeamiento

Revisión y captura en vivo: 2026-12-06. Código INE 45181, provincia de Toledo, comunidad autónoma Castilla-La Mancha.

## Fuentes consultadas

- Tablón oficial de la sede electrónica (Gestiona): <https://velada.sedelectronica.es/board/>. Es el listado municipal de anuncios y el manifest usa el lector compartido `municipio.gestiona_board`.
- Sede electrónica y catálogo municipal: <https://velada.sedelectronica.es/info.0>. La herramienta de búsqueda encontró el índice y muestra categorías municipales, incluida Urbanismo y Vivienda, además de un módulo “Tablón de anuncios”. Las solicitudes públicas directas a esta página devolvieron una cadena de redirecciones 302 repetida; el navegador tampoco pudo abrirla. No se pudo verificar un archivo de anuncios accesible en esa página.
- Canal municipal de información “Velada Informa”: <https://www.bandomovil.com/velada>. El directorio de la aplicación oficial describe Bandos y categorías de comunicaciones; el sitio público mezcla avisos de servicio, eventos y noticias. Es una fuente municipal útil, pero no se presenta como tablón o boletín oficial ni como réplica dedicada del tablón legal, por lo que queda fuera de esta captura.
- Buscador del Boletín Oficial de la Provincia de Toledo: <https://bop.diputoledo.es/webEbop/>. Es el BOP provincial general, no un archivo dedicado a Velada; no se captura como feed separado. El BOP continúa siendo una referencia útil para localizar publicaciones provinciales de Velada.
- Perfil de contratante aparece entre los servicios de la sede, pero es una plataforma de contratación separada y queda fuera del alcance del tablón municipal.

## Captura del tablón

Ejecución de `municipio.anuncios_runner.update` con `manifest._output_dir` establecido en `evidence/`:

- Página del tablón visitada: 1 GET a `https://velada.sedelectronica.es/board/`.
- Paginación Gestiona: 0 clics de “Mostrar más”; la respuesta no contenía control de continuación y el listado presentaba 3 filas. Resultado `truncated=false`, estado del lector `complete=true` para el listado accesible.
- Resultado: 3 avisos, todos conservados como `clase: pendiente`, sin filtros de categoría o tema. La prueba determinista también fuerza dos páginas para comprobar que el lector une páginas y detecta el final.
- Metadatos de origen comunes: categoría `Anuncios`; URLs oficiales de vista previa y sede `velada.sedelectronica.es`. No se expusieron enlaces de adjuntos en las filas del tablón consultadas.

| Título | Fecha de publicación | Expediente | Procedimiento | Descripción disponible |
|---|---|---|---|---|
| ANUNCIO RESULTADO DEFINITIVO DE LA BAREMACION | 2026-11-27 | 46/2022 | Selecciones de Personal y Provisiones de Puestos | Resultado definitivo del proceso selectivo de tres plazas de personal de limpieza de edificios municipales |
| Anuncio de aprobación inicial | 2026-11-23 | 114/2026 | Elaboración y Aprobación del Presupuesto | Presupuesto Municipal 2027. Ayuntamiento de Velada |
| Anuncio de aprobación inicial en el BOP | 2026-11-23 | 353/2026 | Modificaciones Presupuestarias | Acuerdo del Pleno de 2026-11-18; aprobación inicial de modificación de crédito |

Las fechas proceden explícitamente de la columna “Fecha de Publicación”; el 2026-11-18 del tercer aviso procede de la descripción y no se ha usado como fecha de publicación. La respuesta no ofreció fecha de fin. Identificadores estables y URLs de los documentos se guardaron en `evidence/anuncios.jsonl`; estado de captura en `evidence/anuncios_state.json`.

## Planeamiento y cobertura

El catálogo oficial incluye el área “Urbanismo y Vivienda”, pero su página no se pudo abrir por el bucle de redirección. No se verificó un inventario público de expedientes de planeamiento ni un feed de proyectos fiable. Por ello `proyectos.enabled=false`; no se infieren proyectos de anuncios puntuales. `licencias.enabled=false` porque tampoco se verificó un registro público fiable. El horario/schedule queda desactivado y no se generan coordenadas ni jitter.

Cobertura verificada: listado vigente expuesto directamente en el tablón oficial. Cobertura no verificada: posible archivo histórico o páginas del catálogo que requieran acceso a través de la sede; la página de inicio consultada como alternativa (`/info.0`) no estuvo disponible por el bucle 302. El BOP general, las licitaciones separadas y el feed informativo general no forman parte del tablón municipal objeto de esta captura.
