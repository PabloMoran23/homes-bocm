# Limpias (39038): source review and capture

## Notice sources

- Official municipal e-office: <https://sedelimpias.simplificacloud.com/>. Its home page exposes **Tablón de anuncios** through the public “Tablón de edictos electrónico” link. The link opens ABSIS's public `dlglistadoanuncios.aspx` view on `simplicant01.simplificacloud.com`. The adapter follows that official link, preserves every row returned, and does not apply subject/date filters.
- A capture on 2026-12-06 visited the e-office landing page, the Tablón link and the listing page. The listing exposed 2 rows, both attributed to Alcaldía and of original type “Anuncio”:
  - “Aprobación definitiva del presupuesto general 2026.” — publication date `2026-01-26`.
  - “Aprobacion definitiva de la modificacion de la Ordenanza Fiscal número 2 reguladora del Impuesto sobre Bienes Inmuebles. Expediente 2025/596” — publication date `2026-01-08`.
- The public listing did not expose a distinct category, description or attachment in its row data; it did expose title, date, provenance, document type and the detail-document reference. Dates are normalized from the source's explicit date/time.
- **Partial coverage:** the listing has a “Búsqueda avanzada” control for historical searches. Its WebForms postback is separate from the current public listing and has not been enumerated, so captures are marked `truncated` and must not be treated as a complete board/archive union. No additional municipal notice board or dedicated municipal mirror was verified. The Gestiona hostname `https://limpias.sedelectronica.es/board/` was checked and returns “Sede Electrónica Indeterminada”; the linked ABSIS e-office is the working official alternative.
- The same e-office links “Perfil de contratante”; that is a separate procurement service, outside this municipal notice-board capture. General BOC and BOE feeds are also outside scope absent a dedicated Limpias board/archive. Useful references: <https://boc.cantabria.es/> and <https://boe.es/>.
- The municipal transparency portal is at <https://limpias.cumpletransparencia.es/>. It has thematic transparency pages rather than a second public notice board.

## Planning and other output

- Limpias's transparency portal identifies the 1989 Normas Subsidiarias as the current planning basis and links the official Government of Cantabria AUCAN planning archive: <https://www.territoriodecantabria.es/urbanismo/aucan>. The archive endpoint returned HTTP 403 in this read-only check, and no reliable, queryable Limpias planning feed was verified. Therefore `proyectos.enabled: false`; no planning projects are fabricated. The NNSS / map reference remains useful for manual review.
- Licences and schedule are disabled. Missing-coordinate jitter is disabled.

## Reproducible local capture

Using the prescribed interpreter, `python -m unittest municipio.test_limpias` passed (2 tests: a non-urbanism budget notice and a next-page link). `municipio.anuncios_runner.update` with `manifest._output_dir` set to `evidence/` captured 2 notices; state reports `complete: false` because the advanced-search archive remains unenumerated. The JSONL and state evidence are in the job's `evidence/` directory.
