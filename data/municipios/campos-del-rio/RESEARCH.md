# Campos del Río — fuentes y cobertura

## Tablón oficial

- Fuente principal: [Tablón de anuncios de la sede electrónica](https://camposdelrio.sedelectronica.es/board/), plataforma Gestiona de esPublico. La lista se lee completa con `municipio.gestiona_board.read_board`; el lector sigue «Mostrar más» mediante AJAX con sesión y no filtra por tema, categoría ni fecha.
- La web municipal enlaza el tablón desde su [página principal](https://camposdelrio.es/) y su mapa web lo identifica como «Tablón de anuncios». El acceso rotulado «Exposición pública» también enlaza a `/board/`, por lo que corresponde al mismo listado, no a otra fuente.
- La vista [Empleo Público](https://camposdelrio.sedelectronica.es/board/9753e838-f59b-11de-b600-00237da12c6a/) es un filtro del mismo tablón. Sus documentos forman parte de la lista general; se comprobó su contenido y no se sumó como fuente separada para evitar duplicados.
- No se encontró un archivo público de avisos retirados en el tablón. El lector devuelve la exposición vigente. No se consultaron como captura general ni el BORM regional ni el perfil independiente de contratación; son flujos separados.
- Páginas consultadas y preservadas: `evidence/board.html`, `evidence/board-page-1.html`, `evidence/board-page-2.xml`, y la vista de categoría `evidence/board-empleo-publico.html`. `evidence/pages-visited.txt` registra las dos peticiones de la lectura completa. La lectura en vivo también dejó `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

## Captura de 2026-12-06

- URL leída: `https://camposdelrio.sedelectronica.es/board/`.
- La primera respuesta mostró 10 documentos y el lector realizó 1 petición AJAX «Mostrar más» para confirmar que no quedaban más filas. Resultado: 10 avisos únicos, `truncated=false` (lectura completa de la lista actualmente expuesta).
- Categorías observadas: Empleo Público (7), Ordenanzas y reglamentos (1) y Anuncios (2); se conservó el catálogo publicado en cada fila. Los 10 registros muestran fecha de publicación, entre `2026-10-20` y `2026-12-04`; no aparece fecha de fin. Todas las filas aportan expediente, procedimiento, categoría y descripción, además de enlace de documento; se preservan esos valores originales.
- Se comprobó el filtro oficial [Empleo Público](https://camposdelrio.sedelectronica.es/board/9753e838-f59b-11de-b600-00237da12c6a/): 7 documentos y todos presentes en el listado general. En la web municipal, «Tablón de anuncios» y «Exposición pública» enlazan al tablero general, y «Empleo público» a este filtro.
- La prueba automatizada incluye un aviso no urbanístico («Bando municipal») y dos páginas Wicket simuladas para verificar la unión de filas. La captura real produjo avisos, no está bloqueada.

## Planeamiento y otros flujos

- [URBMurcia](https://urbmurcia.carm.es/urbmurcia/faces/pla/exptesPub.jsp) es el portal regional oficial de consulta de expedientes de planeamiento y resulta útil para investigación. La consulta abierta revisada presenta publicaciones regionales y una guía de estado con datos de Campos del Río, pero no se verificó una lista municipal completa, persistente y consultable como feed de proyectos; por eso `proyectos.enabled: false` y no se mezcla la gaceta general con los anuncios.
- La sede enlaza el [Perfil del contratante](https://contrataciondelestado.es/wps/portal/plataforma) fuera del tablón. Es servicio general independiente, por lo que se documenta como acceso útil pero no se captura como anuncio municipal.
- No se verificó un registro público fiable de licencias concedidas ni un horario de actividad para capturar. Por ello `licencias.enabled: false` y `schedule.enabled: false`; la geocodificación faltante no se aleatoriza.
