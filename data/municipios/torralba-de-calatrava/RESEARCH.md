# Torralba de Calatrava: source research

## Municipal notices

The adapter captures the council's public notice archive and its dedicated municipal mirror on the Diputación de Ciudad Real eTablon. The capture is an unfiltered union; new rows remain `pendiente` for the shared classification pipeline.

- [Municipal Tablón de anuncios](https://www.torralbadecalatrava.es/ayuntamiento/tabl%C3%B3n-de-anuncios): Joomla archive with 12 pages (10 rows per page). The live run visited the first page and every offset from `start=10` through `start=110`, 12 pages total. It yielded 111 records, all with a publication date. Captured publication dates range from `2016-03-08` through `2025-10-22`. Archive page HTML is preserved as `evidence/municipal-archive-page-1.html` through `evidence/municipal-archive-page-12.html`.
- [Dedicated municipal Tablón de Edictos, entity 046](https://etablon.dipucr.es:4443/eTablon/tablon.jsf?entidad=046): linked from the [official Torralba sede landing page](https://torralbadecalatrava.dipucr.es/). The live run returned 3 records. Each exposes title, description, origin, original category, validity dates and an official PDF attachment. Published dates are `2025-01-24`, `2026-11-19` and `2026-12-03`; end dates are `2027-01-24`, `2026-12-19` and `2026-12-10`. PDFs resolve under the official Diputación document repository at `https://sedescr.dipucr.es/contenido/general/etablon/repositorio/046/`. The captured board and historical-action response are preserved in `evidence/dipucr-etablon.html` and `evidence/dipucr-etablon-history-response.html`.

The eTablon page exposes a “Ver Histórico” action. Its public JSF form was submitted in the same read-only session, but the response exposed no records beyond the 3 currently listed. This is recorded as a coverage gap; the live capture has `truncated: true` and `complete: false`. The municipal website archive itself completed all 12 pages without an access error. The live union contained 114 unique IDs: 111 municipal website rows and 3 eTablon rows.

The legacy [Gestiona sede URL](https://torralbadecalatrava.sedelectronica.es/info.0), referenced by municipal documents and linked from the Diputación page, currently returns “Sede Electrónica Inactiva”. The response is preserved as `evidence/legacy-sede-inactive.html`. The Diputación-hosted dedicated board is the verifiable active alternative. The eTablon HTTPS endpoint presented a certificate-validation error in the local client; the link came directly from the official municipal landing page and the public read-only capture succeeded with certificate verification disabled. The source response is preserved as evidence.

### Capture details

- Live command: `municipio.anuncios_runner.update` with `manifest._output_dir = evidence/`.
- Result: `status=ok`, 114 rows, 14 requests (12 municipal archive pages, current eTablon page, and one historical-action request), `truncated=true` because the historical view yielded no additional rows.
- Every captured row has an explicit publication date. Only the 3 eTablon records have explicit validity end dates. No dates were inferred. eTablon preserves its published categories and origin values; the municipal archive does not publish category/procedure fields in its list. IDs are prefixed by source and based on a document identifier or canonical notice URL.
- `evidence/anuncios.jsonl`, `evidence/anuncios_state.json`, `evidence/capture-log.json` and the fetched source HTML preserve the live result and evidence.

Useful official links: [municipal notice archive](https://www.torralbadecalatrava.es/ayuntamiento/tabl%C3%B3n-de-anuncios), [municipal Diputación sede](https://torralbadecalatrava.dipucr.es/), [dedicated eTablon](https://etablon.dipucr.es:4443/eTablon/tablon.jsf?entidad=046), [municipal regulations](https://www.torralbadecalatrava.es/ayuntamiento/normativa-municipal), [municipal hiring notices](https://www.torralbadecalatrava.es/%C3%A1reas-y-servicios/empleo/empleo-p%C3%BAblico), and [municipal Perfil del Contratante](https://www.torralbadecalatrava.es/ayuntamiento/perfil-del-contratante). The general provincial gazette and independent state procurement service are separate feeds, not dedicated municipal notice boards, and are outside this capture.

## Planning, licences and schedules

No reliable municipal planning/project feed was verified. The site has a regulations catalogue, but that is not a planning-project register. Accordingly, `proyectos.enabled=false`, `licencias.enabled=false` and `schedule.enabled=false`; missing geocodes are not jittered. The municipal planning catalogue and the Diputación board remain useful discovery sources for future research, but this adapter does not invent a planning feed from general notices.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_torralba_de_calatrava` passes. Tests cover a non-urbanism employment notice, original category and documented dates, municipal archive pagination, and exposed archive page count.
