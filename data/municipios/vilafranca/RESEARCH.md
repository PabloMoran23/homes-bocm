# Vilafranca / Villafranca del Cid — source review

## Notice-board coverage

Primary source: the municipal electronic seat's public Gestiona notice board:
<https://vilafranca.sedelectronica.es/board>. The official municipal website
<https://www.ajuntamentdevilafranca.es/> links to this seat. The seat home page
<https://vilafranca.sedelectronica.es/info.0> also exposes a “Tauler d'anuncis”
summary. These are the same municipal board, not separate feeds.

The public board page and its currently exposed list were read on 2026-12-06
through the shared `municipio.gestiona_board` reader. The live local capture
used `municipio.anuncios_runner.update` with `manifest._output_dir` set to
`evidence/`. Result: **6 notices, 1 board page, 0 “Mostrar más” clicks,
`truncated: false`, `complete: true`**. The first page exposed no further-page
control. The page has no public archive/history list or archive link, so this
capture covers the currently exposed active board; it makes no claim to recover
past expired exposures.

All six records retain the source UUID, stable Gestiona ID, official preview
URL, title, explicit publication date, expediente, original procedure,
original category, and description where provided. Captured publication dates
run from **2026-11-09 through 2026-11-30**:

| Fecha | Título | Expediente | Procedimiento | Categoría |
| --- | --- | --- | --- | --- |
| 2026-11-30 | Bases municipals regularització Escoletes Nadal i Pasqua | 624/2026 | Subvencions Sol·licitades a Una altra Administració | Anuncis |
| 2026-11-29 | Anuncio aprobación inicial modificación de créditos núm. 3_2026.02 | 751/2026 | Modificacions Pressupostàries | Pressupost |
| 2026-11-29 | Anuncio aprobación inicial presupuesto 2027 | 752/2026 | Elaboració i Aprovació del Pressupost | Pressupost |
| 2026-11-20 | Certificado Acuerdo del Pleno | 430/2021 | Procediment Genèric | Anuncis |
| 2026-11-19 | Anuncio bases premio anual Explorador Andrés | 735/2026 | Concessió de Subvencions | Ajudes i Subvencions |
| 2026-11-09 | E1332 INE: Nombre d'electors nacionals residents al municipi (inscrits en el cens electoral majors d'edat), octubre de 2026 | 24/2026 | Padró Municipal d'Habitants | Anuncis |

The municipal homepage also has a news section; no separate official notice
board or gazette was identified there. Its activity page
<https://www.ajuntamentdevilafranca.es/es/actividad-municipal/> archives
plenary minutes, not public notices. The official Castellón BOP
<https://bop.dipcas.es/PortalBOP/buscador/> is a general provincial gazette,
not a dedicated Vilafranca mirror; it is useful for BOP publications but is
outside this municipal-board capture. The seat identifies PLACSP as its
contracting profile; that separate procurement service is also outside scope.
No dedicated municipal board mirror/archive hosted by the Diputación was found.

Evidence from the required live local capture is in `evidence/anuncios.jsonl`
and `evidence/anuncios_state.json` (capture timestamp recorded in the state
file). No keyword, subject, category, or date filtering is applied. The shared
reader wrote all six records as pending classification.

## Planning and licences

The official municipal page for the municipal architect
<https://www.ajuntamentdevilafranca.es/arquitecte-municipal/> directs building
permit applications to the electronic seat but does not publish an active
planning-project inventory. The Ministry's municipal planning database
<https://cdn.mivau.gob.es/portal-web-mivau/urbanismo-suelo/planeamiento-urbanistico/Comunidad%20Valenciana.pdf>
identifies Vilafranca (INE 12129) with Normas Subsidiarias from 1992. The
Generalitat's public LOTUP planning listing
<https://desarrollo.vaersa.org/Planificacion/LOTUPList> includes a municipal
record approved 2024-03-18, but does not provide a reliable feed of active
municipal planning projects. It is a plan record, not a current works or
planning-case inventory. Accordingly `proyectos.enabled: false`; planning
publications that are notices remain covered by the separate municipal board
capture. No public register of granted building/activity licences was verified,
so `licencias.enabled: false`.

## Validation

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python
-m unittest municipio.test_vilafranca` passes. Tests exercise an employment
notice (outside urbanism) and a two-page “Mostrar más” board response through
the shared reader.
