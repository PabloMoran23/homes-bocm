# Navalafuente municipal capture research

## Official announcement sources

- [Municipal notice board page](https://www.navalafuente.org/ciudadanos/tablon-municipal/) is the public-facing board landing page. It currently renders only the “Tablón municipal” heading. Its WordPress archive is exposed through the official [Tablón municipal category](https://www.navalafuente.org/category/tablon-municipal/) and REST API (`/wp-json/wp/v2/categories` and `/wp-json/wp/v2/posts`).
- The separate official [Bandos archive](https://www.navalafuente.org/bandos/) has its own “Bandos” category and REST archive. Both categories are collected without filtering their topics. WordPress posts are deduplicated by their stable post ID.
- The official [Publicaciones en Boletines Oficiales archive](https://www.navalafuente.org/tu-ayuntamiento/publicaciones-en-boletines-oficiales/) is a year-grouped list of municipal publication documents. Its exposed document links are captured individually; they are not replaced with the general BOCM feed.
- The [electronic office](https://sedenavalafuente.eadministracion.es/) links to its [active notice board](https://sedenavalafuente.eadministracion.es/PortalCiudadano/Tablon/wfrTablon.aspx). The ASP.NET session was opened through the public landing page. The board explicitly returned its grid empty (“Sin datos para mostrar”), so no active-seat records were available in this read.

The procurement profile points to the independent [Plataforma de Contratación del Sector Público](https://contrataciondelestado.es/), which is mentioned as a useful link but is outside this municipal-board capture. The general [Boletín Oficial de la Comunidad de Madrid](https://www.bocm.es/) is likewise a separate provincial gazette and is not polled as a general feed.

## Live capture

Capture ran on 2026-12-06 with public read-only HTTP requests using `municipio.anuncios_runner.update` and `manifest._output_dir` set to the job `evidence/` directory. The run returned `status=ok`, 53 records, `truncated=false`, and `complete=true`. Evidence is in `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

The reader visited both WordPress category archives (one REST post page each), their two rendered archive pages, the municipal bulletin archive page, and the electronic-office landing and board pages: seven content pages total, plus three WordPress category-discovery API calls. The category feeds yielded 7 Tablón municipal posts and 8 Bandos posts, with one post shared between them (14 unique post records). The bulletin archive yielded 39 linked municipal documents: 1 grouped under 2021, 24 under 2022, and 14 under 2023. The 2024 group exposed no individual document links. The electronic active board confirmed an empty list.

All 14 WordPress records have publication dates explicitly supplied by the source, from 2025-11-24 through 2026-07-06. The linked bulletin-archive documents expose year groupings but no individual publication dates; their `fecha_publicacion` values are therefore empty and the year is preserved separately as `anio_archivo`. Source titles, category names, URLs, descriptions, listed attachments, and explicit expediente strings are retained where available. There are no evidenced expiration dates. The shared runner marked every new record `clase: pendiente`.

The active board page and category/archive reads completed without pagination loops or failed pages. The category reader follows WordPress `X-WP-TotalPages` and detects repeated pages; tests exercise a two-page archive. A future notice that appears only on a different municipal channel not currently linked as a board/archive is outside the discovered-list coverage.

## Planning and other switches

The municipal [Urbanismo page](https://www.navalafuente.org/ciudadanos/tramites-personales/urbanismo/) exposes the “DOCUMENTO AVANCE PGOU APROBADO POR EL PLENO EL 20 DE SEPTIEMBRE DE 2023” folder. It is captured as one municipal planning project with no invented publication date, coordinates, or geometry. `proyectos.enabled` is true. Licenses and schedules are disabled, and missing-coordinate jitter is false.
