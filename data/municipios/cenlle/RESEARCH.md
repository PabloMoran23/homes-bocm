# Cenlle — INE 32025

Verificación y captura pública: 6 de diciembre de 2026.

## Tablón municipal

- [Taboleiro de anuncios de la sede electrónica](https://cenlle.sedelectronica.gal/board) — listado oficial esPublico. El filtro observado estaba en **Todos**; ofrece además categorías como Anuncios, Axudas e Subvencións, Bandos, Emprego Público, Ordenanzas e regulamentos, Órganos de goberno, Orzamento y Urbanismo. La captura no selecciona categorías.
- [Inicio de la sede](https://cenlle.sedelectronica.gal/info.0) — tablón resumido con el control «Máis publicacións». Una petición Wicket adicional entregó dos publicaciones más; se unieron al listado del tablón por ID y URL de documento.
- La ficha de cada documento, enlazada desde cada fila del tablón, aporta fecha de creación y un PDF oficial incrustado. Se conservaron las cinco URL PDF como `adjuntos` y la fecha como `fecha_documento` cuando estaba disponible.

Ejecución en vivo mediante `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`: **5 avisos**, 1 carga AJAX, 5 páginas de detalle; 8 peticiones HTTP en total contando el listado y el inicio. La unión del tablón y la página de inicio quedó en cinco IDs estables, sin duplicados. Estado `complete: true`, `truncated: false`. Evidencia local: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

En los cinco registros el tablón mostraba título, expediente, procedimiento, categoría, descripción y fecha de publicación; las fichas ofrecían fecha de creación y PDF. Las fechas de publicación fueron 2026-11-27, 2026-11-19, 2026-10-15 y 2026-08-06 (esta última en dos avisos). Fechas de creación de documentos: 2026-11-27, 2026-11-19, 2026-10-15, 2026-04-17 y 2026-08-05, respectivamente. Se preservó el texto de categoría/procedimiento tal como lo publicó la sede. Todas las capturas quedan como `pendiente` para clasificación posterior.

El tablón auditado no mostró un control de paginación ni un archivo público de anuncios expirados; la portada sí tiene el cargador «Máis publicacións», recorrido hasta ocultarse. Por tanto, esto captura todo el contenido que la sede expone en su tablón público en esta consulta, pero no afirma un histórico de avisos retirados. La opción «Arquivo» de la navegación pertenece al catálogo de trámites y no se presentó como un archivo del tablón. No se halló un espejo municipal dedicado en la Diputación de Ourense. El BOP general provincial y el perfil independiente de contratación quedan fuera de este alcance municipal; no se reportan como feeds omitidos.

## Planeamiento y otros portales

- [Servicio municipal de Urbanismo](https://cenlle.es/urbanismo/) — página explicativa de licencias, obras, planificación, disciplina y otros servicios; no ofrece un inventario verificable de planes, proyectos o expedientes de planeamiento. No se encontró un feed municipal de planeamiento fiable. `proyectos.enabled: false`.
- [Web oficial del Concello](https://cenlle.es/) — su sección de novas es una página de noticias generales, no otro tablón de anuncios. Se revisó como vía de descubrimiento, pero no se mezclaron noticias con publicaciones oficiales.
- [Perfil de contratante de la sede](https://cenlle.sedelectronica.gal/contractor-profile-list) — enlace oficial útil, pero servicio de contratación separado, fuera de la captura del tablón municipal.

Licencias y schedule desactivados. No se inventan coordenadas; `geocode.jitter_missing: false`. Comunidad autónoma: Galicia.

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_cenlle -v`: 2 pruebas correctas. Cubren un anuncio de empleo ajeno a urbanismo, metadatos/fechas, identidad estable, adjunto PDF y la paginación AJAX del feed de inicio con deduplicación.
