# Corbera d'Ebre — INE 43048

Verificació en viu el 2026-12-07. L'adaptador captura el tauler oficial actual,
l'arxiu públic de l'e-TAULER reconegut per la seu municipal i l'arxiu públic de
publicacions del web municipal. La captura conserva totes les categories i no
aplica filtres per tema ni per data.

## Fonts d'anuncis consultades

- [Tauler oficial de la Seu Electrònica de Corbera d'Ebre](https://corbera.eadministracio.cat/board)
  — HTTP 200. La pàgina identifica el consistori com a «Corbera d'Ebre» i
  exposa les columnes document, expedient, procediment, categoria, descripció i
  data de publicació. El lector compartit segueix el botó Wicket «Veure'n més»:
  3 pàgines (pàgina inicial i 2 càrregues AJAX), 24 registres i dates entre
  2022-02-03 i 2026-12-02. El tauler inclou, entre d'altres, ocupació pública,
  urbanisme, ordenances, pressupostos, òrgans de govern i subvencions. Els
  enllaços de document `preview-document` s'han conservat com a URL de cada avís.
- [e-TAULER AOC declarat per la seu](https://tauler.seu.cat/inici.do?idens=4304830008)
  — la redirecció arriba a `https://tauler.seu-e.cat/inici?idEns=4304830008`.
  La seva API pública retorna 9 registres en una pàgina i 9 detalls amb els
  enllaços de documentació/evidència; dates entre 2018-03-08 i 2019-09-05.
  Inclou registres actius i històrics, tots preservats sense filtre. Aquesta
  còpia és antiga i principalment laboral; per això també es captura el tauler
  actual indicat al web municipal.
- [Arxiu públic de publicacions municipals](https://www.corberaebre.cat/wp-json/wp/v2/posts)
  — API WordPress pública, 233 entrades llegides en 3 pàgines sense filtres de
  categoria, tema o data. Les entrades van de 2018-03-23 a 2026-10-15. Les vuit
  categories disponibles són Ajuntament, Calendaris, Festes, Notícies, Processos
  de selecció i oferta pública d'ocupació, Subvencions, Subvencions Diputació
  Tarragona i Uncategorized @ca. És un arxiu més ampli que el tauler i conté
  també publicacions municipals informatives; es retorna complet perquè les
  convocatòries i anuncis municipals hi apareixen barrejats entre categories.
  S'han conservat categories, contingut, dates, URL de l'entrada i enllaços
  públics del contingut quan existeixen.

La unió deduplicada de les tres fonts té 266 registres amb ID únic i data de
publicació explícita. El lector visita 3 pàgines del tauler actual, 1 pàgina i 9
detalls d'e-TAULER, una consulta de categories i 3 pàgines de l'arxiu web. La
captura `evidence/anuncios_state.json` informa `complete: true` i
`truncated: false`; no s'ha assolit cap límit ni s'han detectat pàgines fallides.
Les captures JSONL preservades són `evidence/anuncios.jsonl` i
`evidence/proyectos.jsonl`.

La seu municipal també reconeix el [perfil del contractant a la Plataforma de
Serveis de Contractació Pública de Catalunya](https://contractaciopublica.gencat.cat/ecofin_pscp/AppJava/cap.pscp?reqCode=viewDetail&keyword=corbera+d%27ebre&idCap=30784153&ambit=&).
És un servei de contractació separat, no una llista municipal d'anuncis; es deixa
com a enllaç útil i no es declara com a buit o incomplet. El BOPT és el butlletí
provincial general; els avisos municipals capturats conserven els seus enllaços
del tauler, sense importar el feed provincial general.

## Planejament i cobertura normal

- [Planejament urbanístic municipal](https://www.corberaebre.cat/planejament-urbanistic/)
  — HTTP 200 i dos instruments explícits enllaçats al registre oficial RPUC:
  [POUM, expedient RPUC 205932](https://dtes.gencat.cat/rpucportal/#/consulta/detallExpedient/205932)
  i [Modificació del POUM sector PMU-1, expedient RPUC 271845](https://dtes.gencat.cat/rpucportal/#/consulta/detallExpedient/271845).
  Aquests dos registres constitueixen el feed verificat de planejament i es
  mantenen a `proyectos.jsonl`. La pàgina no acredita dates d'aprovació ni
  geometries, de manera que les dates i coordenades resten buides i
  `publication_ready` és fals.
- No s'ha verificat un registre públic de llicències atorgades; els tràmits de
  sol·licitud no són un registre de concessions. `licencias.enabled` és fals.
- No s'ha verificat una font d'execució o calendari municipal. `schedule.enabled`
  és fals i `geocode.jitter_missing` és fals.

## Validació local

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_corbera_d_ebre` — 3 proves aprovades, incloent-hi un avís no urbanístic i paginació deduplicada.
- `municipio.anuncios_runner.update` amb `manifest._output_dir` apuntant a `evidence/` — `status: ok`, 266 registres, 4 clics/pàgines addicionals i `truncated: false`.
- Captura municipal de planejament — 2 projectes RPUC, sense dates ni geometries inventades.
