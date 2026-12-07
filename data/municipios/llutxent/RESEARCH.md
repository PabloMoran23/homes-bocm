# Llutxent (46150)

## Official announcement sources

- Primary feed: [Gestiona public notice board](https://llutxent.sedelectronica.es/board/).
  The shared `municipio.gestiona_board.read_board` reader is used without subject,
  category, or date filtering. On the verification run it returned 12 unique
  notices from the first page, with no `Mostrar més` pagination control and no
  exposed archive link. The accessible page is treated as the complete current
  board snapshot.
- [Electronic office home](https://llutxent.sedelectronica.es/info.0) exposes a
  “Tauler d'anuncis” section with recent items; these are a subset of the board,
  not a separate list. The board includes non-urbanism material such as budget,
  subsidy, personnel and jury notices.
- The electronic office links to the [municipal website](https://www.llutxent.es/).
  Its HTTPS home request timed out during research (connect timeout); official-site
  searches did not expose a distinct notices page. This means a separate list on
  that site could not be ruled out. No public archive was exposed by the accessible
  Gestiona board.
- [BOP de València](https://bop.dival.es/) and the [DOGV](https://dogv.gva.es/)
  are general gazettes, so they are not treated as dedicated Llutxent boards or
  issue archives. They can contain source copies of municipal notices, including
  planning notices; their general feeds are outside this municipal capture.
  Procurement-platform feeds are also outside scope.

## Planning and other feeds

`proyectos.enabled` is `false`: no reliable, accessible and continuously updated
municipal planning feed was confirmed. Official references worth consulting are
the [Generalitat Valenciana planning register](https://mediambient.gva.es/es/web/urbanismo/registro-autonomico-de-instrumentos-de-planeamiento-urbanistico)
and the [MIVAU municipal planning inventory](https://cdn.mivau.gob.es/portal-web-mivau/urbanismo-suelo/planeamiento-urbanistico/Comunidad%20Valenciana.pdf).
The former is a registry and the latter a reference inventory, rather than a
verified current municipal project feed. `licencias.enabled` and `schedule.enabled`
are false; no public granted-licence or municipal schedule feed was verified.

## Verification run

- Official board URL: `https://llutxent.sedelectronica.es/board/`
- Pages visited by shared reader: 1 initial page, 0 pagination requests.
- Notices: 12 unique records; no pagination cap or failed page.
- Explicit metadata parsed: stable Gestiona document UUIDs and official preview
  URLs; titles, expediente, procedure, source category and descriptions where
  shown. All 12 rows had an explicit publication date, from `2025-01-15` through
  `2026-12-02`; dates are left empty when the board does not state them. All rows
  carry the original category `Anuncis`; procedure values include budget approval
  (7 rows), competitive concurrence (2), municipal register (1), normative
  provisions (1) and elections (1).
- The first notice's preview page was also checked: it identifies an electronic
  PDF document and exposes “Descarregar una còpia”. The captured stable official
  URL is the preview page; its download URL is session-bound and is not stored as
  a durable attachment link.
- Source evidence and the local output/state snapshot are retained under the
  supplied `evidence/` directory.
- Coverage caveat: the municipal home was not reachable during research, and the
  exposed board provides no archive link. An undiscovered list or historical
  archive outside the electronic office cannot be confirmed from public access.
