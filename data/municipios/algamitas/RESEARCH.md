# Algámitas — INE 41008

## Fuentes oficiales y alcance

- Tablón municipal enlazado desde la web del Ayuntamiento: [eTablón del Ayuntamiento](https://sede.algamitas.es/tablon-1.0/do/entradaPublica?ine=41008).
- Réplica oficial dedicada alojada por INPRO / Diputación de Sevilla: [eTablón en portalag.dipusevilla.es](https://portalag.dipusevilla.es/tablon-1.0/do/entradaPublica?ine=41008). Ambas direcciones devolvieron HTTP 200 y el mismo conjunto actual de anuncios; se capturan las dos y se deduplican por referencia municipal.
- Fuente de planeamiento: [Plan Básico de Ordenación Municipal](https://algamitas.es/es/municipio/pbom/), página municipal con anexos y paginación de documentos. La página indica que el PBOM se redacta para actualizar el planeamiento general vigente.
- El PGOU vigente histórico también está disponible en el espejo técnico de Diputación: [documentos del PGOU de Algámitas](https://3web.dipusevilla.es/planeamiento/pgoualgamitas/08PG.html). No es un inventario de actuaciones actuales; el feed específico PBOM sí se conserva como `proyectos`.
- El sitio municipal también ofrece noticias y perfil del contratante como servicios distintos. No son tablones municipales; el BOP provincial general y servicios de contratación quedan fuera de esta captura.

La ficha del Ayuntamiento enlaza el tablón oficial. El espejo de Diputación es la misma aplicación de tablón identificada para INE 41008, no el BOP general. Se recogen todas las filas visibles sin filtros de categoría, texto o fecha.

## Captura de anuncios

Lectura local en **2026-12-06** mediante `municipio.anuncios_runner.update`, con `_output_dir` establecido en `evidence/`. La ejecución consultó la lista inicial de cada uno de los dos hosts (2 páginas solicitadas en total, 0 páginas siguientes), combinó la réplica con el tablón y deduplicó por identidad INE/referencia.

Resultado: **9 anuncios únicos, estado complete=true, truncated=false**. El original publica la referencia, categoría/asunto, extracto/título, origen, fecha y hora de publicación, caducidad, URL del documento y un código de publicación. La captura conserva las fechas explícitas en ISO, categoría y procedimiento/origen; no hay expediente separado, por lo que `expediente` conserva la referencia municipal. Los documentos se sirven como PDF en la URL de cada anuncio. Fechas de publicación observadas: **2025-12-23 a 2026-10-29**. Categorías originales: NOTICIAS ALCALDIA (3), Empleo (2), Bandos (1), Contratación (1), ACUERDOS PLENO (1), CONVOCATORIA PLENO (1). La muestra incluye categorías no urbanísticas como Bandos y Empleo.

La interfaz permite buscar por intervalo de fechas, pero no ofrece un índice de anuncios retirados ni archivo histórico visible. Una búsqueda del **2020-01-01 al 2024-12-31** devolvió el mensaje oficial de que no había elementos; el listado vigente continúa siendo solo las 9 filas actuales. No se afirma cobertura de anuncios ya caducados que el servicio no muestra. En la lectura del 06-12-2026 ambas réplicas coincidieron. Las URL de anuncios y permanentes son URLs absolutas HTTPS.

## Planeamiento / proyectos

La página PBOM ofrece memorias, cartografía, documentos complementarios y un enlace al tablón. El extractor recorrió **7 páginas públicas** enlazadas desde `Siguiente` y reunió **52 URL únicas de PDF** en un expediente de proyecto PBOM. La lista pública no proporciona fechas de publicación por documento ni metadatos de expediente; no se añadieron fechas ni geometrías. El registro queda `publication_ready: false` y `geometry_status: unavailable`.

**Cobertura parcial PBOM:** la página enlaza sucesivamente a páginas 2, 3, 4, 5, 6 y 7; desde la página 7 el contenido de documentos se repite aunque el enlace “Siguiente” avanza indefinidamente. El lector detiene el bucle por huella repetida y marca `coverage_truncated: true`. Se guardan los documentos únicos obtenidos antes del bucle. El PGOU en Diputación se ofrece como colección documental histórica, no como feed estructurado de obras/expedientes actuales. No se han verificado datos geográficos vinculables a una actuación.

No se ha verificado un registro público fiable de licencias municipales; `licencias.enabled: false`. `schedule.enabled: false` y `geocode.jitter_missing: false`.

## Evidencia y validación

La captura generada por el runner queda en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`; el inventario PBOM queda en `evidence/proyectos.jsonl`. El estado del tablón registra 9 filas completas. Pruebas deterministas: `python -m unittest municipio.test_algamitas` (3 pruebas, todas pasan), incluidos anuncio no urbanístico, fechas/categoría originales, deduplicación y recorrido de dos páginas.
