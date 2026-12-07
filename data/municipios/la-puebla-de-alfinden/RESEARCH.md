# La Puebla de Alfindén — INE 50219

## Official publication sources

- [Sede electrónica: Tablón de anuncios](https://lapuebladealfinden.sedelectronica.es/board/) — official Gestiona board. The municipal homepage links directly to the seat and to this notice board. Its public list exposes title, publication date, expediente, procedure, category, description and the official document preview URL. The live page had no “Mostrar más” control, no separate archive link and no expired-notice listing; the shared Gestiona reader confirmed the one-page listing.
- [Municipal Bandos archive](https://lapuebladealfinden.es/bandos/) — the official municipal website describes it as the archive of all municipal bandos. It exposes 40 pages through its public archive control, with ten article cards per page where available. Each article provides a title, publication date, excerpt, article URL and original “Bandos” taxonomy/tags. Article detail pages were also read to collect linked municipal PDFs and seat documents.
- [Municipal homepage](https://lapuebladealfinden.es/) — confirms the seat, Tablón, and Bandos links. Bandos are presented as official notices and municipal communications.
- [Municipal Urbanismo page](https://lapuebladealfinden.es/areas-municipales/urbanismo/) — identifies the PGOU as the municipality's planning instrument and links the current documentation and point modifications. Used for the separate projects output, not mixed into announcements.
- [Ordenanzas y reglamentos](https://lapuebladealfinden.es/ordenanzas-y-reglamentos-municipales/) — the municipality links the complete current rules catalogue to the electronic seat. Individual rules announced on the board are included there with every other notice.

The two announcement sources are combined with stable source-specific IDs. One same-date mirror was identified by an exact title match inside the Bandos attachment filename; the Bandos article and PDF were merged into the corresponding Gestiona record while retaining both source URLs and the attachment. No subject, category or date filters are used. Categories and procedures are retained as published. A procedure is left absent when the source has none.

The general [Boletín Oficial de la Provincia de Zaragoza (BOPZ)](https://bop.dpz.es/) and the national procurement profile linked by the municipal site are separate services, not dedicated municipal boards, so their independent records are outside this capture. BOP references that the municipality itself places on its Tablón remain included as board notices.

## Live capture and evidence

Captured with `municipio.anuncios_runner.update` using `manifest._output_dir` set to the supplied `evidence/` directory. The shared Gestiona reader loaded the official board, and the municipal adapter traversed the Bandos archive and its article pages.

- Gestiona board: 1 page visited, 16 notices, 16 explicit publication dates from **2026-02-23** through **2026-12-04**. The source exposed categories `Anuncios` (13), `Ayudas y Subvenciones` (2) and `Ordenanzas y reglamentos` (1). Procedure was exposed for 16 records: `Padrón Fiscal` (6), `Selecciones de Personal y Provisiones de Puestos` (4), `Procedimiento Genérico` (3), `Concesión de Subvenciones` (2), and `Planificación y Ordenación de Personal` (1). Source document preview links are retained. The listing exposed no end dates.
- Bandos archive: 40 listing pages and 391 linked article detail pages visited; 391 article records before cross-source deduplication, all with explicit publication dates from **2018-09-25** through **2026-12-04**. The original category is `Bandos`; tags, descriptions and 173 attachment links across 153 articles were retained. No separate procedure field is published in the archive cards. The runner's `clicks: 40` counts archive listing pages; article-detail requests are also recorded by their URLs in the captured rows.
- Combined result: 407 source rows before cross-source deduplication; two mirrored publications merged, leaving 405 unique notices. All 405 have explicit ISO publication dates (348 distinct date values). The capture state reports `complete: false` because of the legacy archive gap below; recovered records remain in `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.
- Raw board and 40 archive-page snapshots, plus a URL/error index, are preserved under `evidence/source_pages/` and `evidence/source_pages.json`.

### Partial coverage

Search results on the municipality's former `mail.` site expose a historical [Edictos archive](https://mail.lapuebladealfinden.es/etiquetas/edictos), including an entry describing a 2018-05-22 publication on the electronic board. Direct public access fails TLS hostname validation (`CERTIFICATE_VERIFY_FAILED`: the certificate is not valid for `mail.lapuebladealfinden.es`). No certificate bypass or authentication was attempted. The current official seat and current municipal Bandos archive are verified alternatives for their exposed content, but they do not let us verify that the former Edictos archive has no older or distinct records. The adapter therefore sets `truncated: true` and the runner records `complete: false` rather than claiming full historical coverage.

## Planning and other outputs

The official Urbanismo page currently links five components of the consolidated PGOU and named modifications 1, 2, 3, 4 and 6. The adapter emits six records: one PGOU inventory record and one per linked modification, with official document links. These page entries have no approval/publication dates, expediente numbers or verified geometry; dates and coordinates remain null and `publication_ready` is false. This is a current-document inventory, not a claim that the list is a dated feed of every planning proceeding.

`licencias.enabled: false`: no reliable public register of granted licences was verified. `schedule.enabled: false`; `geocode.jitter_missing: false`.

## Validation

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_la_puebla_de_alfinden` — 4 tests passed. Tests cover no invented planning dates, a non-urbanism employment notice, shared Gestiona pagination, the municipal Bandos multi-page archive, and deduplication of a mirrored notice.
- Live local `anuncios_runner.update`: recovered notices and stored the state/evidence described above. The board and archive were publicly accessible read-only; the only blocked source is the legacy `mail.` archive documented above.
