# Balsareny — INE 08018

Verificació i captura en viu: 5 de desembre de 2026.

## Fonts oficials i cobertura

- [Ajuntament de Balsareny — Anuncis / Edictes](https://www.balsareny.cat/ajuntament/anuncis-edictes?lang=ca)
  identifica e-Tauler com el servei oficial de publicació electrònica municipal i
  enllaça al tauler AOC.
- [Consell Comarcal del Bages — e-Tauler](https://www.ccbages.cat/e-serveis/etauler/)
  manté l'enllaç dedicat a l'[Ajuntament de Balsareny](https://tauler.seu.cat/inici.do?idens=801800000).
  La URL canònica de l'aplicació és
  `https://tauler.seu-e.cat/inici?idEns=801800000`.
- El tauler serveix el llistat públic a
  `https://tauler.seu-e.cat/api/edictes?page={n}&size=10&ens=801800000&locale=ca`,
  i les fitxes a `/api/edictes/{id}?ens=801800000&locale=ca`. Es recorren totes
  les pàgines sense filtres temàtics ni de data; el mateix llistat inclou
  `ACTIU`, `HISTORIC` i `NO_VISIBLE`, de manera que incorpora l'arxiu públic.
- El RSS oficial (`/api/rss?ens=801800000&locale=ca&page=1`) anuncia 30 registres.
  Es van comparar els seus 30 IDs amb la captura: tots 30 ja són al llistat API.
  És una vista parcial/redundant, no una font addicional que requereixi més
  paginació.

No s'ha incorporat el BOPB general ni el perfil de contractant/servei de
contractació independent: no són el tauler municipal dedicat d'aquest encàrrec.
La web municipal també conté notícies i pàgines d'informació de serveis; no es
tracten com a edictes oficials addicionals. No es va verificar un feed fiable i
complet de projectes urbanístics; per això `proyectos.enabled: false`. Les
publicacions de planejaments i obres que consten al tauler sí que formen part de
la captura d'anuncis.

## Resultat i metadades

La crida en viu a `municipio.anuncios_runner.update` va escriure
`evidence/anuncios.jsonl` i `evidence/anuncios_state.json` mitjançant
`manifest._output_dir = evidence/`. Resultat: **566 anuncis**, 566 IDs únics,
57 pàgines visitades de 57 informades pel servei, 10 registres per pàgina i 6 a
l'última pàgina. Es van trobar 30 `ACTIU`, 535 `HISTORIC` i 1 `NO_VISIBLE`.

Les 566 files tenen títol, descripció, data de publicació i procedència; 534
tenen data de retirada. Les dates de publicació explícites van de 2015-04-09 a
2026-12-01; les dates de retirada disponibles, de 2018-12-04 a 2027-02-01.
546 registres exposen la categoria de matèria `Ajuntament`; el camp de
procediment no és ofert com a tal per la font i queda buit. 565 registres tenen
enllaços oficials de document/diligència o annex. No s'inventen dates ni
expedients.

**Cobertura parcial de metadades:** l'edicte retirat `176505` ("Aprovació
provisional modificació ordenances fiscals 2019") apareix a la pàgina 57 del
llistat amb estat `NO_VISIBLE`, data i títol, però la seva fitxa pública retorna
HTTP 403. No és possible obtenir-ne els documents ni la resta de la fitxa; la
fila del llistat s'ha preservat i el lector retorna `truncated: true` perquè
falta aquest detall. La resta del llistat, inclosos els registres històrics, va
ser recorreguda. No s'ha intentat accedir amb sessió.

## Validació

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_balsareny -v` — 2 proves correctes.
- La regressió recorre dues pàgines i comprova que un anunci d'ocupació pública
  (no urbanisme) es conserva junt amb un anunci de planejament. També comprova
  que un error en una pàgina posterior manté els registres recuperats i marca
  el resultat com truncat.
- Captura local: `evidence/anuncios.jsonl`, `evidence/anuncios_state.json`.
- `licencias.enabled`, `schedule.enabled` i `geocode.jitter_missing` resten
  `false`; no hi ha coordenades inventades.
