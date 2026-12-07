# San Andrés y Sauces — INE 38033

Investigación y captura: 7 de diciembre de 2026.

## Tablón municipal

Fuente oficial consultada: [Tablón de anuncios de la sede electrónica municipal](https://sanandresysauces.sedelectronica.es/board/). La sede identifica al Ayuntamiento y usa Gestiona. Se configuró el lector compartido (`anuncios.enabled: true`) y la URL oficial del tablón en `anuncios.board_url`. La portada municipal enlaza a su sede; la ficha inicial indexada de la sede también muestra anuncios recientes.

La sede carga los avisos con «Mostrar más» (Wicket/AJAX). La captura en vivo siguió dos llamadas de paginación desde la página `/board/` y terminó sin siguiente página. Resultado: **49 anuncios**, `clicks: 2`, `truncated: false`, `complete: true`. Se guardaron las tres respuestas HTTP consultadas, el registro de URLs visitadas, `anuncios.jsonl` y `anuncios_state.json` bajo `evidence/`. Los registros mantienen clase `pendiente` para clasificación posterior.

Los 49 registros cubren fechas de publicación documentadas entre **2012-06-29 y 2026-12-03**. Cada registro observado contiene título, expediente, procedimiento, categoría, descripción, fecha de publicación y enlace `preview-document` de la sede. Categorías originales: Ordenanzas y reglamentos (33), Anuncios (7), Órganos de gobierno (5), Empleo Público (3) y Urbanismo (1). Procedimientos originales incluyen Otros, convocatorias de Junta de Gobierno y Pleno, certificados/informes, selección de personal, cesiones de bienes, cierre presupuestario y actuaciones judiciales. No se asignaron fechas no presentes en el tablón.

La respuesta del tablón ofrece directamente filas antiguas junto con las recientes y no presenta una sección o enlace separado de archivo. No se encontró una réplica municipal oficial adicional que publique un listado independiente. La sede tiene un máximo de 60 clics en el lector compartido (aprox. 600 avisos); esta lectura llegó al final publicado tras dos clics. El boletín provincial general y la Plataforma de Contratación del Sector Público enlazada desde la sede son servicios separados y no se incorporan al tablero municipal. No se considera incompleta la captura por esos feeds ajenos.

## Planeamiento / proyectos

Feed oficial verificado: [Catálogo de planeamiento urbanístico de San Andrés y Sauces del Gobierno de Canarias](https://datos.canarias.es/catalogos/general/dataset/planeamiento-urbanistico-de-san-andres-y-sauces). El catálogo declara que el Gobierno de Canarias produce y mantiene la información y ofrece recursos HTML/ZIP junto con espejos de IDECanarias/GRAFCAN. Se deduplicaron formatos y espejos por título. La captura del inventario produjo **4 instrumentos**: PGO, Normas Subsidiarias y modificaciones puntuales 1 y 2. El PGO conserva las fechas de publicación indicadas en su título: BOC **2025-04-25** y BOP **2025-04-28**. Los demás recursos no aportaron fechas explícitas en el título del catálogo. La lista se guarda en `evidence/proyectos.jsonl`; no se infieren geometrías ni fases.

## Cobertura y límites

- Anuncios: captura pública de solo lectura completada; ningún filtro por asunto, categoría o fecha.
- Páginas visitadas para el tablón: página inicial y dos respuestas de paginación AJAX de la sede; `evidence/board-pages-visited.txt` registra las URL de la sesión y `evidence/board-page-01.html` a `board-page-03.html` conservan las respuestas.
- Planeamiento: cuatro instrumentos catalogados y enlaces a páginas de recurso públicas; no se descargaron masivamente ZIP/PDF ni se afirmó que el catálogo incluya expedientes urbanísticos en trámite.
- No se verificó un registro público de licencias concedidas; licencias desactivadas. Horarios desactivados y no se inventan coordenadas.
