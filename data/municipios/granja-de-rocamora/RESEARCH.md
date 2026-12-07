# Granja de Rocamora (03074)

## Notice sources

- Official electronic notice board: <https://granjaderocamora.sedelectronica.es/board/>. This is the municipality's Gestiona board and is configured with the shared `municipio.gestiona_board` reader. The live read on 2026-12-06 returned 1 notice, 0 “Mostrar más” clicks, `truncated=false`.
- Municipal site board link: <https://www.granjaderocamora.es/el-ayuntamiento/edictos/> says it offers a municipal edict list but the page currently has no edict rows, documents, or embedded board. It was checked as a possible official mirror; the active publication list is the sede board above.
- Dedicated municipal website page “Edictos”: <https://www.granjaderocamora.es/el-ayuntamiento/edictos/>. Page contains only its introductory statement and standard site navigation. Its “Últimas noticias” and month archives are general WordPress news, not an exposed edict archive, so they are not treated as a second notice feed.
- Useful municipal links: <https://www.granjaderocamora.es/el-ayuntamiento/urbanismo/>, <https://www.granjaderocamora.es/el-ayuntamiento/contratacion/>, <https://granjaderocamora.sedelectronica.es/transparency/>, and <https://granjaderocamora.sedelectronica.es/contractor-profile-list>. The profile page links to an independent state procurement service, which is outside this municipal-board capture. General provincial gazette feeds are likewise outside scope.

## Capture observed

The one live notice is “ACUERDO JUNTA DE GOBIERNO 02122026”. The row provides publication date `2026-12-04`, category `Anuncios`, procedure `Contrataciones Patrimoniales`, expediente `1234/2026`, and the description “ANUNCIO INFORMACIÓN PÚBLICA Y CONVOCATORIA DE LICITACIÓN PARA EL OTORGAMIENTO DE LA CONCESIÓN DEMANIAL DE LA CANTINA DE LAS INSTALACIONES DEL POLIDEPORTIVO MUNICIPAL.” Its source document is <https://granjaderocamora.sedelectronica.es/preview-document/7bd9839a-3e03-4e85-b43b-4d7548755301>. Dates and metadata are retained only when explicitly supplied by the board. No gap was observed in the live listing; the board reader follows all exposed Gestiona pages and reports truncation on an incomplete traversal.

## Planning and other datasets

The municipal urbanism page <https://www.granjaderocamora.es/el-ayuntamiento/urbanismo/> states that the town's PGOU is from 1996 (refunded with 2009 boundary exchanges) and offers a compressed folder of historic documents. It refers users to the Generalitat Valenciana's planning register at <https://mediambient.gva.es/es/web/urbanismo/registro-autonomico-de-instrumentos-de-planeamiento-urbanistico>. These are useful planning records, but no current municipal feed of planning proceedings or notices was verified; therefore `proyectos.enabled` is false. No public municipal licence register was verified (`licencias.enabled: false`). `schedule.enabled` remains false and `geocode.jitter_missing` is false.

## Implementation and tests

`anuncios.enabled: true` uses the official board URL and shared Gestiona pagination. The adapter file supplies the project/licence interface required by the registry; the manifest disables both datasets. Parser tests check an employment notice without subject filtering and a three-page “Mostrar más” traversal with stable unique IDs.
