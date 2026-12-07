# Avinyonet de Puigventós: fonts i cobertura

## Anuncis

Font primària: [Tauler d'edictes i anuncis municipal a e-TAULER](https://tauler.seu-e.cat/inici?idEns=1701230008), enllaçat com a tauler oficial a la [Seu-e municipal](https://seu-e.cat/ca/web/avinyonetdepuigventos/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis). e-TAULER és el mirall oficial de l'AOC per a aquest ens (codi 1701230008). S'utilitza l'API pública `/api/edictes` amb paginació i el codi d'ens; no es filtren temes ni dates. Inclou el llistat vigent i l'arxiu públic mostrat pel servei (`amagarHistoric: false`).

Revisió en viu del 2026-12-06: l'API va reportar 293 edictes en 30 pàgines (10 per pàgina excepte l'última). S'han visitat les 30 pàgines i els 293 detalls: 293 registres únics i `truncated=false`. La captura està desada a `evidence/anuncios.jsonl` i `evidence/anuncios_state.json`. Tots els registres tenen títol/descripció, identificador, data de publicació i classificació original; 247 tenen data de retirada i cadascun enllaça el document/adjunt públic exposat per l'API. Les dates de publicació documentades van de 2017-09-22 a 2026-11-10; les dates de retirada documentades van de 2019-08-01 a 2027-01-14. Les classificacions originals inclouen Publicació, Interna, Recursos Humans, Recursos Econòmics, Urbanisme, Ordenances i reglaments, Govern, Béns i Patrimoni i altres; no es filtren. El BOP de Girona publicat al web municipal és un enllaç/listat d'edicions provincials dedicades a l'ajuntament, no s'ha sumat com a feed separat; no s'incorpora el BOP general ni la plataforma independent de contractació.

## Planejament i altres fluxos

No s'ha verificat un inventari oficial fiable de projectes/expedients urbanístics. Les pàgines municipals identificades no exposen un registre complet; el tauler d'edictes es conserva íntegre al flux d'anuncis. `proyectos.enabled=false`. Llicències i agenda desactivades; no hi ha geocodificació de punts absents.

## Proves i cobertura

Les proves cobreixen un anunci laboral (no urbanisme) i la paginació. La cobertura del tauler queda completa quan la resposta anuncia totes les pàgines i el recompte coincident; qualsevol pàgina inaccessible o incoherent marca `truncated`. No hi ha pàgines fallides ni límit aplicat a aquesta captura.
