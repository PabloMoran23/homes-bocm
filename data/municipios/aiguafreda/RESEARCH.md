# Aiguafreda — INE 08014

Verificació en viu: 2026-12-06. Lectura pública, sense autenticació ni escriptures externes.

## Anuncis municipals

- Tauler d'anuncis oficial de la seu electrónica municipal (eAdministració/esPublico Gestiona):
  https://aiguafreda.eadministracio.cat/board/ — HTTP 200. La portada municipal enllaça el mateix tauler.
  El lector compartit Gestiona recorre les pàgines Wicket de sessió i no filtra per matèria. Aquesta
  captura va visitar la pàgina inicial i no va requerir cap clic AJAX addicional (0 clics; 2 avisos).
- Llista municipal «Altres anuncis» i pàgina de detall:
  https://www.aiguafreda.cat/ajuntament/altres-anuncis — HTTP 200; un enllaç de detall publicat.
  Es va visitar la llista i el detall (2 pàgines). El detall conserva el text de l'anunci i els enllaços
  als documents municipals. Hi consta que el termini s'inicia després de l'última publicació oficial,
  amb publicació el 2026-06-26; aquesta és la data registrada.

La unió en viu va produir **3 avisos** i `anuncios_state.complete: true`. El tauler aporta títol,
URL de document, expedient, procediment i categoria originals, descripció i data de publicació:
ajuts esportius (2026-11-26; categoria Ajudes i Subvencions; expedient 1415/2026) i procés selectiu
de personal (2026-09-10; categoria Anuncis; expedient 1405/2026). El detall d'«Altres anuncis» és
una modificació del servei d'aigua; la pàgina acredita publicació el 2026-06-26 i enllaça els anuncis
del BOPB i DOGC i documents de l'expedient. Les tres files es deixen `pendiente` per a classificació
posterior.

La seu presenta la cerca del tauler però no exposa en la pàgina consultada cap enllaç d'arxiu,
històric ni paginació addicional. No s'ha trobat una rèplica municipal dedicada del tauler a seu-e.cat.
Els anuncis particulars del BOPB/DOGC enllaçats des del detall s'han conservat com a documents de
l'avís. El butlletí provincial general i el perfil de contractant són canals separats; no s'incorporen
com a feeds de tauler municipal. El tauler indexat a la portada coincideix amb l'URL de la seu.

## Planejament i cobertura de l'altre output

https://www.aiguafreda.cat/ajuntament/normativa/poum?lang=ca — pàgina municipal del POUM. La secció
«Expedients en tràmit» exposa dues modificacions puntuals amb documents, dates explícites de publicació
al BOPB (2025-03-20 i 2025-10-30) i enllaços documentals. El feed s'exporta a `proyectos.jsonl`, separat
de la captura d'anuncis. La pàgina enllaça també el POUM vigent al Registre de Planejament Urbanístic
de Catalunya:
https://dtes.gencat.cat/rpucportal/#/consulta/detallExpedient/249175

No s'ha verificat geometria associada a cadascuna de les dues modificacions; no es creen coordenades.
Per això els registres marquen `publication_ready: false`. Llicències desactivades: no s'ha verificat
un registre públic de concessions. Programació desactivada.

## Validació i evidència

- `python -m unittest municipio.test_aiguafreda`: 5 proves correctes. Inclou anunci no urbanístic,
  recorregut d'una segona pàgina del lector compartit, detecció d'enllaç «Següent» i dates explícites
  dels expedients de planejament, i conservació de la font disponible amb `truncated` quan falla l'altra.
- Captura en viu mitjançant `municipio.anuncios_runner.update`: 3 avisos, lectura completa. Evidència
  local a `evidence/anuncios.jsonl` i `evidence/anuncios_state.json`.
- Extracció en viu de projectes: 2 registres; evidència a `evidence/proyectos.jsonl`.
