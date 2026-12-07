# Torà: research de taulers, avisos i planejament

## Fonts oficials verificades

- **Tauler natiu de la seu (Gestiona):** <https://tora.eadministracio.cat/board/>. Resposta HTTP 200; el lector compartit l'ha recorregut (1 pàgina, 0 anuncis) i el contingut mostra explícitament «No s'han trobat elements». Lectura confirmada com a completa, sense paginador ni error.
- **e-TAULER AOC dedicat a Torà:** <https://tauler.seu.cat/inici.do?idens=2522340003> (identificador de l'ens AOC, diferent del codi INE). El detall públic i l'API són <https://tauler.seu-e.cat/api/ens/2522340003>, <https://tauler.seu-e.cat/api/edictes?page=0&ens=2522340003&locale=ca> i el RSS <https://tauler.seu-e.cat/api/rss?ens=2522340003&locale=ca&page=1>. La seu municipal enllaça aquest e-tauler des de la seva secció «Tauler d'edictes i anuncis».
- **Web de la seu i mapa web:** <https://seu-e.cat/ca/web/tora>; l'apartat «Tauler d'edictes i anuncis» diu que conté edictes, anuncis i procediments normatius en tràmit. El mapa web llista també convocatòries de personal, normativa, urbanisme, subvencions i contractació com a seccions de transparència, però no són taulers addicionals d'anuncis amb un inventari complet.

## Captura en viu

Execució de `municipio.anuncios_runner.update` amb `manifest._output_dir` apuntant a `evidence/`, el 2026-12-06. Resultat `status=ok`, `rows=523`, `clicks=575`, `truncated=false`, `complete=true`. Les 523 files són del tauler municipal AOC; el tauler Gestiona va aportar zero files. L'API informa 523 edictes, 10 per pàgina: es van llegir les 53 pàgines (pàgina 0 més 52 següents) i els 523 detalls d'edicte. No s'han aplicat filtres per tema, estat o data. Els registres `HISTORIC` també s'han conservat.

- Estat AOC original: 17 `ACTIU`, 506 `HISTORIC`.
- Data de publicació explícita: 523/523, entre `2018-06-10` i `2026-12-04`.
- Data final explícita: 503/523; les altres 20 queden buides.
- Categoria/classificació original: conservada en `clasificaciones_originales` i també exposada com `categoria`.
- Adjunt: l'API de detall exposa document per a 523/523. Els enllaços utilitzen l'endpoint públic d'informació de document, que resol la descàrrega actual sense desar URLs signades temporals.
- Expedient: s'ha pogut extreure explícitament del títol/descripció en 30 registres; no hi ha camp d'expedient estructurat a la resposta API. No s'ha trobat un camp de procediment.
- Identificadors: 523/523 únics, estables per ID d'edicte AOC.

L'RSS públic retorna 17 elements, coincidents amb el subconjunt d'anuncis actius. Es registra com a alternativa útil, no com una segona captura perquè duplicaria anuncis i no inclou l'arxiu. L'API de llista ha servit el conjunt complet actiu i històric.

## Altres feeds i límits de cobertura

- La pàgina municipal de planejament <https://seu-e.cat/ca/web/tora/govern-obert-i-transparencia/accio-de-govern-i-normativa/urbanisme/planejament-urbanistic> enllaça el **RPUC** i el **MUC** de la Generalitat: <https://dtes.gencat.cat/rpucportal/AppJava/cercaExpedient.do?municipiSel=25223&reqCode=cerca> i <https://dtes.gencat.cat/muc-visor/AppJava/home.do?municipi=25223&set-locale=ca>. El RPUC és una consulta de planejament i el MUC un visor cartogràfic; la seu no ofereix un inventari municipal verificable de projectes/expedients amb dades d'execució. Per això `proyectos.enabled=false`. La captura d'anuncis sí que conserva els edictes urbanístics presents als taulers.
- La seu enllaça el perfil de contractant, però és un servei de contractació separat i no és un tauler municipal d'anuncis. El BOP de Lleida és un butlletí provincial general. Cap dels dos s'ha afegit a la captura, d'acord amb l'abast municipal; no s'informa el tauler com a incomplet per aquests feeds.
- No s'ha detectat cap altra publicació municipal oficial o arxiu de butlletí diferent del tauler Gestiona i el seu mirall dedicat e-TAULER.

## Evidència i verificació

`evidence/source_board.html` desa la resposta original del tauler Gestiona; `evidence/source_etaule_page_0.json`, `evidence/source_etaule_page_2.json` i `evidence/source_etaule_rss.xml` conserven respostes de mostra de l'API i el RSS. `evidence/anuncios.jsonl` és la captura del runner i `evidence/source_etaule_capture.jsonl` en preserva les 523 files e-TAULER. `evidence/anuncios_state.json` registra `complete=true`.

Verificació: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_tora` — 2 proves aprovades, incloent-hi un avís de personal i paginació de més d'una pàgina.
