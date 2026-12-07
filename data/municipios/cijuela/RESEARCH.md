# Cijuela: fuentes y captura

## Fuentes oficiales comprobadas

- [Tablón municipal de la sede electrónica](https://cijuela.sedelectronica.es/board/): sede Gestiona de Cijuela. El sitio municipal enlaza a este tablón desde [Administración electrónica](https://www.ayuntamientocijuela.com/admin-electronica/). No se encontró un tablón municipal paralelo en el sitio web.
- [Inicio de la sede electrónica](https://cijuela.sedelectronica.es/): enlaza los servicios municipales y la misma sede. El tablón tiene un listado único con búsqueda, selector de tipo y «Mostrar más»; no presenta un archivo histórico separado. La lista consultada sí conserva publicaciones antiguas (desde 2010 en esta lectura).
- [Consulta del Planeamiento Urbanístico de Andalucía (SITUA)](https://ws132.juntadeandalucia.es/situadifusion/pages/search.jsf): buscador regional oficial para consultar planes aprobados y en tramitación, además del libro de registro municipal. No es un feed municipal de proyectos con una salida pública estable que se haya podido verificar para Cijuela; se deja `proyectos.enabled: false`. Como referencias de planeamiento publicadas para expedientes concretos, véanse el [anuncio de aprobación inicial del PGOU en BOJA (2023)](https://www.juntadeandalucia.es/boja/2023/105/65), la [aprobación definitiva del Estudio de Detalle en el BOP de Granada (2025)](https://bop-admin.dipgra.es/export/sites/bop/.galleries/Documentos-Anuncios-en-PDF/firmado-1760396460162-final-275c57b4-2.pdf#page=7) y la [ficha de Cijuela del inventario de planeamiento de MIVAU](https://cdn.mivau.gob.es/portal-web-mivau/urbanismo-suelo/planeamiento-urbanistico/Andaluc%C3%ADa.pdf#page=8), que identifica las Normas Subsidiarias de 1993. Son documentos y referencias, no un registro municipal actualizado de proyectos.
- La web municipal también enlaza el perfil del contratante. No se integra: es un servicio de contratación separado. El BOP general de Granada tampoco se integra como fuente completa; cuando un anuncio del ayuntamiento se publica allí y aparece en su tablón municipal, sí se captura desde el tablón.

## Captura viva

Lectura de solo consulta ejecutada con `municipio.anuncios_runner.update`, cargando este manifest y estableciendo `manifest._output_dir` en el directorio `evidence/` del lote.

- Fuente configurada: `https://cijuela.sedelectronica.es/board/` (Gestiona compartido).
- Páginas/solicitudes visitadas: 1 carga del tablón y 1 solicitud Wicket de «Mostrar más», que devolvió que el control ya no tenía más resultados. El lector informó `clicks: 1`, `truncated: false`; la lectura terminó completa.
- Registros: 20; todos quedaron con `clase: pendiente` para clasificación posterior. Se conservó el ID estable Gestiona, título, URL oficial `preview-document`, fecha de publicación, expediente, procedimiento, categoría y descripción del tablón.
- Categorías originales: Anuncios (8), Ordenanzas y reglamentos (10), Empleo Público (1), Presupuesto (1).
- Las 20 publicaciones muestran fecha de publicación. Rango observado: `2010-12-01` a `2026-12-04`. Ninguna muestra fecha de fin. Todas aportan expediente, procedimiento, categoría y descripción. El tablón enlaza a la vista oficial de cada documento; no expone enlaces de adjunto independientes en la fila.
- Sin cobertura parcial detectada en el tablón: se recorrió el botón de continuación y la respuesta final lo ocultó. No se halló un archivo separado. La lectura no incluye los flujos provinciales generales ni el servicio de contratación independiente, que están fuera del alcance municipal definido.
- Evidencia preservada: `evidence/board_initial.html` (respuesta íntegra del listado), `evidence/board_page_002.xml` (respuesta de fin de paginación), `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

## Decisiones de configuración

- `codigo_ine: '18048'`, provincia Granada y comunidad autónoma Andalucía.
- Anuncios habilitados con la URL oficial del tablón y lector Gestiona compartido.
- `proyectos.enabled: false`: el buscador SITUA regional es útil para consulta de planeamiento, pero no se verificó un feed municipal actual de proyectos que proporcione registros aptos para el flujo normal de proyectos. Las publicaciones urbanísticas oficiales individuales siguen formando parte del tablón sin filtrar.
- Licencias y calendario deshabilitados; `geocode.jitter_missing: false`.
