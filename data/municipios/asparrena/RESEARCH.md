# Asparrena: fuentes y captura

## Anuncios

Fuente principal y tablón dedicado municipal: [Tablón de Edictos de Asparrena (UdalEgoitza)](https://udalenegoitza.araba.eus/asparrena/web/tablonEdictos.do?opcion=0&entidad=ASPARRENA&idioma=1), servicio electrónico oficial alojado por la Diputación Foral de Álava. El sitio oficial del [Ayuntamiento](https://www.asparrena.eus/) enlaza a su portal ciudadano; el menú de este portal enlaza directamente al tablón. El lector ejecuta la búsqueda pública del propio formulario con filtros de fecha vacíos (la interfaz inicial propone por defecto un periodo móvil), para pedir el archivo que el portal expone. La respuesta recibida contiene los resultados como entradas `listaJS`; no presenta control de páginas siguiente ni control de archivo adicional. Se visitó una página de resultados. La prueba puntual de la URL pública con una consulta sin fechas devolvió la misma respuesta con 17 avisos; no se limita por tema ni categoría.

Captura local requerida mediante `municipio.anuncios_runner.update`: 17 avisos, `truncated=false`, estado completo. Fechas de publicación expresas: 17 registros, entre 2024-05-21 y 2026-12-01 (14 de 2024 y 3 de 2026). El portal también entrega fecha de retirada (cuando existe), departamento/procedencia y código de expediente. Los documentos se sirven desde la acción oficial `verDoc(idDoc)` del mismo formulario; la captura incluye enlaces absolutos a esa acción con su ID de documento y el nombre publicado. El portal devuelve publicaciones duplicadas en castellano y euskera como registros separados; se preservan ambos.

El [sitio municipal de noticias](https://www.asparrena.eus/berriak) publica noticias y bandos y puede servir como contexto, pero no se presenta como un tablón oficial separado. El [Perfil del contratante](https://www.asparrena.eus/suscribirse-al-perfil-del-contratante) es un canal de contratación separado; el BOP de Álava general también queda fuera del alcance del tablón municipal. La sede es la fuente municipal dedicada alojada por Diputación. No se halló un archivo histórico municipal separado del listado expuesto.

## Planeamiento / proyectos

La página municipal de [Urbanismo](https://www.asparrena.eus/servicios-municipales/urbanismo) identifica el PGOU de Asparrena y ofrece el [portal documental del PGOU](https://pgouasparrena.wordpress.com/) y descargas oficiales de textos, planos e informe de evaluación ambiental. Por eso se deja `proyectos.enabled: true`: es una fuente verificada del instrumento vigente, aunque este adaptador no convierte sus documentos en geometrías ni inventarios detallados. No se infieren fechas de los enlaces de descarga.

Licencias y schedule permanecen desactivados; geocodificación faltante no recibe jitter.
