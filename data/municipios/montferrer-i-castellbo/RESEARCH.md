# Montferrer i Castellbò — recerca de fonts

## Captura de notificacions

- Tauler oficial municipal: [e-TAULER](https://tauler.seu-e.cat/inici?idEns=2514030008), publicat per l'Administració Oberta de Catalunya i vinculat des de la [seu-e.cat municipal](https://seu-e.cat/ca/web/montferrericastellbo/seu-electronica).
- La font és una API pública de consulta: `https://tauler.seu-e.cat/api/edictes?ens=2514030008&locale=ca`. `totalPages` confirma la paginació; captura de 2026-12-06: 413 edictes, 42 pàgines (10 per pàgina), pàgines 0–41 visitades, 41 canvis de pàgina, sense errors ni truncament.
- El tauler inclou tant `ACTIU` com `HISTORIC`; no s'han aplicat filtres per tema, categoria ni data. Exemple de captura: “Aprovació inicial del pressupost 2027” (categoria original “Secretaria-intervenció”, publicació 2026-12-04, fi d'exposició 2026-12-28). També s'han preservat títol, descripció, categoria, estat, identificador d'edicte i enllaç de detall per als 413 registres. Les dates provenen només dels camps de la font. El llistat públic no conté els fitxers adjunts; els detalls d'edicte poden exposar documents addicionals.
- `evidence/anuncios.jsonl` és la sortida de `municipio.anuncios_runner.update` amb `_output_dir=evidence/`; `evidence/anuncios_state.json` informa `complete: true`, `rows: 413`, `clicks: 41`.
- Altres enllaços oficials: tauler informatiu de l'[EMD de Castellbò](https://www.montferrercastellbo.cat/vila-i-vall-de-castellbo/tauler-electronic) i perfil del contractant municipal. No s'han agregat perquè no són taulers del consistori Montferrer i Castellbò; el perfil del contractant és un servei separat.

## Planejament

- El [web municipal de planejament (POUM)](https://www.montferrercastellbo.cat/ajuntament/informacio-urbanistica/poum) publica textos, plànols i modificacions. Enllaça també amb expedients del [Registre de planejament urbanístic de Catalunya (RPUC)](https://territori.gencat.cat/ca/06_territori_i_urbanisme/urbanisme/registre_de_planejament_urbanistic_de_catalunya_intern/), incloent el POUM i modificacions (p. ex. codis d'expedient 284523 i 285979). És un feed oficial verificat i s'activa `proyectos`.
- La Generalitat descriu el RPUC com el registre de consulta del contingut íntegre del planejament. El POUM municipal és un inventari de documents, no un llistat exhaustiu d'obres/licències; sense geometries o dates explícites no se n'han inferit.
- BOP de Lleida i plataforma de contractació són serveis generals o independents i no formen part d'aquesta captura municipal.

## Cobertura i validació

El lector va visitar totes les pàgines que l'API va anunciar i no va trobar buits ni errors. Es va provar un avís no urbanístic i el recorregut multipàgina amb fixtures deterministes: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_montferrer_i_castellbo` (2 proves OK).
