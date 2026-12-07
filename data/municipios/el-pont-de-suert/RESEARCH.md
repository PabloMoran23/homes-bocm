# El Pont de Suert — INE 25173

Verificació i captura en viu: 2026-12-06. Catalunya, província de Lleida.

## Tablons oficials i cobertura

- [Seu electrònica municipal](https://www.elpontdesuert.cat/tramits/admistracio-electronica)
  enllaça expressament l'«eTauler [tauler electrònic]» a l'AOC.
- [Tauler d'edictes i anuncis de la Seu-e](https://seu-e.cat/ca/web/elpontdesuert/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis)
  també enllaça l'e-TAULER oficial, amb el codi d'ens 2517340003. El seu URL
  públic actual és https://tauler.seu-e.cat/inici?idEns=2517340003. L'antic
  https://tauler.seu.cat/inici.do?idens=2517340003 redirigeix a aquest portal.
- El lector consulta l'API pública https://tauler.seu-e.cat/api/edictes amb
  `ens=2517340003`, idioma català i paginació. No hi ha filtres per matèria,
  paraula o data. Es van llegir les pàgines `page=0`, `page=1` i `page=2`, amb
  `size=100` (3 pàgines, 247 edictes), i es va demanar la pàgina històrica
  `state=2`.
- La Seu electrònica Gestiona publica una segona ruta de tauler:
  https://elpontdesuert.eadministracio.cat/board. La lectura compartida va
  confirmar HTTP 200 i la taula oficial `AdvertisementBoardListPanel.emptyTable`
  amb fila buida (`emptyRow`): 0 avisos presents en aquesta font en la captura.
  L'URL és al domini oficial de la seu, però no hi havia avisos per afegir.

La captura del tauler principal va produir **247 anuncis** i es va conservar a
`evidence/anuncios.jsonl`; estat a `evidence/anuncios_state.json`. Les 247 files
tenen data de publicació i descripció. Les dates explícites cobreixen
**2017-03-01–2026-12-03**. 156 files tenen categoria «Matèries» explícita; les
altres conserven les classificacions d'origen que sí que publica l'API. Es
preserven el tipus documental/procediment, les classificacions completes, les
etiquetes, el títol, la descripció, l'ID d'edicte i els enllaços absoluts a la
fitxa, API de detall i evidència signada. La llista no informa de data de
retirada per aquests registres actius. L'expedient i els fitxers apareixen en
l'evidència signada/detall individual, no en la llista paginada; els enllaços
per consultar aquest detall queden guardats per registre.

La captura inclou avisos de recursos humans i govern, a més d'urbanisme i altres
matèries; per exemple, la valoració provisional del procés selectiu d'Oficial
d'Obres i Serveis, publicada **2026-12-03**, es conserva sense cap filtre temàtic.
La captura shared-pipeline els deixa amb `clase: pendiente`.

### Gap verificat

El portal e-TAULER ofereix estat històric/finalitzat (filtre `state=2` a la
interfície). El GET públic permet paginar l'estat actiu, però al 2026-12-06 la
prova de `GET /api/edictes?...&state=2` retornava de nou la pàgina activa amb
etiquetes `ACTIU`; la ruta de filtratge del frontend fa POST i respon **405**
(`Allow: GET, HEAD`). Per tant, no es van inventar resultats d'arxiu: la captura
retorna les files accessibles i marca `truncated: true` / `complete: false` fins
que el filtre d'històric sigui accessible. Els avisos finalitzats són una llacuna
de cobertura coneguda.

No s'ha incorporat el BOP de Lleida general ni el perfil de contractant com a
fonts del tauler municipal. Són canals oficials separats, no miralls dedicats
d'aquest tauler.

## Planejament i altres fluxos

La pàgina municipal [d'urbanisme](https://www.elpontdesuert.cat/arees-i-serveis/urbanisme-condicionament-urba-obres-i-serveis)
referencia les «Normes subsidiàries del planejament [Text refós. 2005]» i enllaça
el seu expedient del Registre de planejament urbanístic de Catalunya (RPUC):
https://dtes.gencat.cat/rpucportal/#/consulta/detallExpedient/221435. És una font
oficial i fiable de planejament; el flux normal `proyectos` conserva un registre
amb `rpuc_id=221435`, sense atribuir-li data d'aprovació ni coordenades no
verificades. La sortida de prova és `evidence/proyectos.jsonl`; manca geometria,
per tant `publication_ready: false`.

No es va verificar un registre públic de llicències atorgades (`licencias.enabled:
false`). `schedule.enabled: false` i `geocode.jitter_missing: false`.

## Validació

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_el_pont_de_suert` — 3 proves correctes: avís no urbanístic i metadades originals, recorregut de més d'una pàgina amb arxiu no accessible, i referència al dossier RPUC.
- Captura en viu mitjançant `municipio.anuncios_runner.update` amb `manifest._output_dir=evidence/`: `status=ok`, **247 files**, 2 salts de paginació, `truncated=true`; totes les files pendents de classificació.
- Captura separada del planejament: 1 registre RPUC, sense dates ni geometria inventades.
