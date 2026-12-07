# Santa Maria d'Oló — INE 08258

Verificació i captura en viu: 6 de desembre de 2026.

## Tauler municipal i cobertura

- La pàgina municipal [Anuncis / Edictes](https://www.olo.cat/lajuntament/anuncis-i-resolucions/anuncis-edictes) (HTTP 200) descriu l'e-Tauler certificat de l'AOC i enllaça al tauler de Santa Maria d'Oló.
- La rèplica dedicada de la Diputació [Tauler d'edictes i anuncis](https://seu-e.cat/ca/web/santamariadolo/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis) (HTTP 200) mostra el mateix servei incrustat i l'enllaç oficial amb `idEns=825890004`.
- Tauler públic: [e-Tauler de Santa Maria d'Oló](https://tauler.seu-e.cat/inici?idEns=825890004). La SPA pública consumeix la seva API JSON (`/api/edictes?ens=825890004&page=N`) i el detall per id. La fitxa de l'ens declara `amagarHistoric=false`; la llista inclou avisos actius i històrics.

La lectura va visitar les **53 pàgines** exposades, en va deduplicar les 525 fitxes i va llegir el detall de cada avís. Resultat complet: **525 anuncis**, 26 marcats `ACTIU` i 499 `HISTORIC`; 525 tenen títol, descripció, classificacions originals i un enllaç de document oficial. La data de publicació és explícita en 525 i la data de retirada en 506. No s'han inferit dates. Categories i procedències es preserven tal com les publica l'AOC; no hi ha camp de procediment separat en el payload. No s'han aplicat filtres de tema, categoria ni data.

La URL de cada fitxa és estable i pública. Els enllaços d'adjunts apunten a l'endpoint oficial de resolució de document AOC (`/api/documents/{uuid}/info?ens=825890004`), que retorna l'URL de descàrrega; les URLs de descàrrega signades són temporals i no s'han guardat com a identitat. No s'ha trobat una segona llista municipal independent: el web municipal i la pàgina `seu-e.cat` són enllaços o incrustacions del mateix tauler. El BOPB general i el perfil/servei independent de contractació són fonts diferents, fora d'aquest tauler municipal.

## Planejament

La pàgina municipal [Normativa d'urbanisme](https://seu-e.cat/ca/web/santamariadolo/govern-obert-i-transparencia/accio-de-govern-i-normativa/urbanisme/normativa-d-urbanisme) (HTTP 200) enllaça al [RPUC per al municipi 08258](https://dtes.gencat.cat/rpucportal/AppJava/cercaExpedient.do?reqCode=cerca&municipiSel=08258). La cerca és alimentada per l'API pública del Registre de Planejament Urbanístic de Catalunya. Consulta viva: **27 resultats**; **21** tenen `municipi = Santa Maria d'Oló` i s'inclouen al lector normal de projectes. S'exclouen els sis registres que la mateixa resposta assigna a altres municipis. El RPUC exposa expedient, instrument, tema i data publicada, però la cerca no proporciona geometria. El [visor MUC municipal](https://dtes.gencat.cat/muc-visor/AppJava/home.do?municipi=08258&set-locale=ca) és un visor cartogràfic, no un llistat d'anuncis.

No s'ha verificat un registre públic de llicències concedides; llicències queden desactivades. Les dates de la captura són les del tauler/RPUC, no dates de concessió. `schedule.enabled` i `geocode.jitter_missing` són `false`.

## Captura i validació

- `anuncios_runner.update` amb `manifest._output_dir = evidence/`: `status=ok`, 525 files, 52 transicions de pàgina, `truncated=false`, estat `complete=true`.
- Evidència preservada a `evidence/anuncios.jsonl` i `evidence/anuncios_state.json`. Les 525 files queden marcades `pendiente` per al pipeline de classificació posterior.
- RPUC `backfill_proyectos`: 21 registres municipals, tots sense geometria afirmada; els registres s'identifiquen per codi públic RPUC.
- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_santa_maria_d_olo`: 2 proves correctes, incloent un anunci de contractació/no urbanisme i recorregut determinista de dues pàgines.
