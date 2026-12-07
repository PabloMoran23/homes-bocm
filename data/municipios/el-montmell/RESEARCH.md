# Recerca d'anuncis i planejaments — El Montmell

## Fonts oficials verificades

- **Tauler municipal e-TAULER (AOC)**: [https://tauler.seu.cat/inici.do?idens=4309010007](https://tauler.seu.cat/inici.do?idens=4309010007). La pàgina oficial de transparència municipal enllaça aquest tauler dedicat. L'API pública consultada és `https://tauler.seu-e.cat/api/edictes?ens=4309010007&locale=ca&page=N&size=25&sort=dataPublicacioEfectiva%2Cdesc`; les fitxes es llegeixen a `/api/edictes/{id}?ens=4309010007&locale=ca`.
- **Pàgina d'anuncis del portal municipal de transparència**: [https://seu-e.cat/ca/web/elmontmell/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis](https://seu-e.cat/ca/web/elmontmell/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis). Aquesta pàgina exposa un anunci descarregable addicional, no duplicat al tauler AOC capturat. La pàgina indica actualització 11/01/2021; no es tracta com a data de publicació de l'anunci.
- **Planejament urbanístic**: pàgina municipal [https://seu-e.cat/ca/web/elmontmell/govern-obert-i-transparencia/accio-de-govern-i-normativa/urbanisme/planejament-urbanistic](https://seu-e.cat/ca/web/elmontmell/govern-obert-i-transparencia/accio-de-govern-i-normativa/urbanisme/planejament-urbanistic) que enllaça el [Registre de planejament urbanístic de Catalunya (RPUC)](https://dtes.gencat.cat/rpucportal/AppJava/cercaExpedient.do?municipiSel=43090&reqCode=cerca) i el MUC. S'utilitza l'inventari públic RPUC, separat de la captura d'anuncis.
- **Enllaços d'interès fora de l'abast**: perfil del contractant a través de la [Seu electrònica municipal](https://seu-e.cat/ca/web/elmontmell) i el [Butlletí Oficial de la Província de Tarragona](https://www.dipta.cat/bopt/). Són serveis separats, no un tauler municipal ni una rèplica dedicada del tauler; no s'han barrejat a la captura municipal.

## Captura de notificacions

Execució pública local del `municipio.anuncios_runner.update` el 2026-12-06, amb `manifest._output_dir` apuntant a `evidence/`. Resultat: `status=ok`, `complete=true`, 137 avisos i cap bucle, tall, pàgina fallida o font inaccessible.

- Pàgines de llistat e-TAULER: 6 (pàgines 0–5, 25 files per pàgina i 11 a l'última); s'han recorregut els 136 registres que declara l'API.
- Fitxes e-TAULER: 136 consultes de detall, incloent-hi categories originals, referències i identificadors documentals. Totes les fitxes consultades van respondre.
- Pàgina de transparència municipal: 1 pàgina, amb 1 adjunt/anunci afegit a la unió. El seu títol és «Descarrega Anunci aprovacio incial ordenança»; no s'ha inferit cap data de publicació.
- Total de registres: 137 IDs estables i únics (136 e-TAULER + 1 portal de transparència). Els estats originals e-TAULER inclouen 133 `HISTORIC` i 3 `ACTIU`; un avís de la pàgina estàtica no publica estat.
- Dates e-TAULER: publicació explícita en 136/136 registres, entre 2020-10-21 i 2026-12-04; data final explícita en 130/136. Sis avisos no documenten data final. La pàgina estàtica no acredita data de publicació.
- Metadades e-TAULER: descripció en 136/136; categoria Matèries en 131/136; procedència/procediment en 128/136; tipus de document en 134/136; 138 referències documentals en total (cada registre té com a mínim un enllaç de document). Sis avisos no inclouen classificació de matèria. S'han conservat els valors originals sense filtratge.
- Els anuncis capturats es lliuren com a `pendiente` per a classificació posterior.

L'evidència local és a `evidence/anuncios.jsonl` i `evidence/anuncios_state.json`.

## Captura separada de planejament

El RPUC és el registre oficial de planejament vigent i està enllaçat per la pàgina municipal. La consulta pública per codi INE `43090` retorna 30 resultats d'àmbit ampli; s'han conservat els 25 registres on el camp municipal és explícitament «El Montmell», excloent 5 instruments d'altres àmbits. S'han consultat 1 pàgina d'inventari, 25 fitxes i 25 arbres de documents. Tots els 25 registres locals indiquen vigència `SI`.

- Resultat: 25 registres RPUC, separats dels anuncis; 20 modificacions del planejament general, 2 plans especials, 2 convenis urbanístics i 1 revisió del pla general.
- Número d'expedient disponible: 25/25. Data de publicació del registre en 23/25, entre 2002-12-30 i 2021-03-17. Data d'aprovació en 23/25; s'han deixat buides quan el registre no en dona.
- Documents: 178 enllaços públics a documents del RPUC. No s'han inventat coordenades; `geometry_status=unavailable` i `publication_ready=false`.
- Evidència de la captura local: `evidence/proyectos.jsonl`.

## Cobertura i límits

El lector recorre totes les pàgines que declara el tauler i la pàgina estàtica d'anuncis. No s'apliquen filtres temàtics ni de dates. El BOPT general i el perfil de contractació són útils per a recerca separada, però no s'inclouen com a fonts municipals perquè no són taulers municipals dedicats. La font RPUC cobreix instruments vigents i documents de planejament, no aporta geometries i no substitueix els anuncis d'urbanisme del tauler.
