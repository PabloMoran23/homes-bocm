# Artesa de Lleida: fonts municipals

Recerca i captura verificades el **2026-12-06**. No s'han aplicat filtres per
assumpte, categoria ni antiguitat. Les entrades noves queden `pendiente` per a
classificació posterior.

## Taulers oficials capturats

1. **Tauler d'anuncis Gestiona de la Seu municipal**  
   Entrada: <https://artesadelleida.eadministracio.cat/board/>.  
   S'ha llegit amb `municipio.gestiona_board.read_board`, el lector compartit.
   La resposta va validar el tauler oficial i el seu missatge de llista buida:
   0 avisos, 0 clics de paginació, lectura completa. La pàgina d'informació de
   la seu ha tingut redireccions, però l'accés directe a `/board/` ha funcionat.

2. **e-TAULER de l'AOC, enllaçat des del web oficial de l'Ajuntament**  
   Pàgina municipal de tràmits i enllaç al Tauler Electrònic:
   <https://artesalleida.ddl.net/tramits/tauler-electronic>. El portal és un
   mirall oficial municipal allotjat per la Diputació de Lleida.  
   Tauler públic: <https://tauler.seu-e.cat/inici?idEns=2503340003>. L'API
   pública del mateix tauler exposa el llistat i l'arxiu; s'han recorregut les
   pàgines `page=0` a `page=10`, 10 entrades per pàgina i 2 a l'última (102
   registres totals). S'han consultat també els 102 detalls d'anunci i els 102
   punts d'informació de documents que hi enllaça el servei. Cap error, bucle,
   límit ni discrepància de total; el resultat del runner és `complete: true`.

   La lectura ha trobat **102 avisos**: 100 amb estat original `HISTORIC` i 2
   amb estat `ACTIU`. Rang de dates de publicació acreditades: `2015-12-07` a
   `2026-11-13`. Hi ha data de publicació, títol, descripció, categoria i
   concepte de classificació originals en els 102; data de retirada en 100;
   documents adjunts en 102. La font no proporciona expedient ni referències
   relacionades en aquests registres. Les URLs dels adjunts apunten al punt
   públic estable de consulta de l'AOC, que resol el document en descarregar-lo.

Evidència de la resposta de llista preservada a `evidence/tauler_pages.json`.
La captura del pipeline, amb les files i l'estat, és a `evidence/anuncios.jsonl`
i `evidence/anuncios_state.json`.

## Altres feeds i límits d'abast

- El web municipal enllaça el Perfil del Contractant i la plataforma de
  contractació pública; és un servei de contractació separat i no s'afegeix al
  tauler municipal. El Butlletí Oficial de la Província de Lleida és una
  publicació provincial general, no un arxiu dedicat d'aquest tauler. Aquests
  enllaços poden ser útils per a recerques addicionals, però no formen part
  d'aquesta captura municipal.
- El portal municipal publica normativa i informació urbanística estàtica i
  enllaça visors cartogràfics. No s'ha verificat un feed fiable d'expedients o
  modificacions de planejament per capturar com a sortida de projectes;
  `proyectos.enabled` és `false` per aquest motiu.
- No s'ha verificat un registre públic fiable de llicències atorgades.
  `licencias.enabled` i `schedule.enabled` són `false`; `geocode.jitter_missing`
  és `false`.
