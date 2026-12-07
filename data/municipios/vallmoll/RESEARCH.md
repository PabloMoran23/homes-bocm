# Vallmoll — INE 43160

Investigació i captura en viu: 2026-12-06.

## Fonts i cobertura d'anuncis

- Tabló oficial de la seu electrònica Gestiona: https://vallmoll.sedelectronica.es/board/
  Resposta pública HTTP 200. La lectura amb el lector compartit va obtenir 2
  registres en una pàgina, sense «Mostrar més» (clicks: 0, truncated: false).
  No s'hi va trobar un arxiu d'anuncis separat. Es conserven títol, expedient,
  procediment, categoria original, descripció, data de publicació i URL de
  previsualització quan la font els ofereix.
- Arxiu municipal de notícies i publicacions: https://www.vallmoll.cat/noticies
  És una llista paginada publicada pel mateix Ajuntament, amb categories com
  subvencions, oferta pública d'ocupació, urbanisme, normativa i contractació.
  Es van recórrer les 23 pàgines de l'arxiu (paràmetre final page=22) i les
  224 pàgines d'article enllaçades. No s'han aplicat filtres per títol, tema,
  categoria ni data. De cada article es preserven títol, data publicada, categoria,
  resum, URL i enllaços a documents associats. 108 articles exposaven adjunts;
  se'n van recollir 194 URL absolutes. Les dates disponibles van de 2017-12-13
  a 2026-12-03; les categories buides de la font també es conserven buides.
- Un article municipal de l'expedient 441/2026 és el mirall de l'anunci Gestiona
  sobre la instal·lació fotovoltaica. S'ha deduplicat per l'expedient que figura
  al nom del PDF oficial i s'han guardat al mateix registre l'URL de l'article,
  la seva data 2026-11-17, categoria, resum i adjunts. La data del tauler,
  2026-11-11, es manté com a fecha_publicacion del registre original.

Resultat en la captura: **225 registres únics** (224 articles municipals més
2 registres del tauler, menys el mirall duplicat). anuncios_state.json declara
complete: true; no es van detectar pàgines repetides, límits ni errors de
lectura. L'arxiu conté publicacions municipals generals a més d'anuncis formals;
es conserven totes les entrades perquè les categories de la font poden incloure
anuncis públics de qualsevol matèria.

El portal de transparència també presenta l'apartat «Tauler d'edictes i anuncis»:
https://seu-e.cat/ca/web/vallmoll/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis
La pàgina és accessible, però només explica que l'apartat dona accés als edictes
i procediments en tràmit; no exposava registres ni enllaç a un segon llistat. El
tauler Gestiona és l'enllaç operatiu de la seu. No s'han incorporat el BOPT general
ni el perfil de contractant independent, que són serveis diferents del tauler
municipal.

## Planejament i altres sortides

La pàgina de transparència de planejament
https://seu-e.cat/ca/web/vallmoll/govern-obert-i-transparencia/accio-de-govern-i-normativa/urbanisme/planejament-urbanistic
enllaça amb el Registre de Planejament Urbanístic de Catalunya
https://dtes.gencat.cat/rpucportal/AppJava/cercaExpedient.do?reqCode=cerca&municipiSel=43160
i amb el Mapa Urbanístic de Catalunya
http://dtes.gencat.cat/muc-visor/AppJava/home.do?municipi=43160&set-locale=ca .
La consulta RPUC redirigeix a una aplicació Angular sense resultats en l'HTML
públic inicial; la cerca REST provada va respondre HTTP 500. No s'ha verificat
un feed de projectes reutilitzable, per això proyectos.enabled: false. La
documentació urbanística que apareix a les publicacions municipals queda dins de
la captura d'anuncis i no es transforma en projectes.

No s'ha verificat un registre públic de llicències concedides. Per això
licencias.enabled: false, schedule.enabled: false i
geocode.jitter_missing: false.

## Validació i evidència

- python -m unittest municipio.test_vallmoll: 5 proves correctes, incloent-hi
  un anunci d'ocupació pública, paginació, metadades originals i deduplicació del
  mirall.
- Captura en viu mitjançant municipio.anuncios_runner.update amb
  manifest._output_dir apuntant a
  /home/pablo/.local/state/homes-luna-municipios/jobs/vallmoll/1/workspace/evidence/.
  Evidència: anuncios.jsonl (225 registres) i anuncios_state.json
  (complete: true, clicks: 23, rows: 225).
- La pàgina municipal HTTPS va presentar una cadena de certificat que el trust
  store local no reconeixia. El contingut es va llegir anònimament amb HTTPS i
  verificació TLS desactivada només per aquesta font pública; no s'han usat
  credencials, escrit dades ni accedit a serveis externs de manera autenticada.
