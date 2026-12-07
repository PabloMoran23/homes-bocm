# La Pobla de Claramunt — INE 08165

Verificació i captura en viu: 2026-12-06.

## Tabló oficial i abast

- [Anuncis / Edictes de l'Ajuntament](https://www.lapobladeclaramunt.cat/ajuntament/informacio-oficial/anuncis-edictes?lang=ca) (HTTP 200). La pàgina municipal identifica l'e-Tauler del Consorci AOC i ofereix «Accediu a l'e-Tauler».
- [Tauler d'edictes i anuncis a la Seu-e municipal](https://seu-e.cat/ca/web/lapobladeclaramunt/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis) (HTTP 200). És la rèplica municipal de transparència, que enllaça el mateix tauler AOC dedicat a l'Ajuntament.
- [e-Tauler públic de La Pobla de Claramunt](https://tauler.seu-e.cat/v2/inici?idEns=816530008). El codi d'ens AOC `816530008` es confirma a la configuració pública de l'API.
- [RSS oficial del tauler](https://tauler.seu-e.cat/api/rss?ens=816530008&locale=ca) (HTTP 200). El RSS llista els 24 anuncis actius, però no l'històric; s'utilitza l'API pública de consulta per cobrir tots dos estats i la paginació.

La captura consulta `GET /api/ens/816530008`, després totes les pàgines `POST /api/edictes` amb `state: 0`, `size=25` i `page=0..24`. Aquesta consulta retorna conjuntament els estats `ACTIU` i `HISTORIC`; no s'apliquen filtres de paraules, temes, categories ni dates. Per cada avís es consulta el detall públic `/api/edictes/{id}` per conservar classificacions i UUID dels documents, i l'evidència signada `/api/edictes/{id}/evidencia` per conservar l'expedient i el nom de fitxer quan consten. Els enllaços dels documents es guarden com els endpoints públics d'informació de document.

## Resultat i metadades

Captura executada amb `municipio.anuncios_runner.update` i `manifest._output_dir` apuntant a `evidence/`:

- **607 avisos**, 607 IDs estables únics; **24 actius** i **583 històrics**.
- **25 pàgines** visitades (24 pàgines amb 25 avisos i una darrera amb 7); `complete: true`, `truncated: false`.
- Dates de publicació explícites disponibles per als **607** avisos, entre **2018-11-21** i **2026-12-02**. Data de retirada/exposició final explícita en **596** avisos.
- Descripció per a 607; classificació de matèria per a 387; classificació de tipus de document/procediment per a 456. Totes les classificacions originals es conserven a `clasificaciones`.
- Expedient i nom del fitxer de l'evidència per a 607; referència al document principal per a 607; adjunts addicionals indicats en 4.
- Les noves captures queden com `clase: pendiente` per al pipeline compartit.

La captura no inclou documents suprimits o que no compleixen els criteris de l'històric públic d'e-Tauler. La política pública d'AOC indica que l'històric conserva els anuncis publicats que no es van retirar abans de termini i que no es van marcar amb dades personals per excloure'ls de l'històric. El tauler mostra actualment els 583 registres històrics accessibles; aquesta limitació és de retenció/exposició de la font.

El BOPB general i el perfil de contractant són canals diferents i no s'han afegit a la captura municipal del tauler. Anuncis de qualsevol matèria presents al tauler sí que s'inclouen, també convenis, personal, subvencions, normes, urbanisme i altres avisos.

## Planejament, llicències i programació

La pàgina municipal de [Planejament urbanístic](https://seu-e.cat/ca/web/lapobladeclaramunt/govern-obert-i-transparencia/accio-de-govern-i-normativa/urbanisme/planejament-urbanistic) enllaça el [Registre de planejament urbanístic de Catalunya (RPUC)](https://dtes.gencat.cat/rpucportal/AppJava/cercaExpedient.do?reqCode=cerca&municipiSel=08165) i el [Mapa urbanístic de Catalunya (MUC)](https://dtes.gencat.cat/muc-visor/AppJava/home.do?municipi=08165&set-locale=ca). L'enllaç RPUC obre l'aplicació Angular del registre, i la pàgina municipal només descriu el PGOU i enllaça els visors; no s'ha pogut verificar un inventari públic estable de fitxes/projectes municipals que l'adaptador pugui sincronitzar sense barrejar expedients d'altres municipis. Per això `proyectos.enabled: false`; els anuncis de planejament i obres que es publiquen al tauler continuen dins la captura general.

No s'ha verificat un registre públic de llicències concedides: `licencias.enabled: false`. `schedule.enabled: false` i `geocode.jitter_missing: false`.

## Validació i evidència local

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_la_pobla_de_claramunt`: **4 proves correctes**. Inclouen un avís no urbanístic, dues pàgines amb deduplicació i la gestió d'una pàgina malformada.
- Captura en viu mitjançant `municipio.anuncios_runner.update`: `status=ok`, 607 files, 25 pàgines, completa.
- `evidence/anuncios.jsonl` conserva les files i les respostes d'origen normalitzades; `evidence/anuncios_state.json` registra `complete: true`.
- Lectura pública sense autenticació, només GET/POST de consulta. No s'han enviat dades, no s'ha escrit en llocs externs i no s'ha fet cap desplegament.
