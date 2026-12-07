# Alcarràs: fonts verificades

## Tauler municipal i captura d'anuncis

- Font primària: [Tauler d'anuncis de la Seu Electrònica d'Alcarràs](https://alcarras.eadministracio.cat/board/), allotjat al domini oficial `alcarras.eadministracio.cat` de Gestiona.
- La portada de la seu ([info.0](https://alcarras.eadministracio.cat/info.0)) mostra una selecció recent i l'enllaç «Més publicacions» cap al tauler. El tauler és la llista completa exposada; el lector comú Gestiona recorre els resultats mitjançant les peticions AJAX de «Mostrar més».
- Captura en viu de `municipio.anuncios_runner.update` el 2026-12-07 UTC: 39 anuncis, 3 crides «Mostrar més» i `truncated: false` (`complete: true`). S'han visitat la pàgina inicial i tres pàgines/resultats incrementals. Cap anunci s'ha filtrat per matèria. S'hi inclouen personal, normativa, nomenaments i llicències urbanístiques.
- Dates de publicació explicitades: 39/39, entre `2025-07-02` i `2026-12-04`; Cap data de finalització no apareix a les files capturades. Les files conserven títol/document, URL del document oficial, expedient, procediment, categoria i descripció quan la font els proporciona. Categories: `Anuncis` (33), `Edictes` (4) i `Ordenances i reglaments` (2). Procediments originals: seleccions de personal (21), procediment genèric (5), nomenaments (4), llicències urbanístiques (4), disposicions normatives (3), llicència urbanística en sòl no urbanitzable (1) i corporació/càrrecs públics (1).
- La seu no exposa en la llista consultada un arxiu històric separat; el flux accessible del tauler s'ha recorregut fins al final i s'ha declarat complet pel mateix control de paginació. La portada només presenta una selecció, per això no s'ha utilitzat com a font de captura.
- El portal [seu-e.cat d'Alcarràs](https://seu-e.cat/ca/web/alcarras) reprodueix enllaços de transparència, però no s'ha trobat un segon tauler municipal independent. Alguns anuncis del Gestiona enllacen publicacions puntuals al tauler general de la Generalitat; no és un mirall dedicat del tauler municipal. El perfil del contractant extern tampoc no és un tauler municipal, així que no s'afegeix com a feed de captura.

## Planejament

- La pàgina municipal de transparència [Planejament urbanístic](https://seu-e.cat/ca/web/alcarras/govern-obert-i-transparencia/accio-de-govern-i-normativa/urbanisme/planejament-urbanistic) declara que la documentació està disponible al [Registre de planejament urbanístic de Catalunya (RPUC)](https://territori.gencat.cat/ca/06_territori_i_urbanisme/urbanisme/registre_de_planejament_urbanistic_de_catalunya_intern/).
- S'ha verificat el vincle oficial específic de consulta RPUC per al codi municipal 25011. L'adaptador conserva aquest feed documental municipal com a projecte/planejament; no infereix dates ni geometria. El feed RPUC conté els documents i expedients urbanístics oficials, no un inventari de permisos de construcció individuals.
- `licencias.enabled` roman fals perquè no s'ha verificat un registre públic de llicències concedides. `schedule.enabled` és fals perquè no s'ha configurat cap feed de calendari municipal.
