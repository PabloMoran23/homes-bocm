# Ullà — INE 17204

Verificació i captura en viu: 2026-12-06.

## Fonts consultades i cobertura

- [Tauler d'anuncis municipal](https://ajulla.org/seu-electronica/tauler-danuncis-2/): HTTP 200, una pàgina. Publica l'exposició IFLEX amb documents annexos i diversos edictes individuals enllaçats. La pàgina no exposa controls de paginació. Captura: 10 entrades enllaçades; 1 expedient IFLEX amb 13 adjunts i 9 anuncis/documentos individuals. Sense dates ni expedient visible per a aquestes entrades.
- [Edictes de l'Ajuntament](https://ajulla.org/seu-electronica/edictes/): HTTP 200, una pàgina amb sis edictes arxivats amb data i un feed DDGI incrustat. El feed conté 30 publicacions del BOP relacionades amb Ullà, inclòs un anunci del Departament d'Empresa i Treball que cita l'Ajuntament; tots es conserven, sense filtres temàtics. Total d'aquesta pàgina: 36 registres. Les sis dates explícites s'han normalitzat: 2021-02-04, 2021-06-10 (3 registres) i 2021-07-29 (2). Els elements BOP exposem exercici/número de butlletí/número d'edicte al text d'origen, però no una data ISO; es deixen les dates buides.
- [Seu-e d'Ullà](https://seu-e.cat/ca/web/ulla/seu-electronica) enllaça el tauler e-TAULER d'AOC `https://tauler.seu.cat/inici.do?idens=1720440003`. La URL respon amb una carcassa SPA buida; no es van obtenir registres de l'aplicació ni es va intentar accés autenticat. Es conserva com a cobertura parcial (`truncated: true`) i es captura la font municipal alternativa verificable anterior.
- [Edictes BOP del web municipal](https://ajulla.org/seu-electronica/edictes/) és la rèplica municipal filtrada; no s'incorpora el BOP provincial general. El [perfil de contractant](https://seu-e.cat/ca/web/ulla/seu-electronica) és un servei separat i no forma part del tauler municipal.

## Resultat i metadades

Captura mitjançant `municipio.anuncios_runner.update` amb `manifest._output_dir` apuntant a `evidence/`: **46 registres**, pàgines consultades 2 (tauler i edictes), sense paginació observada; estat `complete: false` pel buit d'e-TAULER. Evidència serialitzada a `evidence/anuncios.jsonl` i `evidence/anuncios_state.json`. Cada fila manté títol, URL del document quan hi és, adjunts i text extret; els camps categoria, procediment i expedient estructurat queden buits si la font no els presenta com a metadades. Les dates disponibles es preserven; no es dedueixen dates de números de BOP ni data d'avui.

Els registres nous queden `clase: pendiente` per al pipeline. La pàgina d'urbanisme de la seu enllaça ordenances municipals i el [Registre de Planejament Urbanístic de Catalunya](http://ptop.gencat.cat/rpucportal/inici/ca/index.html), però no s'ha verificat un inventari/feed municipal de projectes de planejament actualitzable amb registres identificables. Per tant `proyectos.enabled: false`; no es confon un arxiu d'ordenances amb un feed de projectes. Llicències desactivades; sense coordenades inventades.

## Validació

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_ulla -v`: 3 proves correctes, incloent anunci no urbanístic i identitats distintes en pàgines simulades. La captura en viu retorna 46 avisos amb truncament indicat per l'aplicació e-TAULER no llegible.
