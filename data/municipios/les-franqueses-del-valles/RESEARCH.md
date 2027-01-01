# Les Franqueses del Vallès — 08086

Verified live 2026-11-07: official municipal announcement of the approved planning
modification enabling enlargement of the municipal music school, old slaughterhouse.
Source: https://www.lesfranqueses.cat/actualitat/noticies/aprovada-la-modificacio-del-planejament-urbanistic-que-permetra-ampliar-lescola-municipal-de-musica.html
HTTP200, actual project title, approval narrative, scope streets and publication
date 2026-02-04. The unrelated HTML metadata date 2026-02-24 is not substituted.
No legal approval date is asserted: article publication is a different event.
Discovery starts at official /actualitat/noticies/ and scans up to 16 listing pages
with 0.15s delays and at most 20 matching details. Current matching project is on
page 12. There is no fixed announcement seed. Scope deliberately targets explicit
planning-modification announcements, not an exhaustive planning registry. No
matches raises a coverage-review error rather than silently returning success.

Urbanism department page and planning-service catalogue were inspected. They list
services and generic procedure types, not project records, and are excluded.
No linked machine-readable parcel/sector geometry is exposed in the article;
Escorxador/Serra/Ferreria streets describe the scope but are not a polygon. No town
hall coordinates, centroid or jitter is used. publication_ready false; schedule
and licence scraping disabled. A future registry/geometry integration remains work.
Validation output lives in task artifacts/les-franqueses-del-valles.

If www.lesfranqueses.cat does not complete TLS, times out or is unreachable, the
adapter reads the official RPUC `consulta/basica` register for INE 08086 and keeps
only instruments whose `municipi` is Les Franqueses del Vallès. Regional rows from
other towns in the same payload are dropped. HTTP errors and a news listing that
responds without matching projects still fail; they do not switch to RPUC. INE
08005 is L'Ametlla del Vallès, not this municipality.
