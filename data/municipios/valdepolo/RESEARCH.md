# Valdepolo source research

Research and live capture: 2026-12-06. The municipality is Valdepolo, León,
Castilla y León (INE 24180).

## Municipal notices

- Official current board: <https://aytovaldepolo.sedelectronica.es/board/>.
  This is the municipality's public Gestiona board. `municipio.gestiona_board`
  reads it without filters and follows its Wicket “Mostrar más” sequence. The
  live capture exposed 9 current notices. All 9 carried publication dates
  (2025-02-07 through 2026-11-27); 9 had source category `Anuncios`, and their
  source procedures were `Procedimiento Genérico` (6), `Colaboración y
  Delegación de la Gestión Recaudatoria` (2), and `Modificaciones
  Presupuestarias` (1). The source also supplied expediente and description.
- The official municipal page <https://www.aytovaldepolo.es/ayuntamiento/tablon-de-anuncios/>
  explicitly links the sede board and “Tablón Anuncios Web Municipal”. That
  second link opens the public archive at
  <https://www.aytovaldepolo.es/ayuntamiento/tablon-de-anuncios/indexOld.html>.
  The archive has five numbered pages (`?page=2` through `?page=5`) and 48
  distinct notices, dated 2014-03-31 through 2018-05-17. All 48 linked notice
  pages were fetched; their available descriptions and 44 exposed attachment
  link lists were retained. No keyword, subject, category, or date filtering
  was applied. A non-urbanism item such as “CALIFICACIONES BOLSA DE EMPLEO
  MUNICIPAL PARA PEONES DE MANTENIMIENTO 2018-2019” is included.
- The live union contained 57 globally unique records: 9 current board records
  and 48 archive records. The runner state is `complete: true`; no source page or
  linked archive detail failed. `clicks: 4` includes the four additional legacy
  archive pages because the adapter returns one combined BoardResult. The
  archive pages plus first page and the current board page were separately
  saved as HTML under the local `evidence/source_evidence/` folder; runner
  output is in `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.
  All captures remain pending classification.

## Planning inventory

- The municipality's official urban-planning page,
  <https://www.aytovaldepolo.es/ayuntamiento/normativa-municipal/urbanismo/>,
  links to the Junta de Castilla y León's public PLAU archive and its public
  information portal. The dedicated Valdepolo record list is available at
  <https://servicios.jcyl.es/PlanPublica/searchVPubDocMuniPlau.do?bInfoPublica=N&pager.sortname=fPublicacion&pager.sortindex=-3&provincia=24&municipio=180>.
- PLAU identifies the list as Valdepolo, INE 24180, and exposes six dated
  municipal planning records: publication dates from 2006-12-27 through
  2015-12-04, plus agreement dates where shown. The adapter writes these records
  to the normal projects output and leaves geometry unavailable. The live
  project capture produced 6 rows. PLAU is a document inventory; this capture
  does not claim to include draft planning activity absent from that register.
  Its index and record links are included in `evidence/proyectos.jsonl` and the
  saved source snapshot.

## Scope and gaps

- The municipal page also links to the independent State procurement profile.
  It is useful for procurement searches, but it is not the municipal notice
  board or a dedicated municipal notice archive, so it is outside this capture.
- The general BOP de León and BOCYL are useful official publication sources for
  notices and planning actions. They are general provincial/regional gazettes,
  not dedicated Valdepolo boards, and are outside the municipal notice capture.
  Valdepolo's own urban-planning page points users to PLAU for plan documents.
- No reliable public register of granted building or activity licences was
  verified; licencias remains disabled. No schedule feed was configured.
- Live capture succeeded with no known gaps: both municipal notice lists were
  accessible, all five archive pages and all 48 linked detail pages were read,
  and the current Gestiona board completed without truncation.
