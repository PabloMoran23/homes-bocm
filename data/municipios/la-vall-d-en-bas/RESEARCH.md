# La Vall d'en Bas — INE 17207

Verificació i captura en directe el 2026-12-06. La captura d'anuncis es fa des del tauler electrònic propi del municipi a AOC e-TAULER. L'adaptador no filtra per categoria, tema ni data.

## Anuncis municipals

- [Tauler oficial e-TAULER de La Vall d'en Bas](https://tauler.seu-e.cat/inici?idEns=1720760009) — pàgina pública del tauler municipal (ens `1720760009`).
- [API pública d'edicte](https://tauler.seu-e.cat/api/edictes?ens=1720760009&locale=ca&size=50&page=0&sort=dataPublicacioEfectiva%2Cdesc) — exposa l'arxiu i el llistat vigent, amb identificador, títol, descripció, dates, etiquetes d'estat i classificacions originals. La consulta de 2026-12-06 informava 665 edictes i 14 pàgines; es van recórrer les pàgines 0–13 sense filtre de dates. Les respostes originals són a `evidence/etauler_pages/`.
- [Detall públic d'un edicte](https://tauler.seu-e.cat/detall?idEns=1720760009&idEdicte=1720760009_11621) — l'API també exposa el detall, la diligència/evidència signada i la informació de documents adjunts. Els URL de fitxer que retorna e-TAULER s'inclouen a la captura mentre són vàlids.

La captura mitjançant `municipio.anuncios_runner.update` va escriure `evidence/anuncios.jsonl` i `evidence/anuncios_state.json`: 665 avisos, tots amb títol, data de publicació i classificacions originals; 663 amb data de fi, expedient, nom de fitxer i enllaç de document; 636 amb procediment/matèria i 649 amb tipus de document explícit. Les dates de publicació van del 2018-10-12 al 2026-12-04. Les etiquetes originals inclouen 20 `ACTIU`, 643 `HISTORIC`, 1 `DESTACAT` i 2 `NO_VISIBLE`.

L'estat de captura és `complete: false` perquè l'AOC retorna HTTP 403 per als detalls dels dos edictes antics `178729` i `178726` (edicte retirat/no visible). Els registres del llistat sí que s'han conservat, amb el títol, dates i classificacions que el llistat públic proporciona; aquests dos no tenen expedient, fitxer ni adjunt verificable. No s'ha intentat accedir-hi amb sessió ni cap altre mecanisme. No s'han detectat altres llistes municipals dedicades. El BOP general i la contractació externa no són taulers municipals dedicats i no formen part d'aquesta captura.

## Planejament

- [Pàgina municipal de planejament urbanístic](https://vallbas.cat/parentpage/poum/) enllaça al [Registre de planejament urbanístic de Catalunya (RPUC), filtrat pel municipi INE 17207](https://planejamenturbanisme.territori.gencat.cat/rpucportal/index.html#/consulta/cercaPublic?reqCode=cerca&municipiSel=17207&fromPage=load).
- L'API pública [de cerca del RPUC](https://planejamenturbanisme.territori.gencat.cat/RPUC-portal/rest/consulta/basica) i els detalls dels expedients es poden llegir sense autenticació. La cerca va retornar 55 registres relacionats i l'adaptador va conservar els 49 que el registre identifica amb municipi exacte `La Vall d'en Bas`. L'exportació separada de projectes és `evidence/proyectos.jsonl`; no es barreja amb els anuncis del tauler.
- El RPUC identifica el POUM vigent amb expedient `2008 / 032214 / G`, aprovació 2008-07-23 i publicació 2009-01-26. El registre retorna dates d'aprovació per als 49 registres i dates de publicació per a 45. No s'infereixen les quatre dates que no publica. No s'han verificat geometries d'actuacions; els camps geogràfics són nuls i `publication_ready` és fals.

## Configuració i validació

El manifest fixa `codigo_ine: '17207'`, província Girona i comunitat autònoma Catalunya; `anuncios.enabled: true` i el URL oficial de e-TAULER. El RPUC és la font de projectes verificada (`proyectos.enabled: true`); llicències i agenda estan desactivades i `geocode.jitter_missing` és fals.

Proves amb `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_la_vall_d_en_bas`: 4 proves aprovades, incloses una convocatòria de personal (no urbanisme), la paginació/deduplicació, les categories originals plurals i el XML d'evidència que l'AOC etiqueta incorrectament com a JSON. La lectura real amb el runner va produir 665 avisos i 14 pàgines, amb la limitació de dos detalls indicada més amunt.
