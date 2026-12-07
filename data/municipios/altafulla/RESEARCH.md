# Altafulla — recerca de fonts municipals

## Anuncis municipals

Font principal: [Tauler d'anuncis de la seu electrònica](https://altafulla.eadministracio.cat/board/), publicat per l'Ajuntament d'Altafulla en una seu Gestiona. La manifest declara explícitament `anuncios.enabled: true` i l'URL oficial; el lector comú Gestiona gestiona la sessió i els clics «Més». La portada municipal [altafulla.cat](https://altafulla.cat/serveis/proximitat/arxiu-municipal-altafulla.) enllaça el tauler i el descriu com a consulta de convocatòries, anuncis oficials i publicacions municipals.

La pàgina del tauler exposa una cerca per anunci i 14 files en la captura en viu del 2026-12-07. El lector va visitar la pàgina inicial i no va necessitar clics de paginació; el resultat va ser `truncated=false` (complete). Hi havia anuncis de personal, ordenances, objectes perduts, convocatòries del ple i planejament; es conserven totes les categories, sense filtre temàtic. Els camps presents inclouen títol, expedient, procediment, categoria, descripció, data de publicació i URL de previsualització documental. Les 14 dates de publicació es van normalitzar a ISO; cap data de fi no estava exposada. No s'han afegit dates no publicades.

La cerca forma part del tauler oficial. No s'ha trobat un enllaç separat d'arxiu històric o pàgines d'arxiu públic; la portada informativa mostra una selecció recent i no és una font addicional. El [Taulell Edictal Únic](https://sede.administracion.gob.es/) és un canal estatal d'edictes notificats, no un arxiu general de publicacions municipals. El BOPT general i la [Plataforma de contractació pública de Catalunya](https://contractaciopublica.cat/) són fonts independents i queden fora d'aquesta captura; s'enllacen com a canals útils, sense qualificar-ne l'omissió com a incompletesa del tauler.

## Planejament i sortida de projectes

L'Ajuntament manté una llista municipal específica de [Planejament urbanístic a Transparència](https://seu-e.cat/ca/web/altafulla/govern-obert-i-transparencia/accio-de-govern-i-normativa/urbanisme/planejament-urbanistic), amb fitxers vinculats a iniciatives i modificacions del POUM. La font indica actualització 2026-04-01 i «Font: Propi ens». La lectura en viu de la pàgina va produir 66 enllaços documentals deduplicats; l'adaptador exporta aquests documents públics sense inferir dates ni geometria. També hi ha l'enllaç oficial de consulta municipal al [Registre de Planejament Urbanístic de Catalunya](http://ptop.gencat.cat/rpucportal/AppJava/cercaExpedient.do?reqCode=cerca&municipiSel=43012). Per tant `proyectos.enabled=true`; no es presenta com a inventari integral de tots els expedients urbanístics històrics.

`licencias.enabled=false`: no s'ha verificat un registre públic de llicències atorgades. `schedule.enabled=false`; jitter de coordenades absents desactivat.

## Validació i evidència

- Tests: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_altafulla` — 2 tests aprovats. Inclou un avís no urbanístic i paginació simulada de dues pàgines en el lector Gestiona.
- Captura en viu executada amb `municipio.anuncios_runner.update` i `manifest._output_dir=evidence/`.
- Resultat anuncis: 14 registres, 0 clics, complet (`evidence/anuncios_state.json` i `evidence/anuncios.jsonl`). Els IDs Gestiona són estables basats en seu i identitat documental; tots els registres nous queden pendents de classificació.
- Validació en viu del feed de planejament: 1 pàgina consultada, 66 documents enumerats a `evidence/proyectos.jsonl`; no hi ha dates d'aprovació/publicació exposades per l'inventari en els elements exportats.
