# Hornachos: fuentes oficiales y cobertura

## Anuncios

- Fuente principal: [Tablón municipal](https://hornachos.es/tablon.php). Es un tablón municipal propio, no Gestiona. Sus páginas numeradas usan `?ini=N`; el adaptador sigue los enlaces de página y recoge las fichas `ver.php?pag=...` sin filtrar por materia. Se incluyen las publicaciones de empleo, ocio, contratación, subvenciones, avisos y urbanismo.
- Espejo oficial comprobado: [Tablón Virtual de la Sede Electrónica](https://sede.hornachos.es/portal/noEstatica.do?opc_id=268&ent_id=149&idioma=1), enlazado desde la [página de la entidad](https://sede.hornachos.es/portal/entidades.do?ent_id=149&idioma=1). La respuesta pública indica “No se han encontrado expedientes” y “No se han encontrado documentos”; por tanto no aporta filas al tablón municipal capturado. La sede respondió HTTP 200, aunque su certificado no valida en el entorno de captura.
- Fuentes ajenas al alcance: el BOP de Badajoz general y su tablón de empleo ofrecen anuncios relacionados con Hornachos, pero no son un espejo dedicado del tablón municipal. Se dejan fuera, igual que la plataforma provincial general de contratación.

## Captura reproducible

El 2026-12-05 se ejecutó `municipio.anuncios_runner.update` con `manifest._output_dir = evidence/`. Resultado: 35 avisos con 35 IDs estables; cinco páginas del listado visitadas (`ini=0, 10, 20, 30, 40`), con 10, 10, 10, 5 y 0 fichas respectivamente. El rango de fechas explícitas de publicación es 2025-07-17 a 2026-09-25. En 11 fichas se pudo leer también la página de detalle y extraer descripción/documento adjunto.

La captura queda `truncated=true` / `complete=false`: 24 de las páginas de detalle fallaron o devolvieron una página no interpretable en la consulta pública, aunque sus títulos, fechas e identificadores estaban presentes en el listado. Esas fichas permanecen incluidas; no se inventan detalles ni fechas. El archivo de captura y estado está en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

## Planeamiento y otros feeds

El portal municipal ofrece una sección [Urbanismo](https://hornachos.es/plantilla.php?enlace=urbanismo.php) como información municipal, pero no se verificó un inventario oficial y fiable de expedientes de planeamiento que pueda sincronizarse como feed de proyectos. Por ello `proyectos.enabled=false`. Los avisos de urbanismo publicados en el tablón sí se capturan junto con todas las demás materias. No se halló un registro público fiable de licencias, así que `licencias.enabled=false`; la agenda municipal también queda desactivada.
