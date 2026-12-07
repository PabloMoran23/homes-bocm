# La Vilavella: notices and official sources

## Notice capture

- Official municipal notice board: <https://lavilavella.sedelectronica.es/board/> (Gestiona). The municipality's official seat landing page also exposes the “Tablón de anuncios”: <https://lavilavella.sedelectronica.es/info.0>.
- The board was read successfully on 2026-12-06 using the shared Gestiona reader. It exposed 6 rows, required 0 “Mostrar más” requests, and reported no continuation control; capture state is complete (`evidence/anuncios_state.json`). The six rows are preserved in `evidence/anuncios.jsonl` with stable Gestiona IDs and source preview-document URLs.
- Captured publication dates: 2026-12-02 (employment notice), 2026-11-30 (election records), 2026-11-19 (environmental license notice), 2026-11-19 (water ordinance), 2026-11-19 (telework regulation), and 2026-10-19 (auction/enajenación). Captured metadata includes title, expediente, procedure, original category, description, publication date, and preview URL. The board does not expose an end date or separate attachment links in its list rows.
- The board is an active-exposure list. No public archive or separate municipal issue archive was found in the official seat pages reviewed. BOP notices surfaced in the municipal board are included there; the general BOP Castellón feed and independent procurement services are not part of this municipality-specific capture.

## Planning and other coverage

- Regional planning references: VAERSA's official municipality detail page for code 12136 is <https://desarrollo.vaersa.org/Planificacion/DetallePlanesMunicipio/268>, and its LOTUP municipal list is <https://desarrollo.vaersa.org/Planificacion/LOTUPList>. Search indexing identifies a municipal planning record, but a direct read of the detail endpoint timed out during research, and this registry is a planning-status catalogue rather than a reliable feed of individual municipal projects/public notices. Therefore `proyectos.enabled` remains false; no project records are asserted.
- The municipality publishes legacy plan documents at <https://lavilavella.com/wp-content/uploads/2018/12/NORMAS_URBANISTICAS.pdf>. These do not constitute an active planning feed.
- Licences and schedule capture are disabled. The notice capture itself includes all categories exposed by the official board, including employment and non-urbanism notices.

## Validation and limitations

- `python -m unittest municipio.test_la_vilavella` passed (2 tests), including a non-urbanism notice and parsing entries from separate board pages. The live board currently has a single exposed page, so pagination was not exercised in the live capture.
- Live local capture result: `status=ok`, 6 rows, 0 pagination clicks, `truncated=false`. No access denial was observed. Coverage is limited to what the live official board exposes; no separate public archive was found.
