# L'Armentera: fonts oficials i cobertura

## Tauler municipal i butlletins

- **Tauler oficial e-TAULER de l'AOC:** <https://tauler.seu-e.cat/inici?idEns=1701180001>. La pàgina institucional de la Diputació de Girona enllaça aquest tauler des de <https://webspobles.ddgi.cat/armentera/>. La Seu-e d'Armentera també l'identifica com a e-Tauler: <https://armentera.cat/informacio-al-ciutada/e-tauler/>.
- **API pública del tauler:** <https://tauler.seu-e.cat/api/edictes?ens=1701180001&locale=ca>. L'API exposa `totalEdictes`, `totalPages` i 10 entrades per pàgina; l'endpoint de detall és <https://tauler.seu-e.cat/api/edictes/1701180001_754509?ens=1701180001&locale=ca> (identificador d'exemple). Es recorren totes les pàgines anunciades per l'API, inclosos registres `ACTIU` i `HISTORIC`, sense filtres temàtics ni de dates. Les fitxes exposen classificacions originals, títol, descripció, dates i documents/annexos quan consten.
- **Mirall municipal d'anuncis publicats al BOP de Girona:** <https://armentera.cat/informacio-al-ciutada/edictes/>. La pàgina llista 20 PDFs, dels quals 19 són de L'Armentera; l'altre és de Viladamat i no s'incorpora. No hi ha paginació visible. Es conserven els PDFs municipals, el número i l'identificador d'edicte del BOP quan apareixen al context i no s'inventen dates de publicació.
- La pàgina de transparència «Tauler d'edictes i anuncis» és un accés útil al mateix e-TAULER, no una font independent: <https://seu-e.cat/ca/web/armentera/govern-obert-i-transparencia/accio-de-govern-i-normativa>. No s'ha incorporat el BOP provincial general ni el perfil/plataforma de contractació, que són canals independents del tauler municipal.

### Captura local

La captura en viu es va executar amb `municipio.anuncios_runner.update` i `manifest._output_dir` apuntant a `evidence/`. Resultat: 420 registres, 40 clics/pàgines addicionals d'e-TAULER (41 pàgines visitades en total), `truncated=false`, `complete=true`. El recompte per font original és 401 fitxes e-TAULER i 19 PDFs del mirall municipal. L'e-TAULER va exposar 401/401 dates de publicació (del 2018-10-18 al 2026-12-02), 400 dates de retirada, 370 categories, 280 subcategories, 401 descripcions i classificacions de procediment. Els documents i annexos es mantenen com a enllaços públics a l'API d'informació de documents; els PDFs del mirall són adjunts directes. El mirall no exposa dates a la llista capturada.

La resposta de l'API enumerava 401 edictes i 41 pàgines. El fitxer `evidence/anuncios_state.json` registra la finalització i el nombre de files; `evidence/anuncios.jsonl` conserva camps originals, enllaços, dates documentades i `fuente_original` per distingir els dos canals. Les files noves queden pendents de classificació segons el pipeline compartit.

## Planejament i sortida normal de projectes

- **Inventari municipal de planejament vigent:** <https://armentera.cat/lajuntament/urbanisme/planejament-urbanistic/>. La pàgina enllaça instruments i documents urbanístics oficials. La lectura en viu va produir 12 documents a `evidence/proyectos.jsonl`; es mantenen `publication_ready: false` i `geometry_status: unavailable`, ja que la pàgina no acredita dates de publicació ni geometries d'expedients.
- La pàgina municipal «Informació pública de projectes» <https://armentera.cat/informacio-al-ciutada/informacio-publica-de-projectes/> no mostrava avisos ni documentació en la comprovació. Els anuncis d'exposició pública que sí apareixen al tauler general queden inclosos a la captura e-TAULER.
- No s'ha verificat un registre públic fiable de llicències municipals; per això `licencias.enabled: false`. `schedule.enabled` es manté `false` i no es geocodifiquen coordenades absents.
