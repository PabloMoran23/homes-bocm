# Viso del Marqués — research and capture

## Official notice sources

- Municipal notice board: <https://visodelmarques.sedelectronica.es/board/>. The official [eSpublico site homepage](https://visodelmarques.sedelectronica.es/info.0) links to “Tablón de anuncios”; the board uses Gestiona and its “Mostrar más” Wicket control. The shared `municipio.gestiona_board.read_board` reader follows it. The capture includes every listed category without filtering.
- Individual documents are exposed at stable municipal preview URLs under `https://visodelmarques.sedelectronica.es/preview-document/{uuid}`.
- The site exposes a single current-notices board and a “Mostrar más” control; no separate public archive or additional municipal notice list was found. The homepage's “Archivo” entry is a subject in its general procedure catalogue, not a notice archive. The Diputación's eTablón and [Boletín Oficial de la Provincia de Ciudad Real](https://bop.dipucr.es/) are general provincial publication services, not dedicated Viso del Marqués mirrors. The independent [Plataforma de Contratación del Sector Público](https://contrataciondelestado.es/) is a separate procurement service. These are useful references but outside this municipal-board capture.

## Live capture

Run with the prescribed interpreter on 2026-12-06. The board returned **24 notices** across **3 page responses** (initial page plus 2 “Mostrar más” requests), `truncated=false` (complete). All 24 records document a publication date between `2026-03-30` and `2026-11-13`. Source categories are `Anuncios` (21), `Empleo Público` (2), and `Bandos` (1); procedures are `Procedimiento Genérico` (8), `Aprobación o Modificación de Ordenanza Fiscal Reguladora` (7), `Modificaciones Presupuestarias` (6), `Datos de la Vía Pública` (2), and `Cesiones de Bienes` (1). Evidence responses and runner output were preserved under the job `evidence/` directory. The first page included “Anuncio Bases Plan Empleo 2026 Diputación” (original category `Empleo Público`, procedure `Procedimiento Genérico`, expediente `1364/2026`, publication `2026-11-13`) and two municipal tax ordinance notices (category `Anuncios`, procedure `Aprobación o Modificación de Ordenanza Fiscal Reguladora`, expedientes `1199/2026` and `1200/2026`, publication `2026-11-12`). The reader exposed titles, source preview links, expediente, category, procedure, descriptions, and publication date for all records; no end dates were supplied. No dates were inferred.

The captured rows and source HTML/AJAX responses are in `evidence/anuncios.jsonl`, `evidence/anuncios_state.json`, and `evidence/source-page-*.html`.

## Planning and other coverage

The official [Castilla-La Mancha municipal planning instruments page](https://urbanismo.castillalamancha.es/planeamiento/planeamiento-municipal/instrumento-planeamiento-municipal) explains that its documentation reflects what is available in the regional deposit and may omit plans approved by municipalities or modifications not consolidated by them; it also notes Ciudad Real has no provincial subsidiary planning rules. The official [Sistema de Información Urbana](https://urbanismo.castillalamancha.es/planeamiento/sistema-de-informacion-urbana) offers a thematic map/visor, not a verifiable complete municipal publication feed. No reliable Viso del Marqués planning feed was verified, so `proyectos.enabled=false`. Licences and schedule are disabled. The regional pages remain useful references but do not support claiming a complete municipal project inventory.

## Tests

`python -m unittest municipio.test_viso_del_marques` covers preservation of an employment (non-urbanism) notice and following a second board page with duplicate removal.
