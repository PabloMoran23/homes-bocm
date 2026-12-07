# Sierra de Fuentes — research and capture coverage

## Official announcement sources

- Municipal electronic notice board: https://sierradefuentes.sedelectronica.es/board/
- Municipal sede home, which links the board and lists recent posts: https://sierradefuentes.sedelectronica.es/info.0
- Official dedicated mirror: none found. The municipal sede states that legal notices are published in its own board; a general BOP de Cáceres issue is not included in this capture.
- Separate procurement platforms and general provincial gazette feeds are not part of this municipal board capture.
- The Bandomóvil channel is a municipal communication channel and links some posts back to the sede. It is not presented as an official notice-board archive, and was not merged as a second notice feed to avoid duplicating board items. Reference: https://www.bandomovil.com/sierradefuentes

## Reader and coverage

`anuncios.enabled: true` and `anuncios.board_url` point to the official Gestiona board. The shared `municipio.gestiona_board.read_board` reader follows the Wicket “Mostrar más” requests and gathers the unfiltered board listing. The board offered a paginated active listing; the live run visited the initial page and made two AJAX “Mostrar más” requests. The reader ended naturally with no further page, no repeated page, and no failed request; `truncated=false` and the state is `complete=true`. The board only exposes notices currently listed there; no separate public historical archive or archive selector was found, so this does not establish historical completeness for notices no longer displayed.

Live capture performed with `municipio.anuncios_runner.update` on 2026-12-06 UTC, with `manifest._output_dir` set to the workspace `evidence/` directory. Result: 22 unique rows, 2 pagination clicks, all 22 marked `clase: pendiente`. The evidence directory preserves the first-page HTML response, runner result, state, and JSONL rows.

Metadata present on captured records:

- Source: official absolute preview-document URL and stable Gestiona ID for every record.
- Title, source category and procedure: present on all 22.
- Publication date: explicit on all 22; range 2024-06-23 through 2026-12-04.
- File/expediente: present on 19 records; blank where the board did not expose one.
- Description: present on 22.
- Attachment links: Gestiona preview-document links are preserved; the active listing did not expose separate attachment URLs in its row data.
- Dates are preserved as ISO `YYYY-MM-DD`; no missing dates were inferred.

Source categories in this capture: Ayudas y Subvenciones (9), Órganos de gobierno (6), Anuncios (4), Empleo Público (2), and Ordenanzas y reglamentos (1). Source procedures include Subvenciones Solicitadas a Otra Administración (9), Convocatoria de El Pleno (6), Contrataciones (4), Derechos y Deberes Retributivos (1), Concesión de Subvenciones (1), and Servicios Públicos (1). These are source metadata only; classification remains pending.

Useful sample URLs from the live listing:

- Non-urbanism employment/administrative notice: https://sierradefuentes.sedelectronica.es/preview-document/4c64f695-3652-4cd1-8304-b54c8b829379
- Velatorio public viability announcement: https://sierradefuentes.sedelectronica.es/preview-document/18ad3855-256e-441f-9ba9-1130901b26a0

## Planning and other project feeds

SITEX, the Junta de Extremadura planning register, is a useful official reference and exposes individual Sierra de Fuentes planning records, for example https://sitex.juntaex.es/SITEX/planeamiento?ptofigura=40650. The reviewed public record is a specific planning instrument rather than a verified complete, enumerated municipal feed suitable for reliable ongoing capture. Therefore `proyectos.enabled: false`; no planning feed completeness is claimed. This does not affect the separate, complete read of the currently exposed municipal notice board. Licences and schedule are disabled; missing-coordinate jitter is disabled.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_sierra_de_fuentes` passes. Tests cover a non-urbanism notice and a two-page AJAX board read.
