# Bàscara: fonts i cobertura

## Fonts oficials verificades

- Tauler municipal dedicat: [Edictes de l'Ajuntament de Bàscara](https://bascara.cat/seu-electronica/edictes/). La pàgina publica els avisos vigents com a enllaços a documents individuals del BOP de Girona. Es conserva cada avís visible, de qualsevol tema. La pàgina consultada exposa 10 documents i no mostra paginació, enllaç d'arxiu ni cerca històrica; per això la captura cobreix només els avisos visibles en aquesta pàgina. No s'incorpora el BOP general ni el perfil de contractant com a fonts separades.
- Fitxa de la [Seu electrònica a seu-e.cat](https://seu-e.cat/ca/web/bascara) enllaça el mateix Tauler d'edictes; no s'hi ha trobat un segon tauler municipal amb arxiu públic diferent.
- L'Ajuntament publica [Urbanisme i Medi Ambient](https://bascara.cat/urbanisme-i-medi-ambient/) amb documents del POUM, modificacions puntuals i projectes d'urbanització/reparcel·lació. És la font per a `proyectos`; els documents es desen amb els enllaços oficials, sense coordenades ni dates deduïdes.
- Font complementària oficial de planejament: [Registre de planejament urbanístic de Catalunya (RPUC)](https://territori.gencat.cat/ca/06_territori_i_urbanisme/urbanisme/registre_de_planejament_urbanistic_de_catalunya_intern/), que permet consultar els instruments i documents per municipi. No s'ha identificat un feed/exportació estable específic per Bàscara per automatitzar-lo en aquesta adaptació.

## Captura i cobertura

La captura de validació s'ha executat amb `municipio.anuncios_runner.update` i el directori de sortida local `evidence/`. Resultat: 10 avisos, 0 pàgines addicionals, `truncated=false` (la pàgina exposada no anuncia continuació). La captura de projectes ha retornat 11 documents de planejament/projectes. Les respostes HTML de les dues fonts i les dades capturades s'han preservat a `evidence/`. La pàgina no publica dates de publicació individuals: els valors de `fecha_publicacion` i `fecha_fin` queden buits. Es preserven títol, URL del PDF i, quan apareix a la línia d'edicte, exercici, número BOP i número d'edicte. Categoria, procediment i expedient no apareixen estructurats a la font.

La prova de captura inclou avisos de personal i normatius i no aplica filtres temàtics. La pàgina municipal actual no ofereix paginació ni arxiu visible; per tant no s'afirma cobertura històrica més enllà de la seva llista exposada. No s'han observat fallades en la lectura live.
