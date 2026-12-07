# Minas de Riotinto — INE 21049

Research and live capture: 2026-12-07.

## Official notices

- Main official board: https://minasderiotinto.sedelectronica.es/board/ (HTTP 200,
  official municipal Gestiona sede). It is explicitly configured in the manifest
  and read using `municipio.gestiona_board`, preserving the source category,
  procedure, expediente, description, publication date, stable document ID and
  official preview-document URL.
- The homepage https://minasderiotinto.sedelectronica.es/info.0 also exposes
  recent board notices; it is a shortcut to the same `/board/` list, not a second
  source.
- The board displayed 36 unique notices in the live capture. The shared reader
  visited the first list page and made one “Mostrar más” Wicket request. It
  returned `truncated: false`. The observed dates range from 2010-09-23 to
  2026-12-02. All 36 rows expose title, official preview URL, publication date,
  expediente, category, description and procedure; none lists a separate end
  date. Captured categories are Anuncios (8), Ordenanzas y reglamentos (6),
  Presupuesto (1), Bandos (1), Urbanismo (19) and Órganos de gobierno (1). It
  includes non-urbanism records, such as the 2026-12-02 animal-welfare ordinance
  information notice, budget items and the general edict, as well as archived
  older entries and the NNSS planning documents.
- Municipal “Publicaciones oficiales” archive/search:
  https://www.aytoriotinto.es/es/ayuntamiento/publicaciones-oficiales/ (HTTP 200
  with certificate verification disabled because the host certificate chain
  could not be verified in the local Python environment). Its advertised types
  include bandos, norms, employment, ordinances, contract profile, plenary
  records, budgets and “Tablón de Anuncios”. The result region rendered no
  records; its category slugs (including `bandos-municipales/`, `normativas/`,
  `oferta-de-empleo/`, `ordenanzas/`, `perfil-del-contratante/`, `plenos/`,
  `presupuestos/` and `tablon-de-anuncios/`) returned HTTP 404 when checked.
  This page therefore did not expose a second accessible list to merge. The
  contract-profile category links to an independent procurement service and is
  outside the municipal notice capture unless it provides a dedicated board.
- General BOP Huelva and the general state procurement platform are separate
  gazette/procurement services, not dedicated municipal-board mirrors; they are
  not ingested here. Their links can be useful for discovery but do not indicate
  missing municipal-board rows.

## Planning and other coverage

- The official Junta de Andalucía SITUA/VITUA information page says its system
  covers current and in-process planning instruments, while the VITUA viewer
  provides municipal general-planning status and, for newer instruments,
  spatial data: https://www.juntadeandalucia.es/organismos/viviendajuventudyordenaciondelterritorio/areas/urbanismo/situa.html
- The official Junta register page describes the urban-planning register and
  links SITUA: https://www.juntadeandalucia.es/organismos/viviendajuventudyordenaciondelterritorio/areas/urbanismo/planeamiento/paginas/registro-instrumentos-urbanisticos.html
- The regional environmental-assessment resolutions site has a record for the
  archived assessment of the R-2 partial plan, but is a topic-limited resolutions
  feed, not a comprehensive municipal planning-project feed:
  https://www.juntadeandalucia.es/medioambiente/daepu/?page=72&size=20
- Sede board entries include “PGOU_Adaptación a LOUA (texto)”, “Texto Refundido
  NNSS Riotinto (texto)” and individual NNSS sheets, dated 2011-06-03 in the
  board. These are source publications and remain in anuncios capture. No
  separate reliable, complete planning-project feed with current proceedings
  was verified, so `proyectos.enabled` is false. No approved-project register or
  spatial coordinates are inferred from plan documents. Licences and schedule
  are disabled; missing-coordinate jitter is false.

## Validation and capture

- `python -m unittest municipio.test_minas_de_riotinto`: two tests pass. They
  check a non-urbanism employment notice and two-page pagination/deduplication.
- Live local capture performed with
  `municipio.anuncios_runner.update` and the manifest output directory set to
  this evidence directory. `anuncios.jsonl` and `anuncios_state.json` preserve
  the 36 captured records (36 unique IDs) and state (`complete: true`, one
  click, zero truncation).
- Capture does not authenticate, submit forms, download bulk documents, or
  write to any external service.
