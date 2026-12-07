# Cistierna municipal sources

## Notice capture

The capture uses two official municipal notice lists and returns their deduplicated union:

1. The active Gestiona electronic notice board: <https://cistierna.sedelectronica.es/board/>. Its entry page exposed 18 notices across the initial result and one Wicket “Mostrar más” response. The shared Gestiona reader follows this session-bound pagination.
2. The municipal website's historical **Tablón de Edictos** archive: <https://www.cistierna.es/documentos/?tax%5Bwpdmcategory%5D=tablon-de-edictos>. It exposed 13 notices on one page, with no next-page link. Titles, category, displayed publication date and download URL are captured.

The live `municipio.anuncios_runner.update` capture was written to `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`. It returned `status=ok`, 31 unique notices, `clicks=2`, and `truncated=false`. All 31 had an explicit publication date: 18 board dates and 13 archive dates. The combined displayed-date span was 2018-10-26 through 2026-12-04. The active board supplied title, source preview URL, expediente, procedure, original category, description and publication date for all 18 rows; its preview-document URLs are retained as attachment links. The archive supplied title, download page, category and date for all 13 rows, plus direct download URLs when present. No source displayed end dates.

The board categories in this capture include Presupuesto (3), Anuncios (10), Empleo Público (1), Órganos de gobierno (1), and Ayudas y Subvenciones (3). The historical list carries the original category “Tablón de Edictos” (13). No subject filtering is applied. All new rows are left `pendiente` by the shared capture pipeline.

Coverage limits: the active board is the public set exposed at capture time. The old municipal archive has only its one presently exposed page; it shows 2018–2019 entries and does not establish a complete historical record for years not listed. No inaccessible page or failed request occurred during the capture. The general [Boletín Oficial de la Provincia de León](https://bop.dipuleon.es/) and independent procurement services are not municipal-board mirrors and are outside this capture. The municipal [Perfil del Contratante](https://www.cistierna.es/portal-de-transparencia/contratacion-municipal-y-licitaciones/) is a useful procurement link, not an additional notice board.

The Sede also links a broad [Portal de Transparencia](https://cistierna.sedelectronica.es/transparency) with Wicket-loaded topic folders and document libraries (including “EMPLEO PÚBLICO”). It is a general transparency document index, not a dedicated notice board/archive; the municipality's older web employment page currently returns 404. It is therefore not treated as another notice feed. Notices appearing on the official board are included without regard to subject.

## Planning output

The municipal [Urbanismo y obras públicas page](https://www.cistierna.es/areas-municipales/urbanismo-y-obras-publicas/) links to the official Junta de Castilla y León [Archivo de Planeamiento Urbanístico y Ordenación del Territorio (PLAU)](https://servicios.jcyl.es/PlanPublica/searchVPubDocMuniPlau.do?bInfoPublica=N&provincia=24&municipio=056), filtered for INE 24056. This is a reliable planning feed, so `proyectos.enabled=true`; the adapter writes this register to the normal projects output, separate from notices. The verified feed page exposed 15 Cistierna records on one page. The source reports publication and agreement dates where available; the live page included publication dates from 1993-12-23 through 2026-11-30, and agreement dates from 1993-11-16 through 2008-09-04, plus one row whose publication date is not shown. Linked PLAU document pages/files are retained. The official page also identifies a regional DOAS entry; it is retained as a planning-register record because it is part of the filtered official municipality result.

No public granted-licence register or municipal schedule source was verified; those features remain disabled. Missing-coordinate jitter is disabled.
