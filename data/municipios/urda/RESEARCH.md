# Urda: municipal notices and planning coverage

## Official notice sources

- Primary source: [Sede Electrónica de Urda, Tablón de anuncios](https://urda.sedelectronica.es/board/). The page is an EsPublico Gestiona `AdvertisementBoardListPanel`; the shared `municipio.gestiona_board.read_board` reader follows its “Mostrar más” Wicket action. The municipality homepage’s [“Bandos y Edictos. TABLÓN DE ANUNCIOS” link](https://www.urda.es/) points to this same board.
- The municipal homepage also displays selected current bando images and other municipal notices. I found no separate listing or archived issue collection there; its tablon link leads to the Gestiona board. These are individual homepage media/news elements, not another complete board feed.
- The [Boletín Oficial de la Provincia de Toledo](https://bop.diputoledo.es/) is a general provincial gazette, not a Urda-specific board/archive. It is not included in the capture. A useful example of an Urda notice also published in the BOP is [BOP Toledo document 1901/2026](https://bop.diputoledo.es/webEbop/DocGet?id=26041907%3B0&insert_number=1901&insert_year=2026).

## Live capture

On 2026-12-06, the public read-only request to `https://urda.sedelectronica.es/board/` succeeded. The shared reader visited the initial board and one “Mostrar más” page (`clicks: 1`), returned 17 unique notices, and reported `truncated: false` / `complete: true`. Capture output was preserved under `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

The 17 records cover all four original categories exposed in the board: Bandos (11), Anuncios (3), Empleo Público (2), and Urbanismo (1). All 17 displayed an explicit publication date; the observed range is 2025-01-14 through 2026-12-02. The board exposes the original document title, expediente, procedimiento, categoría, descripción, publication date, and an official `preview-document` URL per notice. It did not expose a separate end date in the captured rows. IDs are stable Gestiona IDs derived from the sede host and document UUID. No subject, category, or date filtering is applied.

The captured rows include non-urbanism material, for example [BANDO CAZA LA CALDERINA (2026-12-01)](https://urda.sedelectronica.es/preview-document/e4ab4366-5e9f-4438-8140-4d89723d93d4), [BANDO CORTE AGUA (2026-10-20)](https://urda.sedelectronica.es/preview-document/0e6e1e0b-645e-4606-b4e2-a9c3e2fa2b37), and [bolsa de trabajo de la Escuela Municipal de Música (2026-10-13)](https://urda.sedelectronica.es/preview-document/90af1d6e-939d-4dad-b5c8-06c8ee28fd83). These examples illustrate inclusion across categories; they are not selection rules.

## Other feeds and limits

- No reliable, distinct municipal planning-project feed was verified, so `proyectos.enabled` is false. Urbanism notices remain captured in the all-category board (one was present in the live snapshot); this does not represent a complete planning-instrument inventory.
- No public licence register was verified; `licencias.enabled` remains false.
- No dedicated Urda mirror hosted by the Diputación was found. The general BOP and independent procurement services are outside the municipal board capture.
- The board capture was complete according to the reader’s pagination signal. The board itself exposes currently listed notices; no historical archive endpoint was identified, so withdrawn/expired historical notices are not claimed as captured.
