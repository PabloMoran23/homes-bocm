# Sant Esteve de Palautordera — INE 08207

Verificació i captura pública en viu: 2026-12-05/06. La captura es va fer en
mode només lectura mitjançant `municipio.anuncios_runner.update`; el directori
de sortida local era `evidence/`.

## Taulers oficials i cobertura

- Tauler municipal Gestiona: <https://santestevedepalautordera.eadministracio.cat/board>.
  La pàgina d'inici de la seu, <https://santestevedepalautordera.eadministracio.cat/info.0>,
  i la web municipal, <https://www.santestevedepalautordera.cat/ajuntament/>,
  enllacen a aquesta seu i a «Anuncis / Edictes». La pàgina del tauler serveix el
  llistat públic complet accessible amb «Mostrar més»; el formulari addicional
  només cerca anuncis i no s'hi ha trobat cap opció d'arxiu històric.
- Mirall oficial AOC: <https://seu-e.cat/ca/web/santestevedepalautordera/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis>.
  És la fitxa municipal dedicada «Tauler d'edictes i anuncis» i el seu únic enllaç
  de disponibilitat apunta al mateix tauler Gestiona; per tant no és un segon
  conjunt de registres.
- El BOPB general no s'ingereix: no és un arxiu d'edicions dedicat al municipi.
  Tampoc no s'afegeix el perfil de contractant, que és un servei separat.

La captura va obtenir **33 anuncis**, amb **4 pàgines HTTP** (pàgina inicial i
3 respostes AJAX Wicket «Mostrar més»), 3 clics, `truncated: false` i estat
`complete: true`. No s'han aplicat filtres per tema, categoria ni data. La
deduplicació utilitza l'identificador UUID del document juntament amb el domini
oficial, amb ID estable prefixat `gestiona-`.

Categories originals: Anuncis (11), Ocupació pública (13), Ordenances i
reglaments (4), Urbanisme (3), Edictes (2). Els 33 registres exposen data de
publicació, expedient, procediment i descripció. Les dates publicades van de
2026-05-28 a 2026-12-04. Cada registre conserva el títol i la categoria originals
i enllaça la vista oficial del document (`/preview-document/<UUID>`); aquesta
vista conté el PDF del document. No s'han deduït dates de fi ni s'han afegit
adjunts temporals de previsualització.

Les captures noves romanen `clase: pendiente` per a classificació posterior.
No s'han llegit butlletins provincials generals ni serveis de contractació aliens
al tauler municipal.

## Planejament i altres sortides

La fitxa AOC municipal de planejament, <https://seu-e.cat/ca/web/santestevedepalautordera/govern-obert-i-transparencia/accio-de-govern-i-normativa/urbanisme/planejament-urbanistic>,
només enllaça al registre RPUC i al visor MUC de la Generalitat. L'enllaç RPUC
obre una aplicació de consulta, però la pàgina municipal no publica un inventari
de projectes municipals, fitxes d'expedient o geometries. Per això no s'ha pogut
verificar un feed municipal fiable de projectes; `proyectos.enabled: false`.
La fitxa d'urbanisme i normativa és útil per a consulta, però no és una segona
font de publicacions del tauler. El registre i visor oficials enllaçats són:
<https://dtes.gencat.cat/rpucportal/AppJava/cercaExpedient.do?municipiSel=08207&reqCode=cerca>
 i <https://dtes.gencat.cat/muc-visor/AppJava/home.do?municipi=08207&set-locale=ca>.

No s'ha verificat un registre públic de llicències concedides; les llicències,
la programació i el jitter de coordenades estan desactivats. No s'han inventat
coordenades ni metadades.

## Validació

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_sant_esteve_de_palautordera -v`: 1 prova correcta. La prova comprova la captura d'un anunci no urbanístic i el recorregut de paginació amb una segona pàgina.
- `municipio.anuncios_runner.update` en viu: `status: ok`, 33 files, 3 clics, `truncated: false`; `evidence/anuncios.jsonl` i `evidence/anuncios_state.json`.
