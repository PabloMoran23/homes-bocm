# Feria, Badajoz

## Official notice sources

Captured the union of the following public, official municipal sources:

- [Municipal Tablón archive](https://feria.es/tablon.php?ini=0), maintained by the Ayuntamiento and hosted by Diputación de Badajoz. It exposes 33 populated pages of 10 notices each. The adapter visited offsets `ini=0` through `ini=320` and the empty `ini=330` page that confirms the end of the list, then visited all 330 notice detail pages at `https://feria.es/ver.php?pag=<id>`.
- [Municipal Atom Tablón feed](https://feria.es/atomtablon.php), linked from the municipality's RSS page. All 20 feed entries matched notices from the archive and were retained as alternate official source links; Atom `updated` timestamps were not treated as publication dates.
- [Feria's dedicated BOP listing](https://feria.es/bop.php). It displayed eight Feria BOP announcements without further pagination. All eight linked Diputación notice pages were read; one was the same notice as a Tablón entry and was merged. The remaining seven are distinct captures. The Diputación pages supply the publication date, BOP reference, municipal section/category and notice text.
- [Dedicated Gestiona notice board](https://feria.sedelectronica.es/board/). The shared Gestiona reader returned two current notices. Both matched Tablón archive records; their original categories, procedures, expedientes, descriptions and preview links are retained under `fuentes_alternativas`.

The capture contains **337 unique notices**: 330 from the Tablón, seven distinct Feria BOP items, and no additional unique records from the Atom or Gestiona views. The observed publication-date range is **2023-08-16 through 2026-12-03**. Dates are present on all 337 records. The municipal archive supplied descriptions on 15 records; the BOP detail pages supplied descriptions on seven distinct records. The original source supplied category and expediente metadata for the seven distinct BOP items, and category, procedure and expediente metadata for the two Gestiona mirrors. Four municipal archive records expose downloadable/attachment links; ten have other content links. No category, subject or date filters are used.

The BOP list is a municipal-specific mirror. The general BOP search and independent procurement service are not part of this capture. The municipal site links the [BOP page](https://feria.es/bop.php) and the [sede board](https://feria.sedelectronica.es/board/) for reference.

## Planning source

The official [SITEX instrument register](https://sitex.juntaex.es/SITEX/ptofiguras/ripu) contained 3,240 register rows when inspected, including four Feria entries. The adapter reads the Feria rows and each linked instrument detail page, producing four planning records: `NNSS.M-002`, `NNSS.M-003`, `NNSS.M-006`, and `NNSS.M-007`. The registered dates span 2005-06-24 to 2013-08-23; each record includes its official procedure history and source link. No coordinates or geometry are published in these records, so geometry remains unavailable and `publication_ready` is false. This feed covers the instruments exposed in the SITEX register; it is not a municipal license register.

## Coverage and configuration

- Live local capture: `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`; state reports 337 rows and `complete: true`. The local runner visited 34 archive listing pages (including the terminal empty page), 330 municipal notice details, one Atom feed, one BOP listing, eight BOP details and the one-page Gestiona board. No page failed, repeated, or hit the adapter's safety caps.
- Planning output: `evidence/proyectos.jsonl` contains the four SITEX instruments. No coordinates were inferred.
- New notices remain `pendiente` for subsequent shared-pipeline classification; source categories and procedures are preserved where present.
- `licencias.enabled: false`: no reliable complete public municipal license register was verified. `schedule.enabled: false`; `geocode.jitter_missing: false`.
