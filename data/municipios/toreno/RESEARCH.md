# Toreno municipal sources

Research and live capture completed 2026-12-06. The municipality is Toreno,
INE code `24169`, in León, Castilla y León.

## Public notices

Capture uses all three official municipal publication sources below. Their
records are unioned by stable source-specific IDs. No subject, category, or date
filters are applied.

1. **Current electronic notice board (Gestiona):**
   [https://toreno.sedelectronica.es/board/](https://toreno.sedelectronica.es/board/)
   Read with the shared `municipio.gestiona_board.read_board` reader. The live
   run visited the initial board page and found 8 notices, with no further
   “Mostrar más” page. Fields exposed include document UUID and preview URL,
   title, expediente, original procedure, original category, description, and
   explicit publication date. All 8 rows have those source links and are kept
   pending classification.

2. **Municipal notice archive:**
   [https://toreno.net/noticias/tablon-de-anuncios/](https://toreno.net/noticias/tablon-de-anuncios/)
   The site labels this “Sección con anuncios y edictos del Ayuntamiento de
   Toreno”. Both archive pages were visited:
   [page 1](https://toreno.net/noticias/tablon-de-anuncios/) and
   [page 2](https://toreno.net/noticias/tablon-de-anuncios/page/2/). They expose
   7 posts in total. The capture retains each post URL, source title, original
   category tags, full text and attachment links from its linked notice page,
   and the publication date shown on the archive page.
   Dates range from `2020-01-21` to `2023-01-24`.
   The separate [Tablón de anuncios page](https://toreno.net/tablon-de-anuncios/)
   is an empty page shell with no notice records; the linked archive above is
   the populated public list.

3. **Published municipal bandos:**
   [https://toreno.net/bandos/](https://toreno.net/bandos/)
   This official page exposes 3 bandos with PDF links. The capture retains each
   title, page URL, PDF attachment URL, and publication date where printed in
   its title (`2019-07-25` for two and `2021-07-21` for one).

The live run on 2026-12-06 visited 11 source pages total (one Gestiona page,
two notice archive pages, seven linked notice pages, and the bandos page). It
produced 18 deduplicated records: 8 from Gestiona, 7 from the archive, and 3
bandos. The dates explicitly
available in the captured sources range from `2019-07-25` through `2026-11-26`.
There were no failed pages, loops, or caps; `anuncios_state.json` reports
`complete: true`. The captured JSONL and state are preserved under the supplied
evidence directory at `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

The municipal site also has a [general news section](https://toreno.net/) and
an [old contractor profile](https://toreno.net/perfil-del-contratante/). They
are not additional notice-board archives. The contractor profile says that
procurement publications from 2018 onward moved to the independent national
procurement platform; that platform is outside this municipal board capture.
The general provincial [Boletín Oficial de León](https://bop.dipuleon.es/)
is likewise outside scope because it is not a dedicated Toreno board or issue
archive. The board remains complete for the official municipal board/archive
sources above without those separate feeds.

## Planning output

The official [Plan de Urbanismo page](https://toreno.net/normativa-municipal/)
is a verified planning inventory and links the approved-plan memory at
[https://toreno.net/wp-content/uploads/2020/12/0-MEMORIA-Toreno-AP-completa-sin-planos.pdf](https://toreno.net/wp-content/uploads/2020/12/0-MEMORIA-Toreno-AP-completa-sin-planos.pdf).
The page explicitly labels a BOCYL publication `08/11/2011`; the adapter emits
`2011-11-08` as the publication date. It does not infer a separate approval
date, project geometry, or coordinates. The normal project output is enabled
and distinct from notice capture. No reliable public register of granted
licences was verified, so licences and schedule are disabled and missing
coordinates are not jittered.

## Validation

Using `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python`:

- `python -m unittest municipio.test_toreno` — 6 tests passed, including a
  non-urbanism notice, multi-page reader/archive behavior, bando attachments,
  and explicit planning date parsing.
- Ran `municipio.anuncios_runner.update` with the manifest output directory
  set to the supplied `evidence/`; result was `status: ok`, 18 rows, 1 archive
  continuation, and `truncated: false`.
