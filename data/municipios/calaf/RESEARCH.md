# Calaf: municipal notice and planning sources

## Municipal notices

- Primary source: [Calaf e-office notice board](https://calaf.eadministracio.cat/board/). The municipal website's **Anuncis / Edictes** link points to this board. It is an esPublico Gestiona board, so `anuncios.enabled: true` and the shared `municipio.gestiona_board.read_board` reader are configured.
- Official transparency mirror checked: [Tauler d'edictes i anuncis](https://seu-e.cat/ca/web/calaf/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis). Its published link points to the same e-office board; it does not expose a separate list or archive.
- Capture on 2026-12-05 UTC: HTTP 200; one board page loaded, 0 “show more” clicks, 6 notices returned, `truncated: false`. All six rows were retained. The official page exposed no further-page control and no archive/history link. No separate dedicated notice mirror or board archive was found in the municipal links checked.
- Explicit publication dates exposed: 2026-11-27 (2 notices), 2026-11-17, 2026-11-06, 2025-12-18, and 2025-01-27. No end dates were shown. Rows included title, expediente, procedure, category (`Anuncis`), description, and official preview-document URL. No notices were filtered by topic/date; titles include budget, fiscal ordinance, activity/course, and jury-list matters. The current public board page is preserved at `evidence/calaf-board-source.html`; normalized capture and state are in `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.
- The live page exposed only the currently listed six items. The board did not expose a public archive during this check, so older/withdrawn notices outside its listing cannot be verified from this capture. The two-page test fixture exercises the shared reader's Wicket pagination path, including a non-urbanism employment notice; it does not claim the live board currently has a second page.

Useful but separate sources: the [BOPB](https://bop.diba.cat/) is the general provincial gazette, and the municipal [perfil de contractant](https://www.calaf.cat/serveis-i-tramits) links procurement material. Neither was added to the municipal board capture: the BOPB is a general gazette, and procurement has a separate service. The [CIDO search](https://cido.diba.cat/) is also useful for cross-searching official publication sources, but no dedicated Calaf board archive was found there.

## Planning output

- The municipality's [Planejament urbanístic (POUM)](https://www.calaf.cat/ajuntament/plans-campanyes-i-programes/planejament-urbanistic-poum.html?lang=ca) page explicitly links to the Generalitat's RPUC lookup for INE `08031`. The [RPUC](https://territori.gencat.cat/ca/06_territori_i_urbanisme/urbanisme/registre_de_planejament_urbanistic_de_catalunya_intern/) is the official register of in-force Catalan urban planning instruments. This is a verified planning feed, so `proyectos.enabled: true` and the adapter emits the municipal RPUC query as a planning record.
- Live adapter capture: one current planning-reference record at `evidence/proyectos.jsonl`; it links the exact municipal RPUC query. The checked page does not state explicit approval/publication dates or provide geometry in the captured listing. Those values remain empty; `publication_ready` is false.
- Licences remain disabled because no public register of granted licences was verified. Schedule is disabled and missing-coordinate jitter is false.

## Validation

Run with the batch venv:

```text
/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_calaf -v
```

Both deterministic tests pass: the shared reader follows a mocked second page and retains the employment notice, and the planning parser accepts only the RPUC query scoped to Calaf.
