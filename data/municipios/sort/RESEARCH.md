# Sort — recerca de fonts municipals

## Captura d'anuncis

- Tabló oficial i únic: [e-TAULER de l'Ajuntament de Sort](https://tauler.seu-e.cat/inici?idEns=2520940003), vinculat explícitament des de [la pàgina municipal de l'Ajuntament](https://sort.cat/ajuntament/) i des de la [fitxa del Tauler d'edictes i anuncis a la Seu-e](https://seu-e.cat/ca/web/sort/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis).
- S'ha consultat l'API pública que alimenta el tauler: `https://tauler.seu-e.cat/api/edictes?page=N&size=25&sort=dataPublicacioEfectiva%2Cdesc&ens=2520940003&locale=ca`. Informa 410 edictes en 17 pàgines; les pàgines 0–16 s'han recorregut. El llistat inclou tant `ACTIU` com `HISTORIC` i un registre etiquetat `NO_VISIBLE`. No s'han aplicat filtres de tema, categoria ni data.
- Captura en viu: 410 avisos, 410 dates de publicació, 409 dates de retirada, 410 títols i descripcions, 410 identificadors d'edicte i classificacions originals. La data de publicació documentada cobreix del 2017-02-08 al 2026-11-18. Les classificacions originals inclouen, entre d'altres, recursos humans, urbanisme, subvencions, contractació pública, ordenances, economia, medi ambient i publicació general. No s'exposa número d'expedient al llistat. Els enllaços oficials de detall s'han preservat; l'API de llistat no inclou URL directes de fitxers adjunts.
- Resultat complet: 410 files, 16 transicions de pàgina, `truncated=false`; el lector no identifica bucle ni pàgina fallida. Evidència preservada a `evidence/anuncios.jsonl` i `evidence/anuncios_state.json` per a aquesta execució local.
- El tauler pot obrir documents des de cada pàgina de detall. La captura recull tots els registres del llistat paginat; no descarrega ni inspecciona el contingut de cada adjunt. La prova inicial del detall registre a registre va excedir el temps de lectura, així que es va deixar aquesta consulta fora del flux final.

## Planificació i altres serveis

- Hi ha una font oficial i verificable de planejament: [Registre de Planejament Urbanístic de Catalunya (RPUC)](https://dtes.gencat.cat/RPUC-portal/). La Generalitat descriu la consulta per municipi i l'accés als expedients i documents a les [instruccions oficials](https://territori.gencat.cat/ca/06_territori_i_urbanisme/urbanisme/registre_de_planejament_urbanistic_de_catalunya_intern/instruccions_per_a_la_consulta_i_descarrega_de_documents/). La pàgina municipal de [normativa urbanística](https://sort.cat/ajuntament/normativa-urbanistica/) també enllaça al RPUC i publica les Normes subsidiàries vigents. Per això `proyectos.enabled=true`; la captura del tauler es manté separada de les dades de planejament.
- No s'ha incorporat el [Butlletí Oficial de la Província de Lleida](https://bop.diputaciolleida.cat/) general ni el [perfil de contractant](https://contractaciopublica.cat/) com a taulers municipals: són canals diferents. El portal municipal els enllaça com a serveis útils.
- No s'ha verificat un registre públic de llicències municipals; `licencias.enabled=false`. `schedule.enabled=false` perquè no s'ha verificat una font d'execució programada.

## Proves i cobertura

- `python -m unittest municipio.test_sort`: 2 proves correctes. Es comproven una convocatòria de personal (no urbanisme), la unió de dues pàgines i el cas d'una pàgina anunciada però inaccessible.
- La captura en viu es va executar amb `municipio.anuncios_runner.update` i `manifest._output_dir` apuntant a `evidence/`.
