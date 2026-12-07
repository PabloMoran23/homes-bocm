# Albinyana: recerca de fonts oficials

## Anuncis municipals

- Font principal: [Tauler d'anuncis de la seu electrònica](https://albinyana.eadministracio.cat/board/), plataforma esPublico Gestiona. S'ha usat el lector compartit `municipio.gestiona_board.read_board`; consulta el llistat públic complet amb la petició AJAX de «Mostrar més» i no aplica filtres temàtics ni de dates.
- Captura en viu del 2026-12-06: 2 pàgines (pàgina inicial i una pàgina de «Mostrar més»), 1 clic, 15 avisos únics, `truncated=false` i `complete=true`. La pàgina inicial exposava 10 files i la segona 5.
- Dels 15 avisos, 9 tenen la categoria original `Anuncis`, 4 `Edictes` i 2 `Pressupost`. Tots conserven títol, descripció, procediment i expedient; les 15 files tenen data de publicació, entre 2025-06-10 i 2026-12-01. La font no va exposar data de fi ni adjunts separats al llistat; els enllaços oficials de cada avís són les URL `preview-document`.
- Les tres targetes del [tauler a la pàgina inicial de la seu](https://albinyana.eadministracio.cat/info.0) coincideixen amb avisos de la llista. La consulta directa d'aquesta pàgina ha redirigit en bucle durant aquesta recerca; els tres avisos que s'hi mostren també són presents al tauler consultable. No s'ha trobat un enllaç a un arxiu històric específic del tauler. El registre retorna els anuncis exposats en aquell moment, no un arxiu complet de retirats.
- La pàgina descriptiva municipal a [seu-e.cat](https://seu-e.cat/ca/web/albinyana/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis) informa sobre el tauler i remet als edictes en tràmit; no exposa una segona llista d'avisos. No s'ha verificat cap rèplica dedicada addicional de la Diputació.
- Enllaços útils fora d'aquesta captura: [històric del perfil de contractant](https://albinyana.eadministracio.cat/) (servei de contractació separat) i [Butlletí Oficial de la Província de Tarragona](https://aplicacions.dipta.cat/bopt/) (butlletí provincial general). Cap dels dos s'ha tractat com a part del tauler municipal.

## Planejament i sortida de projectes

- La pàgina municipal de [planejament urbanístic](https://seu-e.cat/ca/web/albinyana/govern-obert-i-transparencia/accio-de-govern-i-normativa/urbanisme/planejament-urbanistic) enllaça explícitament a la consulta municipal del [Registre de planejament urbanístic de Catalunya (RPUC)](https://dtes.gencat.cat/rpucportal/AppJava/cercaExpedient.do?reqCode=cerca&municipiSel=43002) i al [visor del Mapa urbanístic de Catalunya](https://dtes.gencat.cat/muc-visor/AppJava/home.do?municipi=43002&set-locale=ca). El RPUC exposa un inventari consultable i documents oficials, per tant s'ha habilitat la sortida normal de projectes.
- Consulta en viu del RPUC: 14 resultats relacionats amb el municipi/àmbit de cerca; 7 registres tenen municipi exacte `Albinyana` i s'inclouen, els altres 7 són expedients territorials o d'altres municipis i s'exclouen. S'han consultat el detall i els documents de cadascun dels 7 registres. La sortida `evidence/proyectos.jsonl` té 7 expedients i 402 enllaços de documents RPUC.
- Sis dels set registres tenen data de publicació (rang 1990-09-12 a 2026-01-23); sis tenen data d'aprovació (rang 1990-08-02 a 2025-12-24). Un registre de 2006 no té cap de les dues dates a la font; s'han deixat buides. El RPUC no proporciona geometria validada a través d'aquesta captura: `publication_ready=false`.

## Estat i límits

- La captura d'anuncis real ha retornat avisos; no hi ha bloqueig d'accés al tauler principal.
- No s'ha consultat el BOPT ni el perfil de contractant com a feed de la captura d'anuncis. Són serveis separats, no rèpliques del tauler municipal.
- La captura d'anuncis conserva les files exposades actualment; no s'ha localitzat un arxiu públic de notificacions retirades. Això limita l'històric, però no hi ha cap pàgina d'arxiu oficial exposada omesa per aquesta adaptació.
- Sense registre públic verificat de llicències concedides; llicències desactivades. Geocodificació i horaris desactivats.
