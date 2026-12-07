# Benejúzar — INE 03024

Verified live on 2026-12-07 using anonymous, read-only HTTP requests. The notice
capture covers the official Gestiona board and the municipal site's dedicated
public archive of bandos and ordinances. No authentication or write operations
were used.

## Notice sources and capture

- [Official electronic notice board](https://benejuzar.sedelectronica.es/board/) —
  HTTP 200. One page visited; the page had no “Mostrar más” control. The shared
`municipio.gestiona_board.read_board` reader returned 5 notices, all with stable
Gestiona document IDs, absolute preview-document URLs, titles, expediente,
procedure, category, description, and publication date. All five dates were
explicitly shown by the board: 2026-12-04, 2026-12-03, 2026-11-20,
2026-11-10, and 2026-10-28. All five showed category `Anuncios`; procedures
included `Selecciones de Personal y Provisiones de Puestos`, `Cesiones de
Bienes`, `Procedimiento Genérico`, and `Subvenciones Solicitadas a Otra
Administración`.
- [Municipal “Bandos y ordenanzas” archive](https://benejuzar.es/administracion/bandos-y-ordenanzas/)
  — HTTP 200. One archive page visited; 58 linked PDF documents were collected
  with stable IDs based on their official document URLs. The page itself gives
  no publication dates, expediente numbers, categories per document, or
  procedures, so these fields are left empty. PDF links and titles are retained.
  The parser follows conventional WordPress next-page links and stops with
  `truncated=true` for a failed page, repeated page, or configured page cap;
  the live archive exposed no next page.
- The adapter unions both sources and deduplicates by stable record ID. The live
  `municipio.anuncios_runner.update` run wrote 63 rows to `evidence/anuncios.jsonl`
  and `evidence/anuncios_state.json`, with `complete: true`, `truncated: false`,
  and zero pagination requests. All rows are pending classification. The archive
  records retain `fuente_registro: archivo_municipal_bandos_ordenanzas`; the
  five board records retain their Gestiona source URL and document metadata.

The public board currently exposes only the five notices above. No separate
archive of expired Gestiona notices was exposed in the verified board page. The
municipal archive is specifically the published bandos and ordinances page; it
is not treated as an archive of every past notice. The general [Boletín Oficial
de la Provincia de Alicante](https://sede.diputacionalicante.es/consultas.bop/) and the
independent [Public Procurement Platform](https://contrataciondelestado.es/)
are useful separate sources but are outside this municipal capture; neither is
configured as a municipal board feed.

## Planning and other feeds

The municipal [Urbanismo page](https://benejuzar.es/urbanismo-2/) provides
documents for a Plan General Estructural, including the 2017 planning documents.
This is a static plan-document collection, not a verifiable feed of current
urban-planning projects or modifications. `proyectos.enabled` is therefore
false and no project records are synthesized from the plan PDFs. No public
granted-licence register was verified, so `licencias.enabled` is false.
`schedule.enabled` and `geocode.jitter_missing` are false.

## Validation

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_benejuzar`
  — 3 tests passed, including a non-urbanism employment notice and two-page
  archive pagination.
- Live `municipio.anuncios_runner.update` — `status: ok`, 63 rows, complete
  capture, 5 explicitly dated board records, and 58 archive records with no
  publication dates reported by the source.
