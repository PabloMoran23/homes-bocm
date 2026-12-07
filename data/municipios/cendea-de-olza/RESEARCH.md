# Cendea de Olza / Oltza Zendea

## Anuncios oficiales

- Fuente capturada: [tablón municipal de la sede electrónica](https://ayuntamientoolza.sedelectronica.es/board/), servido por esPublico Gestiona.
- El sitio municipal enlaza su sección [Actualidad > Tablón](https://www.ayuntamientoolza.com/actualidad/tablon/); en la consulta del 2026-12-06 esta ruta resolvió al mismo tablón Gestiona, por lo que no es un segundo listado independiente.
- La sede de inicio también muestra una selección reciente del tablón: [sede electrónica](https://ayuntamientoolza.sedelectronica.es/info.0). Se trata de la misma fuente; el tablón completo se pagina mediante «Mostrar más».
- No se encontró un archivo histórico separado de anuncios. El lector compartido recupera todos los registros que el tablón expone actualmente; no infiere avisos retirados.
- No se agregan el BON general de Navarra ni el perfil/portal general de contratación como fuentes del tablón municipal.

## Captura local

Ejecución de `municipio.anuncios_runner.update` con `manifest._output_dir = evidence/`, el 2026-12-06:

- Estado: `ok`; 76 anuncios; `complete: true`; `truncated: false`.
- Se visitó la página inicial y se realizaron 7 llamadas «Mostrar más» (8 páginas por lote, contando la inicial). No se repitieron lotes ni hubo fallos.
- Categorías originales: Anuncios (33), Empleo Público (26), Órganos de gobierno (15), Bandos (1), Ayudas y Subvenciones (1). Todos quedaron con clase `pendiente`; no se filtró por materia.
- 59 filas contenían fecha explícita de publicación; rango documentado: 2023-07-21 a 2026-11-27. Las restantes no tenían fecha en el campo que expone el tablón. No se generaron fechas de fin.
- Se conservaron título, URL del documento en la sede, expediente, procedimiento, categoría y descripción cuando estaban disponibles. Los adjuntos pueden consultarse desde las fichas `preview-document` de la sede.
- Evidencia cruda de la captura: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

La captura cubre el tablero expuesto al público en la fecha de consulta. No hay archivo histórico independiente verificado; por tanto, la exhaustividad afirmada es para el listado actual y sus páginas accesibles.

## Planeamiento y cobertura normal

La [página municipal de planes de ordenación urbana y convenios](https://www.ayuntamientoolza.com/transparencia/planes-de-ordenacion-urbana-y-convenios-urbanisticos/) y la sección [Transparencia](https://www.ayuntamientoolza.com/transparencia/) publican información sobre PGOU, modificaciones, planes parciales y convenios. También se localizó un documento de participación del nuevo Plan General Municipal de 2022. Estas páginas ofrecen información y documentos estáticos, pero la revisión no verificó un inventario activo de proyectos urbanísticos con expedientes y cambios rastreables que sirva como feed municipal; por eso `proyectos.enabled: false`. Esto no desactiva la captura de anuncios de planeamiento que aparezcan en el tablón general.

`licencias.enabled` y `schedule.enabled` quedan desactivados. `geocode.jitter_missing` permanece en `false`; no se asignan coordenadas.
