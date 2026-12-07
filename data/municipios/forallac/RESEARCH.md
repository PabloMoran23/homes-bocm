# Forallac: avisos i cobertura de fonts

## Font oficial de captura

- Tauler d'anuncis de la seu electrònica: https://forallac.eadministracio.cat/board
- La fitxa de transparència municipal enllaça al mateix tauler: https://seu-e.cat/ca/web/forallac/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis
- El tauler és públic, mostra les columnes document, expedient, procediment, categoria, descripció i data de publicació, i pagina amb la petició AJAX pública de Wicket «Veure'n més». No s'aplica cap filtre per tema, categoria ni data.
- Es llegeixen les files inicials, es segueix cada pàgina de Wicket fins que el component del botó de pàgina següent és retornat ocult, i es visiten les pàgines públiques de previsualització dels documents per afegir els enllaços a les còpies descarregables. Els identificadors combinen el host de la seu i l'identificador estable del document.

## Captura local

La captura de `2026-12-06` s'ha executat amb `municipio.anuncios_runner.update` i el manifest amb `_output_dir` apuntant a `evidence/`.

- Resultat: 12 anuncis, 1 clic AJAX, 12 pàgines de document consultades; estat del tauler actual: complet.
- Estat global: `complete: false` / `truncated: true` perquè el vell tauler d'AOC encara enllaçat no proporciona l'arxiu llegible (detall a continuació).
- Dates de publicació explícites observades, en format ISO: `2025-01-30`, `2026-07-31`, `2026-10-19`, `2026-10-26`, `2026-11-09`, `2026-11-17`, `2026-11-19`, `2026-11-20`, `2026-11-23`, `2026-12-04`.
- Metadades disponibles: els 12 registres tenen expedient i descripció; procediment i categoria originals; enllaç de previsualització i una còpia adjunta descarregable per registre. El tauler no mostra data de fi.
- Categories originals: `Anuncis` (8), `Pressupost` (2), `Edictes` (1), `Ordenances i reglaments` (1). Hi ha avisos de convocatòries, pressupost, activitat, calendari fiscal, cens electoral i urbanisme; tots es conserven. La categoria no s'ha substituït per una classe editorial.
- Els 12 registres del fitxer de sortida queden marcats `clase: pendiente` pel runner compartit.
- Evidència preservada a `evidence/`: `forallac-board-page-1.html`, `forallac-board-page-2.xml`, les dotze pàgines `document-<uuid>.html`, `anuncios.jsonl` i `anuncios_state.json`.

## Arxiu antic i cobertura parcial

La portada oficial de la seu etiqueta aquest enllaç «ANTIC TAULER D'ANUNCIS / e-TAULER»: https://tauler.seu.cat/inici?idEns=1790260009. La pàgina pública retorna només l'esquelet d'una aplicació JavaScript i no conté anuncis. La ruta de dades que l'aplicació anuncia (`/api/edictes`) retorna `405 Method Not Allowed` en el mètode que demana la pròpia aplicació. Per tant, no hi ha una manera pública verificable de recórrer-ne els anuncis antics; s'ha conservat com a buit de cobertura i `truncated` és cert. S'ha comprovat l'alternativa oficial actual, el tauler de la seu anterior, i aquesta sí que lliura 12 registres llegibles. No s'han usat credencials ni s'ha intentat modificar cap contingut.

El portal de transparència descriu el mateix tauler actual, no una llista addicional. El BOP general de Girona i el perfil independent de contractant no són fonts d'aquest tauler municipal i no s'han inclòs.

## Planejament i sortida normal de projectes

Fonts municipals relacionades:

- Planejament urbanístic: https://forallac.cat/planejament-urbanistic/
- Obres i projectes en exposició pública: https://forallac.cat/obres-i-projectes-en-exposicio-publica/
- Urbanisme: https://forallac.cat/urbanisme/

Les pàgines anuncien l'inventari de planejament i els projectes sotmesos a informació pública, però les peticions públiques directes a les dues pàgines d'inventari retornen `403 Forbidden` en aquesta recerca. El tauler actual sí que conserva els avisos urbanístics capturats, però no substitueix els documents de l'inventari de projectes. `proyectos.enabled` queda desactivat fins que es pugui llegir i verificar aquest inventari; `licencias.enabled` i `schedule.enabled` també són falsos. No s'han inventat geometries ni dates.

## Proves

Executat amb `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_forallac`: 2 proves aprovades, incloent-hi un avís no urbanístic i la paginació Wicket.
