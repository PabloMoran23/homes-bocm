# L'Esquirol (08254): fonts verificades

## Tabló i captures

- **Tauler oficial e-TAULER de l'AOC:** [https://tauler.seu-e.cat/inici?idEns=825410007](https://tauler.seu-e.cat/inici?idEns=825410007). L'enllaç apareix a la pàgina municipal del [Tauler d'anuncis](https://www.lesquirol.cat/node/483). El lector públic de l'aplicació consulta el llistat paginat de l'API oficial: [https://tauler.seu-e.cat/api/edictes?ens=825410007&locale=ca](https://tauler.seu-e.cat/api/edictes?ens=825410007&locale=ca). L'API exposa també els edictes històrics; no s'apliquen filtres per matèria, paraules ni dates.
- **Pàgina municipal pròpia del tauler:** [https://www.lesquirol.cat/node/483](https://www.lesquirol.cat/node/483). Publica un anunci del projecte de compostatge de Casó de Juvanteny amb [PDF a Google Drive](https://drive.google.com/file/d/1lv_gXuam5Fdi82MA5eoZOSXKl69ho6aU/view?usp=sharing). La pàgina no documenta dates. El mateix anunci consta a l'arxiu e-TAULER amb data de publicació `2021-07-29` i retirada `2021-09-30`; s'ha fusionat amb l'edicte `314763` i s'han conservat els dos enllaços.
- **Tauler d'edictes a la seu-e AOC:** [https://seu-e.cat/ca/web/esquirol/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis](https://seu-e.cat/ca/web/esquirol/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis). Aquesta pàgina informativa enllaça al mateix e-TAULER, sense un segon llistat.
- **Captura local:** [evidence/anuncios.jsonl](../../../evidence/anuncios.jsonl) i [evidence/anuncios_state.json](../../../evidence/anuncios_state.json), generats per `municipio.anuncios_runner.update` amb `manifest._output_dir` apuntant a `evidence/`.

## Resultat de lectura en viu

Captura feta el `2026-12-06` mitjançant accés públic de només lectura.

- e-TAULER va informar de **195 edictes en 8 pàgines** (`page=0..7`, `size=25`). Es van visitar les 8 pàgines de llistat i els 195 detalls d'edicte. El resultat desat té **195 registres**, `complete: true`, `truncated: false` i `clicks: 8`.
- Hi havia **13** registres amb estat `ACTIU` i **182** amb estat `HISTORIC`. Tots els 195 tenen data de publicació explícita, entre `2018-10-29` i `2026-12-03`; 188 tenen també data explícita de retirada.
- El llistat exposa títol, descripció, estat i classificacions originals. La matèria, el tipus de document i la procedència s'han preservat quan l'AOC els proporciona. Vint registres només mostren la classificació tècnica genèrica `etaulersp`; per a ells no s'ha inferit categoria. L'expedient i el procediment no són camps del llistat consultat i queden buits.
- Els detalls van proporcionar identificadors de document per als 195 avisos; s'han conservat **396 enllaços estables** a la informació pública dels documents. No s'ha desat cap URL signada temporal.
- No s'han observat pàgines repetides, errors de lectura ni límits assolits. La còpia municipal del projecte de compostatge es va deduplicar contra l'edicte històric coincident i conserva el PDF addicional.

## Planejament i altres fluxos

- La pàgina oficial municipal enllaça **Urbanisme** directament amb la fitxa del POUM al [Registre de planejament urbanístic de Catalunya (RPUC), expedient 224101](https://planejamenturbanisme.territori.gencat.cat/rpucportal/#/consulta/detallExpedient/224101). La seu-e també ofereix [planejament urbanístic](https://seu-e.cat/ca/web/esquirol/govern-obert-i-transparencia/accio-de-govern-i-normativa/urbanisme/planejament-urbanistic) i la [normativa urbanística](https://seu-e.cat/ca/web/esquirol/govern-obert-i-transparencia/accio-de-govern-i-normativa/urbanisme/normativa-d-urbanisme), que indica `2008-02-29` com a data de publicació del POUM. És una font oficial verificable per al planejament vigent; `proyectos.enabled: true` conserva el registre POUM a la sortida municipal. No s'han publicat coordenades verificables.
- No s'ha verificat un registre públic de llicències concedides: `licencias.enabled: false`. Les llicències que es publiquen com a edictes queden incloses al tauler general.
- `schedule.enabled: false`; `geocode.jitter_missing: false`.
- El perfil del contractant enllaça la Plataforma de Serveis de Contractació Pública, que és un servei de contractació separat. El BOP de Barcelona és un butlletí provincial general, no l'arxiu dedicat del tauler municipal. Tots dos queden fora d'aquesta captura municipal segons l'abast establert.
- No s'ha trobat un altre arxiu de publicacions oficials diferent de l'històric públic e-TAULER i la pàgina pròpia del tauler. La secció [Butlletins municipals](https://www.lesquirol.cat/ca/ajuntament/butlletins) conté revistes informatives municipals (números 2011–2016 i butlletins de l'Altaveu), no un butlletí oficial de disposicions o edictes.

## Validació

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_l_esquirol` executa 4 proves: classificació i dates explícites, captura d'avisos no urbanístics, recorregut de més d'una pàgina, i deduplicació de l'anunci municipal sense inventar dates.
