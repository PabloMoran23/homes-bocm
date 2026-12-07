# Castellnou de Bages: source research

Research and live capture completed 2026-12-06. Public, read-only HTTP access
was used. The adapter does not filter announcements by subject, source
classification, or date.

## Municipal notices

The municipal [Anuncis / Edictes page](https://www.castellnoudebages.cat/ajuntament/anuncis-edictes)
describes AOC e-Tauler as the official electronic edict board and links to the
entity-specific board. Its public link is
https://tauler.seu.cat/inici.do?idens=806200000, which currently redirects to
https://tauler.seu-e.cat/inici?idEns=806200000.
No separate municipal gazette or municipal issue archive was identified; the
municipality directs official edicts to this e-Tauler board.

The e-Tauler SPA exposes its complete listing through
https://tauler.seu-e.cat/api/edictes?ens=806200000&locale=ca&page=0 and the RSS
feed at https://tauler.seu-e.cat/api/rss?ens=806200000&locale=ca&page=1. The
adapter read API pages 0 through 36 (37 listing pages; this API is zero-based)
and the one-page RSS listing, then deduplicates by edict ID. It follows each
record's public detail endpoint for source classifications, document links,
and any additional explicit metadata. The RSS list adds current records that
are not all present in the archive index's first numbered page.

The electronic office separately exposes its public esPublico Gestiona board
at https://castellnoudebages.eadministracio.cat/board/. The shared
`municipio.gestiona_board.read_board` reader reached the public board and
confirmed the empty-table state: 0 rows and 0 “Mostrar més” requests. The
municipal site directs citizens to e-Tauler; no Gestiona archive control was
exposed on this page.

Live `municipio.anuncios_runner.update` output is preserved under `evidence/`:

- 363 unique e-Tauler records; all 363 were written with `clase: pendiente`.
- 18 records carry the original `ACTIU` tag and 345 carry `HISTORIC`.
- `fecha_publicacion` is explicit on 363 records (range 2018-11-06 to
  2026-12-02); `fecha_fin` is explicit on 347.
- Description is present on 363, original category mapping on 340, original
  document/procedure classification on 352, and attachment/detail links on
  363. The feed exposes no expediente value on these records.
- Capture state reports `complete: true`; all listed API pages and the RSS
  listing were read. No capture gap was observed. The Gestiona board was also
  read completely and confirmed empty.

The rows preserve the complete original `classificacions` array, with its
Matèries category and Tipus de documents classification mapped to
`categoria` and `procedimiento` when present. Attachment URLs point to the
official e-Tauler document-info endpoint; it returns a short-lived public
download URL when opened.

## Planning and other useful official sources

The municipal [Urbanisme page](https://www.castellnoudebages.cat/ajuntament/normativa/urbanisme)
says current planning instruments are available through the Generalitat's
[RPUC municipal search](https://dtes.gencat.cat/rpucportal/AppJava/cercaExpedient.do?reqCode=cerca&municipiSel=08062)
and links to the [municipal urban map](http://dtes.gencat.cat/muc-visor/AppJava/home.do?municipi=08062&set-locale=ca).
The public RPUC JSON listing at
https://planejamenturbanisme.territori.gencat.cat/RPUC-portal/rest/consulta/basica?municipi=08062&idioma=ca&firstRecord=0&rpp=100&sortDirection=desc
returned 16 search results, including 10 Castellnou de Bages records. The
adapter reads their public detail records and document links. These comprise
the POUM, amendments, a special plan, and a planning agreement; explicit
publication dates range from 2010-07-28 to 2025-02-19. They are kept in the
normal project output, separate from announcements. The public records provide
documents but no verified downloadable project geometry, so
`publication_ready` is false.

Other useful official listings are the [BOPB](https://bop.diba.cat/) and the
[Castellnou de Bages contractor profile](https://contractaciopublica.cat/ca/perfils-contractant/detall/2759200?categoria=0).
The BOPB is a general provincial gazette and the contractor profile is a
separate procurement service; neither is a dedicated municipal board or
e-Tauler archive, so neither is part of this notice capture.

No public register of granted licences was verified. The manifest therefore
keeps `licencias.enabled: false`, `schedule.enabled: false`, and
`geocode.jitter_missing: false`.
