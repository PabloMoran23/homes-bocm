# San Vicente de la Sonsierra — INE 26142

## Official notices

- The current municipal website's **Trámites** page links its “Tablón de anuncios”
  directly to the municipal Gestiona seat: https://sanvicentedelasonsierra.sedelectronica.es/board/.
  The municipal link was verified on
  https://aytosanvicentedelasonsierra.larioja.org/es/ayuntamiento/tramites (HTTP 200).
- The board returned HTTP 200 on 2026-12-06. It identifies the listing as
  “Mostrando: Todos” and exposes six columns: document, expediente, procedure,
  category, description, and publication date. Its public view has a text search;
  the inspected response did not contain a “Mostrar más” pager or an archive link.
- The shared `municipio.gestiona_board.read_board` reader visited one listing page,
  followed 0 pagination calls, and returned 5 distinct live notices with
  `truncated=false`. Capture evidence is in `evidence/anuncios.jsonl` and
  `evidence/anuncios_state.json`. No subject, category, or date filtering was used.
- Publications were dated 2026-11-18 through 2026-12-04. All five exposed rows
  provided a title, expediente, procedure, category (`Anuncios`), description,
  publication date, and a public preview-document URL. No end dates or separate
  attachment URLs appeared in the listing. Examples across subjects include
  “CONSEJO REGULADOR” (2026-12-04), “Orden del Dia boletin” (2026-12-02), and
  “ANUNCIO BAJA PADRON” (2026-12-01), demonstrating that non-urbanism notices are
  retained. New rows remain `clase: pendiente` for the shared classification stage.
- The municipal website's old `/tablon1` path returned HTTP 404 when checked; the
  currently linked seat is the verifiable active board. The linked municipal
  contractor profile is https://sanvicentedelasonsierra.sedelectronica.es/contractor-profile-list
  (HTTP 200), but it is a separate procurement service, not another notice-board
  archive. The transparency portal is
  https://sanvicentedelasonsierra.sedelectronica.es/transparency/ (HTTP 200) and
  was not presented as a notice listing. The general Boletín Oficial de La Rioja
  is a provincial gazette, not a dedicated municipal board or municipal issue
  archive, so it is not part of this capture. These are useful reference links;
  their exclusion does not mean the municipal notice board is incomplete.

## Planning and licences

- Municipal **Normativa Urbanística** page:
  https://aytosanvicentedelasonsierra.larioja.org/es/ayuntamiento/normativa-municipal/normativa-urbanistica
  (HTTP 200). It identifies the Plan General Municipal and says the COTUR
  definitively approved it on 2007-12-21. It links the regional SIU at
  http://siu.larioja.org/mapa_municipio.php?cod_ine=142. These are a current-plan
  reference and regional mapping access, not a verified list/feed of municipal
  planning cases or projects. Therefore `proyectos.enabled=false`; no ordinary
  notice is promoted into the separate project output.
- No public register of granted licences was verified. Application forms or
  planning rules do not establish granted licences, so `licencias.enabled=false`.
  Scheduled ingestion remains disabled and missing-coordinate jitter is false.

## Capture and validation

- Live read-only capture used `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python`,
  `municipio.anuncios_runner.update`, and `manifest._output_dir` set to the local
  `evidence/` directory. Result: status `ok`, 5 rows, 0 clicks, not truncated.
- `python -m unittest municipio.test_san_vicente_de_la_sonsierra`: 2 tests passed.
  Tests cover an ordinary non-urbanism notice's metadata and deterministic source
  identity, plus pagination across two mocked Gestiona pages.

## Coverage boundary

The saved result is a complete read of all notices exposed on the active public
Gestiona listing at capture time. The site did not expose a historical archive in
the inspected public board response, so expired/archived notices are not claimed.
If the authority adds another public list or archive, it should be joined into the
capture with deduplication and any read failure recorded as truncation.
