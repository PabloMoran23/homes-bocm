# Vilanova de Segrià — INE 25251

## Official notice sources

- Municipal website, procedures and services: <https://www.vilanovasegria.cat/ajuntament/tramits>. It links the electronic seat, electronic notice board and contracting profile.
- Official municipal electronic seat: <https://vilanovasegria.eadministracio.cat/>. The homepage identifies the operator as esPublico Gestiona and links its single `Tauler d'anuncis` to <https://vilanovasegria.eadministracio.cat/board/>.
- The board is the authoritative municipal notice source configured in the manifest and read through `municipio.gestiona_board`. It presents the notice list and a type selector. No separate historical archive, archive link, or older-page control was exposed on the live board. Pagination through the Gestiona “Mostrar més” control is handled by the shared reader.
- Municipal transparency mirror: <https://seu-e.cat/ca/web/vilanovadesegria/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis>. The page is an information-directory entry; its live response contained no notice rows or separate feed. The electronic seat remains linked as the notice-board service.
- The Consell Comarcal del Segrià has a general county-wide Gestiona board at <https://ccsegria.eadministracio.cat/board/> and lists Vilanova de Segrià among municipalities. The county board homepage contains notices issued by the Consell Comarcal, not a dedicated Vilanova de Segrià board, so it is outside this municipal capture.

The municipal site also links the Generalitat de Catalunya public procurement profile at <https://contractaciopublica.gencat.cat/ecofin_pscp/AppJava/cap.pscp?reqCode=viewDetail&keyword=Vilanova+de+Segri%C3%A0&idCap=3041013&ambit=5&>. This is a separate procurement service, not part of the notice-board capture. The general Butlletí Oficial de la Província de Lleida is likewise not included; it is not a dedicated municipal issue archive.

## Live capture

Run on 2026-12-06 using public, read-only HTTP access. The pages checked were the municipal seat homepage (`/info.0`), the municipal board (`/board/`), the Seu-e transparency directory entry, and the Consell Comarcal seat homepage. All returned HTTP 200. The notice-board reader visited one list page and made zero pagination clicks; no failure, loop, cap, or partial page occurred. The response advertised no further pages. Capture evidence is in `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

The board returned one notice:

| Field | Source value |
| --- | --- |
| ID | `gestiona-9a0b54f12f43174e5be0` |
| Title | Anunci d'Exposició Pública Llista Definitiva de Candidats |
| URL | <https://vilanovasegria.eadministracio.cat/preview-document/b0af7867-efdd-44da-9f6b-427cfe87b37b> |
| Explicit publication date | 2025-02-03 |
| Expediente | 89/2025 |
| Procedure | Actuacions Judicials |
| Original category | Anuncis |
| Description | Exposició pública llista de candidats Jurat popular 2025-2026 |
| End date / attachments | Not exposed in the board row |

State reported `rows: 1`, `clicks: 0`, `complete: true`; classification remains `pendiente` for the shared pipeline. No dates were inferred from crawl time.

## Other municipal coverage

No reliable public municipal planning feed or project inventory was verified. The dedicated notice board is captured in full as exposed, including notices about any subject. Planning notices remain announcements and are not synthesized into project records. Therefore `proyectos.enabled` and `licencias.enabled` are false, `schedule.enabled` is false, and `geocode.jitter_missing` is false.

## Validation

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_vilanova_de_segria`: 2 tests passed.
- Live `municipio.anuncios_runner.update` with the loaded manifest's `_output_dir` set to this workspace's `evidence/`: `status: ok`, one captured notice, zero clicks, `truncated: false`.
- The tests verify a non-urbanism notice's dates and original metadata and exercise the shared reader with two pages.
