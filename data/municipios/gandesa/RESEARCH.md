# Gandesa (INE 43064)

Recerca i captura en viu: 6 de desembre de 2026.

## Tauler i fonts oficials

- El web municipal identifica el [Tauler d'anuncis e-Tauler](https://gandesa.cat/informacio-oficial) com el lloc dels edictes i anuncis oficials de l'Ajuntament, gestionat pel Consorci AOC. Enllaç oficial publicat: https://tauler.seu.cat/inici.do?idens=4306400000.
- La pàgina específica de transparència [Tauler d'edictes i anuncis](https://seu-e.cat/ca/web/gandesa/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis) també enllaça el mateix e-Tauler; no exposa una llista històrica addicional.
- El web municipal publica, a banda del tauler, l'arxiu [Avisos municipals](https://gandesa.cat/actualitat/avisos), que diu conservar els avisos dels darrers 12 mesos. El lector el recorre com a font municipal complementària, sense filtrar per tema.

## Captura en viu i cobertura

La captura s'ha executat amb `municipio.anuncios_runner.update` i `manifest._output_dir` apuntant a `evidence/`. Resultat: 2 registres, 0 clics de paginació, `complete: false` i `truncated: true`. Evidència local: `evidence/anuncios.jsonl` i `evidence/anuncios_state.json`.

Pàgines consultades:

1. https://tauler.seu.cat/inici.do?idens=4306400000 — redirigeix a https://tauler.seu-e.cat/inici?idEns=4306400000. La resposta live és només l'intèrpret d'una aplicació JavaScript (`<div id="root">`), sense registres renderitzats. Els recursos referenciats `https://tauler.seu-e.cat/assets/index-c825ee2e.js` i `https://tauler.seu-e.cat/assets/index-9ae5a72f.css` retornen HTTP 404. No és possible concloure que el tauler sigui buit; és un bloqueig d'accés/lectura i deixa la captura parcial.
2. https://gandesa.cat/actualitat/avisos — resposta municipal HTML amb els grups «Avisos vigents» i «Avisos anteriors (últims 12 mesos)»; no presenta control de paginació. S'han extret els dos avisos exposats:
   - `avis-21`, «Avís – Permís per cremar rama (fins al 14 de Març de 2027).»; categoria original `Informatiu`; data de publicació no indicada; finalització explícita `2027-03-14`; sense adjunt.
   - `avis-20`, «Exposició pública del cens electoral: eleccions a Corts Generals del 29/11/2026»; categoria original `Informatiu`; data de publicació no indicada; exposició fins a `2026-10-19`; adjunt PDF absolut: https://gandesa.cat/fitxers/88a15b60-4c4a-4b7e-bcfb-43201c0a227f.

Les dates de publicació no apareixen a la pàgina i es deixen buides. «Des del 28 d'octubre» i els períodes de metadades sense any no s'han convertit en dates ISO. Els dos registres són d'avisos municipals; el segon és un avís electoral, no d'urbanisme. El classificador compartit els deixa com `pendiente`.

**Estat: cobertura parcial / bloquejat per al tauler principal.** Els dos avisos de la pàgina municipal són captures reals, però no substitueixen el llistat complet d'e-Tauler. En conseqüència l'adaptador marca `truncated` i no declara complet el tauler. Cal revisar l'e-Tauler quan els recursos públics tornin a estar disponibles; no s'ha assumit que la resposta buida del shell sigui un tauler buit.

## Altres enllaços oficials i límits d'abast

- La secció municipal [Informació oficial](https://gandesa.cat/informacio-oficial) exposa enllaços a Ple i mocions, ordenances i reglaments, oferta pública de personal, subvencions, Junta de Govern, decrets, pressupost, contractació, convenis, plans i expedients en informació pública. Els enllaços del tauler dins les pàgines individuals apunten a e-Tauler; no formen un arxiu complet independent.
- La mateixa pàgina enllaça el [cercador general del BOPT](https://www.dipta.cat/bopt/web/cercador-butlletins), indicant que s'hi pot triar «Ajuntament Gandesa» com a anunciant; també enllaça cerques generals del DOGC i del BOE. Són butlletins generals, no un tauler o arxiu municipal dedicat, i no s'han barrejat amb aquesta captura. El perfil del contractant també és un servei separat.
- El web municipal d'urbanisme enllaça el [Registre de planejament urbanístic de Catalunya](https://planejamenturbanisme.territori.gencat.cat/rpucportal/#/consulta/detallExpedient/24551), però no s'ha verificat un feed municipal fiable i paginat de projectes. Per això `proyectos.enabled: false`. Licències i horaris no s'han habilitat.

## Implementació i proves

El manifest fixa `codigo_ine: '43064'`, província Tarragona i comunitat `catalunya`; manté `licencias.enabled: false`, `schedule.enabled: false` i `geocode.jitter_missing: false`. El lector custom deduplica per ID estable, segueix els enllaços de pàgina següent quan existeixen i marca la lectura parcial per qualsevol pàgina inaccessible o quan el tauler no exposa registres verificables.

Proves deterministes executades correctament amb:

```text
/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_gandesa -v
Ran 3 tests ... OK
```
