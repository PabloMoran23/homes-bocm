# Calanda: research and capture coverage

## Official notices

- Primary feed: [Calanda electronic notice board](https://calanda.sedelectronica.es/board/), hosted by the municipality's official Gestiona electronic office ([home](https://calanda.sedelectronica.es/)). The board is the municipal publication list and is captured with `municipio.gestiona_board.read_board`; no subject, category, or date filters are applied.
- The live board response exposed one list page and no “Mostrar más” control or archive link. The board does not expose a public archive in the response reviewed. A separate official `info.0` endpoint redirected in a loop when checked; it did not provide an alternative notices list. The board itself was publicly readable.
- The general [Boletín Oficial de la Provincia de Teruel](https://236ws.dpteruel.es/) is a separate provincial gazette, not a Calanda-dedicated mirror, so it is outside this municipal capture. Independent procurement services are also outside scope. The municipal board includes municipal publications across categories, including employment and rules.

## Live capture

- Captured on `2026-12-07` using `municipio.anuncios_runner.update` with the manifest output directory set to `evidence/`.
- Feed: `https://calanda.sedelectronica.es/board/`; pages visited: 1; pagination clicks: 0; notices: 3; `truncated: false`; state: `complete: true`.
- Captured categories: 2 `Anuncios`, 1 `Empleo Público`. All 3 retain their published title, category, procedure, description, expediente, document preview URL, and explicit publication date. Attachments are linked through each official document preview URL; the board list provides no separate attachment links.
- Source dates: 2 notices dated `2026-11-04` (expedientes `1409/2026` and `1420/2026`) and 1 dated `2025-08-26` (expediente `323/2024`). The first two are plenary agreement certificates concerning local ordinances; the third is an employment-pool notice. No end dates were present.
- Evidence: `evidence/calanda-board.html` is the public board response snapshot; `evidence/anuncios.jsonl` and `evidence/anuncios_state.json` are the runner output. The current public board is captured completely; historical withdrawn notices are not available through an exposed archive.

## Planning and other feeds

- No reliable public municipal planning/project feed was verified, so `proyectos.enabled` is `false`. The official notice board may contain individual planning notices, and they remain included in the unfiltered notice capture; this does not establish a structured planning inventory.
- `licencias.enabled` and `schedule.enabled` are `false`; no reliable public source for those feeds was verified. `geocode.jitter_missing` is `false`.

## Verification

- `python -m unittest municipio.test_calanda` passed 3 tests, including a non-urbanism employment notice and two-page reader pagination with notices from multiple categories.
