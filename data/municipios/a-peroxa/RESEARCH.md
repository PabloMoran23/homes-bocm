# A Peroxa: notice and planning source research

## Official notice sources

- **Primary board:** [Sede Electrónica de A Peroxa — Tablón de anuncios](https://aperoxa.sedelectronica.es/board/). The live page identifies itself as the electronic seat's notice board and is served by Gestiona. The manifest enables notices and points the shared Gestiona reader at this canonical board URL. The board displayed all its records in one table and exposed no separate archive link, older-page control, or pagination button.
- **Municipal website page:** [Tablón anuncios](https://www.aperoxa.es/gl/concello/tablon-anuncios). This Drupal page contains two links: [Orzamento-2016](https://www.aperoxa.es/gl/orzamento/orzamento-2016) and [Indemnizacions](https://www.aperoxa.es/gl/organos-de-gobierno/indemnizacions). They are a legacy budget page and a governance information page, not another list of notices or an exposed notice archive. The page links to no other notice feed.
- The general [Boletín Oficial da Provincia de Ourense](https://bop.depourense.es/) is a separate provincial gazette, not a dedicated A Peroxa board or municipal issue archive. It is not merged into this capture. Likewise, separate procurement systems are outside the municipal notice-board scope.

The seat home/info link was not used as another source: the accessible board page itself is the authoritative listing. Other seat functions such as transparency, dossier, and public procurement are separate services, not notice-board archives.

## Live capture and evidence

Ran `municipio.anuncios_runner.update` with the loaded A Peroxa manifest and `manifest._output_dir` set to `evidence/` on 2026-12-06. It returned `status=ok`, 9 rows, 0 pagination clicks, and `truncated=false`. The evidence is preserved in `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`; all records are marked `clase: pendiente` by the shared pipeline.

Visited for the live source review:

1. `https://aperoxa.sedelectronica.es/board/` — 200 response; one board table with 9 rows. No further pages or archive were exposed. Since no continuation control appeared, the shared reader confirmed a complete current listing; the board does not claim that its current records are a historical ledger of every item ever published.
2. `https://www.aperoxa.es/gl/concello/tablon-anuncios` — 200 response; two links described above, no additional notice list.
3. `https://www.aperoxa.es/gl/concello/proxectos` — 200 response; this describes an equality plan, including work on a second Equality Plan, rather than land-use planning records.

The nine board records have stable Gestiona IDs derived from the source host and document UUID. All expose a document URL, title, expediente, procedure, original category, description, and publication date. Publication dates range from **2011-08-17** to **2026-12-01**; no end date was exposed. Four entries use the original category `Anuncios` and five use `Ordenanzas y reglamentos`. The procedure values are retained as published (`Acceso á Información Pública`, `Procedemento Xenérico`, and `Otros`). Dates are captured only where the board explicitly supplied them.

## Planning, licences, and schedule

No reliable public feed of municipal land-use plans or planning projects was found. The municipal page called “Proxectos” describes an equality plan, not planning approvals or development records; the general notice board is captured separately and is not treated as a planning feed. Therefore `proyectos.enabled` is `false`, with the coverage reason in the manifest. No public licence register was verified (`licencias.enabled: false`), and there is no verified schedule feed (`schedule.enabled: false`). Missing coordinates are not jittered.

## Coverage status

The live notice capture was **not blocked** and returned nine records with a complete read of the currently exposed board. The possible coverage gap is historical: the site offers no public archive beyond the records the board currently lists. The board and municipal site were accessible; there were no failed pages in the capture. The municipal website's two legacy information links and the provincial BOP are documented for reference, but not represented as notice-board omissions.
