# Alforja municipal sources

## Notice board

- Official authority page: [Alforja e-TAULER and digital seals](https://seu-e.cat/es/web/alforja/estructura-i-certificats-digitals). It identifies the Ajuntament d'Alforja's dedicated electronic notice board at `https://tauler.seu.cat/inici.do?idens=4300940003`.
- Board interface: [e-TAULER for Alforja](https://tauler.seu.cat/inici.do?idens=4300940003), served after redirect by AOC at `https://tauler.seu-e.cat/`.
- Capture uses the public e-TAULER API list (`/api/edictes`) and item detail/document endpoints, without authentication. It requests every zero-based page (25 records per page), which includes current notices and the board's `HISTORIC` archive; it does not filter categories or dates. The dedicated board has 178 notices over 8 pages at research time (26 `ACTIU`, 152 `HISTORIC`).
- Each notice retains its official detail URL, source ID, documented publication/withdrawal dates, description, original classification list, original status tags, procedure/category, references, and attachment links where exposed. Attachment API URLs can return short-lived public download URLs.
- BOP Tarragona and the Generalitat procurement profile are separate feeds, so they are not included. The board explicitly identifies the municipal profile-of-contractor separately. The BOP itself mentions this municipal notice board on some notices but is not a dedicated Alforja archive.

## Planning and other feeds

- The municipality exposes its POUM document at [POUM Alforja](https://www.alforja.cat/files/POUM_ALFORJA_CAT.pdf). The municipal transparency page points to Generalitat repositories for current urban planning: [Normativa d'urbanisme](https://seu-e.cat/ca/web/alforja/govern-obert-i-transparencia/accio-de-govern-i-normativa/urbanisme/normativa-d-urbanisme).
- The Generalitat describes RPUC as its official register of planning instruments and explains municipality-level search at [RPUC search and download guidance](https://territori.gencat.cat/ca/06_territori_i_urbanisme/urbanisme/registre_de_planejament_urbanistic_de_catalunya_intern/instruccions_per_a_la_consulta_i_descarrega_de_documents/). The POUM is verified, but no automated complete municipal planning-record feed was confirmed, so normal project capture is disabled. No geometry or approval date is inferred.
- Licences and schedule remain disabled. No complete public licence grant register or official execution schedule was verified. Missing coordinates are not jittered.

## Live capture record

Captured on 2026-12-06 using `municipio.anuncios_runner.update`, with the manifest output directory set to `evidence/`.

- List pages visited: 8 (25 records per page; 7 next-page transitions). Board-reported total: 178. Captured: 178 unique notices. State reports `complete: true`; no page or detail request failed.
- Original status tags: 26 `ACTIU`, 152 `HISTORIC`; both included.
- Publication dates documented on all 178 records: 2021-08-11 through 2026-11-27. Withdrawal/end dates documented on 157 records: 2021-08-15 through 2028-04-11. Dates without a source value remain empty.
- All 178 records expose source document UUIDs through the detail endpoint (330 document links total); 9 notices expose 12 additional attachments with public download URLs. Original classifications (including category and document procedure), descriptions, references, detail URLs, and attachment links are retained.
- Live capture succeeded and is complete. Evidence files: `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.
