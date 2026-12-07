# Recerca municipal: Subirats (08273)

## Fonts oficials verificades

- **e-TAULER de l'Ajuntament, gestionat per AOC:** <https://tauler.seu-e.cat/inici?idEns=827320002>. La pàgina pública és una aplicació web; les peticions que fa servir la seva interfície consulten `POST https://tauler.seu-e.cat/api/edictes` amb `ens=827320002`. La resposta inclou `totalEdictes`, `totalPages`, `currentPage` i `edictes`. La captura demana l'estat `0` (vista sense filtrar) i recorre totes les pàgines comunicades pel servidor, incloent-hi registres `ACTIU` i `HISTORIC`. Cada avís té una fitxa pública estable `https://tauler.seu-e.cat/detall?idEns=827320002&idEdicte={id}`.
- **Llista municipal d'expedients en informació pública:** <https://subirats.cat/expedients-informacio-publica/>. És una llista dedicada del web de l'Ajuntament i s'ha incorporat com a font separada. Conservem els enllaços als edictes BOPB i als documents que apareixen en cada entrada. No es consulta el BOPB general: només els anuncis vinculats des d'aquesta pàgina municipal.
- La seu municipal confirma l'enllaç al tauler AOC: <https://seu-e.cat/ca/web/subirats>. No s'ha trobat un segon arxiu municipal oficial diferent dels dos llistats anteriors. El servei general de contractació i el butlletí provincial general queden fora de l'abast, d'acord amb la definició del projecte.

## Captura real

Execució de `municipio.anuncios_runner.update` amb `manifest._output_dir = evidence/`, el 2026-12-05. Resultat: `status=ok`, **842 avisos**, **34 pàgines API** visitades i la pàgina municipal d'informació pública consultada; `truncated=false` / `complete=true`. El tauler va declarar 839 registres; la pàgina municipal va afegir tres edictes enllaçats. La captura es conserva a `evidence/anuncios.jsonl` i `evidence/anuncios_state.json`.

- Els 842 registres tenen data de publicació explícita: del **2018-12-19** al **2026-12-02**. Quan la font informa data de retirada, també es conserva.
- Es conserven títol, descripció, categoria original (matèria, procedència i tipus de document), estat, identificador d'edicte i URL pública de detall. La llista d'informació pública conserva la categoria original de la pàgina i els enllaços dels edictes/documentació municipal disponibles.
- Hi ha avisos no urbanístics; per exemple, “Publicació incoació expedient de baixa al Padró Municipal d'Habitants (BBC-69)” (2026-11-11), classificat per AOC com a Població / Padró d'habitants. No s'apliquen filtres per tema, categoria o data.
- Els identificadors tenen prefix de font i ID de document AOC/BOPB, de manera que es mantenen estables i diferenciats entre publicacions.

## Cobertura i limitacions

La captura inclou tots els registres que el punt final públic de l'e-TAULER anuncia a la vista sense filtres i tots els anuncis de la pàgina municipal dedicada. La API de llista no exposa en la resposta paginada els adjunts de cada edicte; per això les fitxes AOC apunten a la pàgina oficial de detall, des d'on es poden obrir els documents, sense crear enllaços signats temporals. La pàgina d'informació pública sí que exposa els enllaços BOPB i s'han guardat. No s'ha capturat el BOPB general ni un servei de contractació independent, ja que no són taulers o arxius municipals dedicats.

`proyectos.enabled` roman activat: la informació municipal identifica el RPUC de la Generalitat i el MUC com a fonts oficials de planejament en l'àmbit de Subirats; aquesta captura d'anuncis no substitueix ni barreja la sortida normal de projectes. `licencias.enabled=false`, `schedule.enabled=false` i `geocode.jitter_missing=false`.
