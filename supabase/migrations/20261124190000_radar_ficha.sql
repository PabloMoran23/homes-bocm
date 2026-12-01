-- Radar: búsqueda de operaciones urbanísticas en todo el catálogo y registro
-- de cambios para avisar a clientes, consultados directamente en Supabase.
--
-- homes.radar_ficha guarda por expediente solo lo necesario para filtrar,
-- ordenar y detectar cambios: zona, etapa, instrumento, usos, tamaño, último
-- hito y marcas de calidad. Se deriva de la investigación vigente (datos
-- publicables de homes.proyecto_dato_extra) y del expediente. Es una vista
-- materializada porque la derivación tarda minutos. Los textos que muestra la
-- tarjeta (resumen, promotor, enlaces) se leen de las tablas de origen al
-- construir cada página.
--
-- homes.refresh_radar_ficha() la recalcula cada tres horas con pg_cron y anota
-- en homes.radar_evento lo que cambió desde la vez anterior (homes.radar_estado).
-- Si cambian las reglas de derivación, sube la columna `reglas` de la vista: el
-- siguiente refresco rehace la referencia sin generar eventos.

-- Fechas de texto heterogéneas (AAAA-MM-DD o DD/MM/AAAA). Un valor inválido
-- devuelve NULL en lugar de abortar el refresco.
CREATE OR REPLACE FUNCTION homes.radar_fecha(p_text text)
RETURNS date
LANGUAGE plpgsql
IMMUTABLE
SET search_path = pg_catalog
AS $$
BEGIN
  IF p_text ~ '^\d{4}-\d{2}-\d{2}' THEN
    RETURN left(p_text, 10)::date;
  ELSIF p_text ~ '^\d{1,2}/\d{1,2}/\d{4}$' THEN
    RETURN to_date(p_text, 'DD/MM/YYYY');
  END IF;
  RETURN NULL;
EXCEPTION WHEN others THEN
  RETURN NULL;
END;
$$;

-- homes.municipio.provincia mezcla nombres de municipio, islas y variantes
-- («Aldeatejada (Salamanca)», «Gijón/Xixón»). Provincia oficial por municipio,
-- cruzada con el nomenclátor del snapshot nacional y revisada a mano.
CREATE TABLE IF NOT EXISTS homes.radar_municipio_provincia (
  slug text PRIMARY KEY,
  provincia text NOT NULL
);
REVOKE ALL ON homes.radar_municipio_provincia FROM PUBLIC, anon, authenticated;

INSERT INTO homes.radar_municipio_provincia (slug, provincia) VALUES
  ('a-coruna', 'A Coruña'),
  ('abades', 'Segovia'),
  ('adeje', 'Santa Cruz de Tenerife'),
  ('ademuz', 'Valencia'),
  ('ador', 'Valencia'),
  ('aguilafuente', 'Segovia'),
  ('aguilar-de-campoo', 'Palencia'),
  ('aguilas', 'Murcia'),
  ('aguimes', 'Las Palmas'),
  ('agullent', 'Valencia'),
  ('ajalvir', 'Madrid'),
  ('alaejos', 'Valladolid'),
  ('alaquas', 'Valencia'),
  ('alba-de-tormes', 'Salamanca'),
  ('albacete', 'Albacete'),
  ('albaida', 'Valencia'),
  ('albaida-del-aljarafe', 'Sevilla'),
  ('albal', 'Valencia'),
  ('albalat-dels-sorells', 'Valencia'),
  ('alberic', 'Valencia'),
  ('alboraya', 'Valencia'),
  ('albunol', 'Granada'),
  ('alcala-de-guadaira', 'Sevilla'),
  ('alcala-de-henares', 'Madrid'),
  ('alcala-de-xivert', 'Castellón'),
  ('alcantarilla', 'Murcia'),
  ('alcaucin', 'Málaga'),
  ('alcazar-de-san-juan', 'Ciudad Real'),
  ('alcobendas', 'Madrid'),
  ('alcorcon', 'Madrid'),
  ('alcoy', 'Alicante'),
  ('aldaia', 'Valencia'),
  ('aldea-del-fresno', 'Madrid'),
  ('aldeatejada', 'Salamanca'),
  ('aldeavieja-de-tormes', 'Salamanca'),
  ('alfafar', 'Valencia'),
  ('alfara-del-patriarca', 'Valencia'),
  ('alfarb', 'Valencia'),
  ('alfarnate', 'Málaga'),
  ('alfarrasi', 'Valencia'),
  ('algarrobo', 'Málaga'),
  ('algatocin', 'Málaga'),
  ('algeciras', 'Cádiz'),
  ('algemesi', 'Valencia'),
  ('algete', 'Madrid'),
  ('algodonales', 'Cádiz'),
  ('alhama-de-granada', 'Granada'),
  ('alhaurin-de-la-torre', 'Málaga'),
  ('alhaurin-el-grande', 'Málaga'),
  ('alhendin', 'Granada'),
  ('alicante', 'Alicante'),
  ('aljaraque', 'Huelva'),
  ('almassera', 'Valencia'),
  ('almazan', 'Soria'),
  ('almendralejo', 'Badajoz'),
  ('almensilla', 'Sevilla'),
  ('almeria', 'Almería'),
  ('almoines', 'Valencia'),
  ('almonaster-la-real', 'Huelva'),
  ('almonte', 'Huelva'),
  ('almunecar', 'Granada'),
  ('alpedrete', 'Madrid'),
  ('altea', 'Alicante'),
  ('ambite', 'Madrid'),
  ('ames', 'A Coruña'),
  ('anchuelo-y-villalbilla', 'Madrid'),
  ('andujar', 'Jaén'),
  ('anora', 'Córdoba'),
  ('antas', 'Almería'),
  ('aracena', 'Huelva'),
  ('arafo', 'Santa Cruz de Tenerife'),
  ('arahal', 'Sevilla'),
  ('aranda-de-duero', 'Burgos'),
  ('aranjuez', 'Madrid'),
  ('arcabuey', 'Jaén'),
  ('arcenillas', 'Zamora'),
  ('archidona', 'Málaga'),
  ('arcos-de-la-frontera', 'Cádiz'),
  ('arcos-de-la-llana', 'Burgos'),
  ('arenas-de-san-pedro', 'Ávila'),
  ('arganda-del-rey', 'Madrid'),
  ('arjona', 'Jaén'),
  ('armilla', 'Granada'),
  ('arona', 'Santa Cruz de Tenerife'),
  ('arrecife', 'Las Palmas'),
  ('arroyo-de-la-encomienda', 'Valladolid'),
  ('arroyomolinos', 'Madrid'),
  ('arteixo', 'A Coruña'),
  ('arucas', 'Las Palmas'),
  ('aspe', 'Alicante'),
  ('astorga', 'León'),
  ('asturianos', 'Zamora'),
  ('atarfe', 'Granada'),
  ('avila', 'Ávila'),
  ('aviles', 'Asturias'),
  ('ayamonte', 'Huelva'),
  ('ayllon', 'Segovia'),
  ('aznalcazar', 'Sevilla'),
  ('aznalcollar', 'Sevilla'),
  ('azuqueca-de-henares', 'Guadalajara'),
  ('babilafuente', 'Salamanca'),
  ('badajoz', 'Badajoz'),
  ('badalona', 'Barcelona'),
  ('baeza', 'Jaén'),
  ('baltanas', 'Palencia'),
  ('barakaldo', 'Bizkaia'),
  ('barbate', 'Cádiz'),
  ('barbera-del-valles', 'Barcelona'),
  ('barcelona', 'Barcelona'),
  ('barlovento', 'Santa Cruz de Tenerife'),
  ('barxeta', 'Valencia'),
  ('basauri', 'Bizkaia'),
  ('batres', 'Madrid'),
  ('baza', 'Granada'),
  ('beas-de-segura', 'Jaén'),
  ('becerril-de-la-sierra', 'Madrid'),
  ('bejar', 'Salamanca'),
  ('bembibre', 'León'),
  ('benaguasil', 'Valencia'),
  ('benalmadena', 'Málaga'),
  ('benameji', 'Córdoba'),
  ('benavente', 'Zamora'),
  ('benicarlo', 'Castellón'),
  ('benicarlo-vinaros-benijofar', 'Alicante'),
  ('benicasim', 'Castellón'),
  ('benidorm', 'Alicante'),
  ('benifaio-sagunt-i-xabia', 'Valencia'),
  ('beniganim', 'Valencia'),
  ('benissa', 'Alicante'),
  ('benissano', 'Valencia'),
  ('berja', 'Almería'),
  ('bernuy-de-porreros', 'Segovia'),
  ('berzosa-del-lozoya', 'Madrid'),
  ('betxi', 'Castellón'),
  ('bigastro', 'Alicante'),
  ('bilbao', 'Bizkaia'),
  ('blanes', 'Girona'),
  ('boadilla', 'Madrid'),
  ('boadilla-del-monte', 'Madrid'),
  ('bocairent', 'Valencia'),
  ('boecillo', 'Valladolid'),
  ('bollullos-de-la-mitacion', 'Sevilla'),
  ('bollullos-par-del-condado', 'Huelva'),
  ('bonar', 'León'),
  ('bonares', 'Huelva'),
  ('bonilla-de-la-sierra', 'Ávila'),
  ('bornos', 'Cádiz'),
  ('borriana', 'Castellón'),
  ('braojos-de-la-sierra', 'Madrid'),
  ('brea-de-tajo', 'Madrid'),
  ('briviesca', 'Burgos'),
  ('brunete', 'Madrid'),
  ('buenamadre', 'Salamanca'),
  ('buenavista-del-norte', 'Santa Cruz de Tenerife'),
  ('buitrago-del-lozoya', 'Madrid'),
  ('bunol', 'Valencia'),
  ('burgos', 'Burgos'),
  ('burjassot', 'Valencia'),
  ('burriana', 'Castellón'),
  ('bustarviejo', 'Madrid'),
  ('cabanillas-de-la-sierra', 'Madrid'),
  ('cabezuela', 'Segovia'),
  ('cabrerizos', 'Salamanca'),
  ('cabrillanes', 'León'),
  ('caceres', 'Cáceres'),
  ('cadalso-de-los-vidrios', 'Madrid'),
  ('cadiz', 'Cádiz'),
  ('calafell', 'Tarragona'),
  ('callosa-de-segura', 'Alicante'),
  ('calp', 'Alicante'),
  ('calvarrasa-de-abajo', 'Salamanca'),
  ('calvia', 'Illes Balears'),
  ('camargo', 'Cantabria'),
  ('camarma-de-esteruelas', 'Madrid'),
  ('cambrils', 'Tarragona'),
  ('campo-real', 'Madrid'),
  ('camponaraya', 'León'),
  ('canals', 'Valencia'),
  ('candelaria', 'Santa Cruz de Tenerife'),
  ('candelario', 'Salamanca'),
  ('candeleda', 'Ávila'),
  ('canencia', 'Madrid'),
  ('canencia-de-la-sierra', 'Madrid'),
  ('cangas-de-onis', 'Asturias'),
  ('canillas-de-albaida', 'Málaga'),
  ('cantalejo', 'Segovia'),
  ('cantaracillo', 'Salamanca'),
  ('carataunas', 'Granada'),
  ('carballo', 'A Coruña'),
  ('carbonero-el-mayor', 'Segovia'),
  ('carcabuey', 'Córdoba'),
  ('cardenajimeno', 'Burgos'),
  ('cardenosa', 'Ávila'),
  ('carmona', 'Sevilla'),
  ('carracedelo', 'León'),
  ('carrascal-de-barregas', 'Salamanca'),
  ('carratraca', 'Málaga'),
  ('carreno', 'Asturias'),
  ('cartagena', 'Murcia'),
  ('cartama', 'Málaga'),
  ('cartaya', 'Huelva'),
  ('casarrubuelos', 'Madrid'),
  ('casavieja', 'Ávila'),
  ('castellanos-de-castro', 'Burgos'),
  ('castellanos-de-moriscos', 'Salamanca'),
  ('castellar', 'Cádiz'),
  ('castellar-de-la-frontera', 'Cádiz'),
  ('castelldefels', 'Barcelona'),
  ('castello-de-la-plana', 'Castellón'),
  ('castello-de-rugat', 'Valencia'),
  ('castellon', 'Castellón'),
  ('castellon-de-la-plana', 'Castellón'),
  ('castillejo-de-martin-viejo', 'Salamanca'),
  ('castillo-de-locubin', 'Jaén'),
  ('castrillo-de-la-vega', 'Burgos'),
  ('castrillo-de-riopisuerga', 'Burgos'),
  ('castrillo-del-val', 'Burgos'),
  ('castro-urdiales', 'Cantabria'),
  ('catarroja', 'Valencia'),
  ('cebreros', 'Ávila'),
  ('cenicientos', 'Madrid'),
  ('cerceda', 'A Coruña'),
  ('cercedilla', 'Madrid'),
  ('cerdanyola-del-valles', 'Barcelona'),
  ('cervera-de-buitrago', 'Madrid'),
  ('chapineria', 'Madrid'),
  ('chauchina', 'Granada'),
  ('chiclana-de-la-frontera', 'Cádiz'),
  ('chinchon', 'Madrid'),
  ('chiva', 'Valencia'),
  ('churriana-de-la-vega', 'Granada'),
  ('cidones', 'Soria'),
  ('ciempozuelos', 'Madrid'),
  ('cieza', 'Murcia'),
  ('cigales', 'Valladolid'),
  ('cimanes-del-tejar', 'León'),
  ('ciudad-real', 'Ciudad Real'),
  ('ciudad-rodrigo', 'Salamanca'),
  ('ciutadella-de-menorca', 'Illes Balears'),
  ('cobena', 'Madrid'),
  ('coin', 'Málaga'),
  ('collado-mediano', 'Madrid'),
  ('collado-villalba', 'Madrid'),
  ('colmenar-de-oreja', 'Madrid'),
  ('colmenar-del-arroyo', 'Madrid'),
  ('colmenar-viejo', 'Madrid'),
  ('colmenarejo', 'Madrid'),
  ('colunga', 'Asturias'),
  ('competa', 'Málaga'),
  ('condado-de-trevino', 'Burgos'),
  ('conil-de-la-frontera', 'Cádiz'),
  ('corbera', 'Valencia'),
  ('cordoba', 'Córdoba'),
  ('coria-del-rio', 'Sevilla'),
  ('cornella-de-llobregat', 'Barcelona'),
  ('corpa', 'Madrid'),
  ('cortes-de-la-frontera', 'Málaga'),
  ('corullon', 'León'),
  ('coslada', 'Madrid'),
  ('covarrubias', 'Burgos'),
  ('crevillent', 'Alicante'),
  ('cubas-de-la-sagra', 'Madrid'),
  ('cubillos-del-sil', 'León'),
  ('cudillero', 'Asturias'),
  ('cuellar', 'Segovia'),
  ('cuenca', 'Cuenca'),
  ('cuevas-del-valle', 'Ávila'),
  ('cullera', 'Valencia'),
  ('culleredo', 'A Coruña'),
  ('daganzo-de-arriba', 'Madrid'),
  ('denia', 'Alicante'),
  ('don-benito', 'Badajoz'),
  ('doninos', 'Salamanca'),
  ('dos-hermanas', 'Sevilla'),
  ('dozon', 'Pontevedra'),
  ('duenas', 'Palencia'),
  ('durango', 'Bizkaia'),
  ('ecija', 'Sevilla'),
  ('eivissa', 'Illes Balears'),
  ('el-alamo', 'Madrid'),
  ('el-arenal', 'Ávila'),
  ('el-atazar', 'Madrid'),
  ('el-barraco', 'Ávila'),
  ('el-berrueco', 'Madrid'),
  ('el-boalo', 'Madrid'),
  ('el-boalo-cerceda-mataelpino', 'Madrid'),
  ('el-campello', 'Alicante'),
  ('el-campillo', 'Valladolid'),
  ('el-coronil', 'Sevilla'),
  ('el-cubo-de-don-sancho', 'Salamanca'),
  ('el-ejido', 'Almería'),
  ('el-escorial', 'Madrid'),
  ('el-espinar', 'Segovia'),
  ('el-fresno', 'Ávila'),
  ('el-molar', 'Madrid'),
  ('el-palmar-de-troya', 'Sevilla'),
  ('el-paso', 'Santa Cruz de Tenerife'),
  ('el-pedroso', 'Sevilla'),
  ('el-pinar', 'Santa Cruz de Tenerife'),
  ('el-prat-de-llobregat', 'Barcelona'),
  ('el-puerto-de-santa-maria', 'Cádiz'),
  ('el-puig-de-santa-maria', 'Valencia'),
  ('el-real-de-gandia', 'Valencia'),
  ('el-real-sitio-de-san-ildefonso', 'Segovia'),
  ('el-rosario', 'Santa Cruz de Tenerife'),
  ('el-saucejo', 'Sevilla'),
  ('el-sauzal', 'Santa Cruz de Tenerife'),
  ('el-tanque', 'Santa Cruz de Tenerife'),
  ('el-vellon', 'Madrid'),
  ('el-vendrell', 'Tarragona'),
  ('el-verger', 'Alicante'),
  ('el-viso', 'Córdoba'),
  ('elche', 'Alicante'),
  ('elche-elx', 'Alicante'),
  ('elda', 'Alicante'),
  ('elx', 'Alicante'),
  ('encinas-de-arriba', 'Salamanca'),
  ('enguera', 'Valencia'),
  ('errenteria', 'Gipuzkoa'),
  ('escacena-del-campo', 'Huelva'),
  ('escurial-de-la-sierra', 'Salamanca'),
  ('espartinas', 'Sevilla'),
  ('espeja', 'Salamanca'),
  ('espinosa-de-los-monteros', 'Burgos'),
  ('esplugues-de-llobregat', 'Barcelona'),
  ('estepona', 'Málaga'),
  ('estivella', 'Valencia'),
  ('estremera', 'Madrid'),
  ('fabero', 'León'),
  ('fernan-nunez', 'Córdoba'),
  ('figueres', 'Girona'),
  ('finestrat', 'Alicante'),
  ('fresnedillas-de-la-oliva', 'Madrid'),
  ('fresno-de-cantespino', 'Segovia'),
  ('fresno-de-la-ribera', 'Zamora'),
  ('fresno-de-la-vega', 'León'),
  ('fresno-del-torote', 'Madrid'),
  ('frigiliana', 'Málaga'),
  ('fromista', 'Palencia'),
  ('fuengirola', 'Málaga'),
  ('fuenlabrada', 'Madrid'),
  ('fuensaldana', 'Valladolid'),
  ('fuente-de-piedra', 'Málaga'),
  ('fuente-el-saz-de-jarama', 'Madrid'),
  ('fuente-palmera', 'Córdoba'),
  ('fuentes-de-onoro', 'Salamanca'),
  ('fuentes-de-valdepero', 'Palencia'),
  ('fuentiduena-de-tajo', 'Madrid'),
  ('galapagar', 'Madrid'),
  ('galdar', 'Las Palmas'),
  ('galende', 'Zamora'),
  ('gandia', 'Valencia'),
  ('garachico', 'Santa Cruz de Tenerife'),
  ('garcirrey', 'Salamanca'),
  ('garganta-de-los-montes', 'Madrid'),
  ('gargantilla-del-lozoya', 'Madrid'),
  ('gargantilla-del-lozoya-y-pinilla-de-buitrago', 'Madrid'),
  ('garrafe-de-torio', 'León'),
  ('garray', 'Soria'),
  ('gascones', 'Madrid'),
  ('gata-de-gorgos', 'Alicante'),
  ('gava', 'Barcelona'),
  ('gavilanes', 'Ávila'),
  ('geria', 'Valladolid'),
  ('getafe', 'Madrid'),
  ('getxo', 'Bizkaia'),
  ('gijon', 'Asturias'),
  ('gijon-xixon', 'Asturias'),
  ('gijon-y-lugones-siero', 'Asturias'),
  ('girona', 'Girona'),
  ('golmayo', 'Soria'),
  ('gomecello', 'Salamanca'),
  ('gomezserracin', 'Segovia'),
  ('gozon', 'Asturias'),
  ('grado', 'Asturias'),
  ('granada', 'Granada'),
  ('granadilla-de-abona', 'Santa Cruz de Tenerife'),
  ('granja-de-moreruela', 'Zamora'),
  ('granollers', 'Barcelona'),
  ('grinon', 'Madrid'),
  ('guadalajara', 'Guadalajara'),
  ('guadalcanal', 'Sevilla'),
  ('guadalix-de-la-sierra', 'Madrid'),
  ('guadarrama', 'Madrid'),
  ('guadix', 'Granada'),
  ('guardamar-de-la-safor', 'Valencia'),
  ('guardo', 'Palencia'),
  ('guarroman', 'Jaén'),
  ('guia-de-isora', 'Santa Cruz de Tenerife'),
  ('guijuelo', 'Salamanca'),
  ('guimar', 'Santa Cruz de Tenerife'),
  ('haria', 'Las Palmas'),
  ('hellin', 'Albacete'),
  ('herrera-de-duero', 'Valladolid'),
  ('herrera-de-pisuerga', 'Palencia'),
  ('higuera-de-las-duenas', 'Ávila'),
  ('higueruelas', 'Valencia'),
  ('horcajo-de-la-sierra', 'Madrid'),
  ('horcajuelo-de-la-sierra', 'Madrid'),
  ('hospital-de-orbigo', 'León'),
  ('hoyo-de-manzanares', 'Madrid'),
  ('huelva', 'Huelva'),
  ('huercal-de-almeria', 'Almería'),
  ('huermeces', 'Burgos'),
  ('huerta-de-rey', 'Burgos'),
  ('huerta-del-rey', 'Burgos'),
  ('huesca', 'Huesca'),
  ('huescar', 'Granada'),
  ('huetor-tajar', 'Granada'),
  ('humanes-de-madrid', 'Madrid'),
  ('humes-de-madrid', 'Madrid'),
  ('icod-de-los-vinos', 'Santa Cruz de Tenerife'),
  ('igualada', 'Barcelona'),
  ('illescas', 'Toledo'),
  ('inca', 'Illes Balears'),
  ('ingenio', 'Las Palmas'),
  ('ituero-y-lama', 'Segovia'),
  ('jabugo', 'Huelva'),
  ('jaen', 'Jaén'),
  ('javea', 'Alicante'),
  ('jerez-de-la-frontera', 'Cádiz'),
  ('juzbado', 'Salamanca'),
  ('juzcar', 'Málaga'),
  ('l-alcora', 'Castellón'),
  ('l-alcudia', 'Valencia'),
  ('l-alfas-del-pi', 'Alicante'),
  ('l-hospitalet-de-llobregat', 'Barcelona'),
  ('l-olleria', 'Valencia'),
  ('la-acebeda', 'Madrid'),
  ('la-adrada', 'Ávila'),
  ('la-alberca', 'Salamanca'),
  ('la-cabrera', 'Madrid'),
  ('la-carlota', 'Córdoba'),
  ('la-cisterniga', 'Valladolid'),
  ('la-colilla', 'Ávila'),
  ('la-fregeneda', 'Salamanca'),
  ('la-guancha', 'Santa Cruz de Tenerife'),
  ('la-hiniesta', 'Zamora'),
  ('la-hiruela', 'Madrid'),
  ('la-horra', 'Burgos'),
  ('la-hoya', 'Salamanca'),
  ('la-linea-de-la-concepcion', 'Cádiz'),
  ('la-llosa-de-ranes', 'Valencia'),
  ('la-losa', 'Segovia'),
  ('la-matanza-de-acentejo', 'Santa Cruz de Tenerife'),
  ('la-oliva', 'Las Palmas'),
  ('la-orotava', 'Santa Cruz de Tenerife'),
  ('la-palma', 'Santa Cruz de Tenerife'),
  ('la-palma-del-condado', 'Huelva'),
  ('la-pobla-de-farnals', 'Valencia'),
  ('la-pobla-de-vallbona', 'Valencia'),
  ('la-pradera-de-navalhorno', 'Segovia'),
  ('la-puebla-de-cazalla', 'Sevilla'),
  ('la-puebla-de-los-infantes', 'Sevilla'),
  ('la-rinconada', 'Sevilla'),
  ('la-robla', 'León'),
  ('la-roda-de-andalucia', 'Sevilla'),
  ('la-torre', 'Ávila'),
  ('la-vall-d-uixo', 'Castellón'),
  ('la-vall-duixo', 'Castellón'),
  ('la-victoria-de-acentejo', 'Santa Cruz de Tenerife'),
  ('la-vila-joiosa', 'Alicante'),
  ('lachar', 'Granada'),
  ('laguna-de-duero', 'Valladolid'),
  ('lalcudia', 'Valencia'),
  ('langa-de-duero', 'Soria'),
  ('langreo', 'Asturias'),
  ('lanzahita', 'Ávila'),
  ('las-casas-del-conde', 'Salamanca'),
  ('las-gabias', 'Granada'),
  ('las-navas-de-la-concepcion', 'Sevilla'),
  ('las-omanas', 'León'),
  ('las-palmas-de-gran-canaria', 'Las Palmas'),
  ('las-rozas-de-madrid', 'Madrid'),
  ('las-tres-villas-macael-cuevas-del-almanzora-y-vera', 'Almería'),
  ('lebrija', 'Sevilla'),
  ('ledesma', 'Salamanca'),
  ('ledrada', 'Salamanca'),
  ('leganes', 'Madrid'),
  ('leioa', 'Bizkaia'),
  ('lena', 'Asturias'),
  ('leon', 'León'),
  ('lepe', 'Huelva'),
  ('linares', 'Jaén'),
  ('llanera', 'Asturias'),
  ('llanes', 'Asturias'),
  ('lleida', 'Lleida'),
  ('lliria', 'Valencia'),
  ('lloret-de-mar', 'Girona'),
  ('llucmajor', 'Illes Balears'),
  ('loeches', 'Madrid'),
  ('logrono', 'La Rioja'),
  ('loja', 'Granada'),
  ('lorca', 'Murcia'),
  ('los-ausines', 'Burgos'),
  ('los-balbases', 'Burgos'),
  ('los-barrios', 'Cádiz'),
  ('los-huertos', 'Segovia'),
  ('los-llanos-de-aridane', 'Santa Cruz de Tenerife'),
  ('los-marines', 'Huelva'),
  ('los-molinos', 'Madrid'),
  ('los-palacios-y-villafranca', 'Sevilla'),
  ('los-realejos', 'Santa Cruz de Tenerife'),
  ('los-santos-de-la-humosa', 'Madrid'),
  ('lozo-yuela', 'Madrid'),
  ('lozoya', 'Madrid'),
  ('lozoyuela', 'Madrid'),
  ('lozoyuela-navas-sieteiglesias', 'Madrid'),
  ('lucena', 'Córdoba'),
  ('lucena-del-puerto', 'Huelva'),
  ('lugo', 'Lugo'),
  ('lumbrales', 'Salamanca'),
  ('lupion', 'Jaén'),
  ('madarcos', 'Madrid'),
  ('madrid', 'Madrid'),
  ('madrigalejo-del-monte', 'Burgos'),
  ('magaz-de-pisuerga', 'Palencia'),
  ('mairena-del-alcor', 'Sevilla'),
  ('mairena-del-aljarafe', 'Sevilla'),
  ('majadahonda', 'Madrid'),
  ('malaga', 'Málaga'),
  ('manacor', 'Illes Balears'),
  ('mancomunidad-de-municipios-de-la-safor', 'Valencia'),
  ('mancomunitat-de-lalcoia-i-el-comtat', 'Alicante'),
  ('mancomunitat-de-municipis-de-la-costera-canal', 'Valencia'),
  ('manises', 'Valencia'),
  ('manresa', 'Barcelona'),
  ('mansilla-mayor', 'León'),
  ('manzanares-el-real', 'Madrid'),
  ('manzanilla', 'Huelva'),
  ('mao', 'Illes Balears'),
  ('marbella', 'Málaga'),
  ('marchena', 'Sevilla'),
  ('marines', 'Valencia'),
  ('marratxi', 'Illes Balears'),
  ('martos', 'Jaén'),
  ('massamagrell', 'Valencia'),
  ('massanassa', 'Valencia'),
  ('mata-de-cuellar', 'Segovia'),
  ('matamala-de-almazan', 'Soria'),
  ('mataro', 'Barcelona'),
  ('matilla-de-los-canos-del-rio', 'Salamanca'),
  ('mazarron', 'Murcia'),
  ('meco', 'Madrid'),
  ('medina-de-rioseco', 'Valladolid'),
  ('medina-del-campo', 'Valladolid'),
  ('mejorada-del-campo', 'Madrid'),
  ('melgar-de-fernamental', 'Burgos'),
  ('melilla', 'Melilla'),
  ('mengibar', 'Jaén'),
  ('merida', 'Badajoz'),
  ('merindad-de-cuesta-urria', 'Burgos'),
  ('merindad-de-rio-ubierna', 'Burgos'),
  ('merindad-de-valdivielso', 'Burgos'),
  ('miengo', 'Cantabria'),
  ('mieres', 'Asturias'),
  ('mijas', 'Málaga'),
  ('mijas-alhaurin-el-grande', 'Málaga'),
  ('milagros', 'Burgos'),
  ('minas-de-riotinto-y-el-campillo', 'Huelva'),
  ('miraflores-de-la-sierra', 'Madrid'),
  ('miramar', 'Valencia'),
  ('miranda-de-azan', 'Salamanca'),
  ('miranda-de-ebro', 'Burgos'),
  ('mislata', 'Valencia'),
  ('mogan', 'Las Palmas'),
  ('mogarraz', 'Salamanca'),
  ('mogente', 'Valencia'),
  ('moguer', 'Huelva'),
  ('mojacar', 'Almería'),
  ('mojados', 'Valladolid'),
  ('molacillos', 'Zamora'),
  ('molina-de-segura', 'Murcia'),
  ('mollet-del-valles', 'Barcelona'),
  ('mombeltran', 'Ávila'),
  ('monachil', 'Granada'),
  ('monfarracinos', 'Zamora'),
  ('monover', 'Alicante'),
  ('montaverner', 'Valencia'),
  ('montcada-i-reixac', 'Barcelona'),
  ('montejo-de-la-sierra', 'Madrid'),
  ('moraleda-de-zafayona', 'Granada'),
  ('moraleja-de-enmedio', 'Madrid'),
  ('moraleja-de-enmedio-y-batres', 'Madrid'),
  ('morales-del-vino', 'Zamora'),
  ('moralzarzal', 'Madrid'),
  ('morata-de-tajuna', 'Madrid'),
  ('morcin', 'Asturias'),
  ('morella', 'Castellón'),
  ('morinigo', 'Salamanca'),
  ('mostoles', 'Madrid'),
  ('motril', 'Granada'),
  ('mozarbez', 'Salamanca'),
  ('mucientes', 'Valladolid'),
  ('muelas-del-pan', 'Zamora'),
  ('murcia', 'Murcia'),
  ('murias-de-paredes', 'León'),
  ('muro-de-alcoy', 'Alicante'),
  ('muros-de-nalon', 'Asturias'),
  ('mutxamel', 'Alicante'),
  ('naquera', 'Valencia'),
  ('naron', 'A Coruña'),
  ('narros-de-matalayegua', 'Salamanca'),
  ('nava-de-la-asuncion', 'Segovia'),
  ('nava-del-rey', 'Valladolid'),
  ('navacarrenero', 'Madrid'),
  ('navacerrada', 'Madrid'),
  ('navalagamella', 'Madrid'),
  ('navalcarnero', 'Madrid'),
  ('navaluenga', 'Ávila'),
  ('navarredonda-y-san-mames', 'Madrid'),
  ('navas-de-oro', 'Segovia'),
  ('navas-de-riofrio', 'Segovia'),
  ('navas-del-rey', 'Madrid'),
  ('navatejera', 'León'),
  ('nerja', 'Málaga'),
  ('nijar', 'Almería'),
  ('noceda-del-bierzo', 'León'),
  ('norena', 'Asturias'),
  ('novelda', 'Alicante'),
  ('nuevo-baztan', 'Madrid'),
  ('ojen', 'Málaga'),
  ('oleiros', 'A Coruña'),
  ('olivares-de-duero', 'Valladolid'),
  ('olmeda-de-las-fuentes', 'Madrid'),
  ('olmedo', 'Valladolid'),
  ('olmedo-de-las-fuentes', 'Madrid'),
  ('olombrada', 'Segovia'),
  ('olot', 'Girona'),
  ('olvega', 'Soria'),
  ('onda', 'Castellón'),
  ('ondara', 'Alicante'),
  ('onil', 'Alicante'),
  ('ontinyent', 'Valencia'),
  ('onzonilla-y-vega-de-infanzones', 'León'),
  ('orcera', 'Jaén'),
  ('orihuela', 'Alicante'),
  ('ourense', 'Ourense'),
  ('oviedo', 'Asturias'),
  ('padiernos', 'Ávila'),
  ('paiporta', 'Valencia'),
  ('pajara', 'Las Palmas'),
  ('palacios-del-sil', 'León'),
  ('palazuelos-de-eresma', 'Segovia'),
  ('palencia', 'Palencia'),
  ('palma', 'Illes Balears'),
  ('palma-del-rio', 'Córdoba'),
  ('palmera', 'Valencia'),
  ('pamplona', 'Navarra'),
  ('paracuellos-de-jarama', 'Madrid'),
  ('paracuellos-del-jarama', 'Madrid'),
  ('paredes-de-nava', 'Palencia'),
  ('parla', 'Madrid'),
  ('paterna', 'Valencia'),
  ('paterna-de-rivera', 'Cádiz'),
  ('patones', 'Madrid'),
  ('patones-de-abajo', 'Madrid'),
  ('peal-de-becerro', 'Jaén'),
  ('pedrezuela', 'Madrid'),
  ('pedro-bernardo', 'Ávila'),
  ('pelabravo', 'Salamanca'),
  ('pelayos-de-la-presa', 'Madrid'),
  ('peligros', 'Granada'),
  ('penafiel', 'Valladolid'),
  ('penaranda-de-bracamonte', 'Salamanca'),
  ('penaranda-de-duero', 'Burgos'),
  ('peniscola', 'Castellón'),
  ('perales-de-tajuna', 'Madrid'),
  ('perales-de-tajuna-y-tielmes', 'Madrid'),
  ('peromingo', 'Salamanca'),
  ('pesquera-de-duero', 'Valladolid'),
  ('petrer', 'Alicante'),
  ('pezuela-de-las-torres', 'Madrid'),
  ('picanya', 'Valencia'),
  ('picassent', 'Valencia'),
  ('piedrahita', 'Ávila'),
  ('piedralaves', 'Ávila'),
  ('pilar-de-la-horadada', 'Alicante'),
  ('pilona', 'Asturias'),
  ('pineda-de-mar', 'Barcelona'),
  ('pinilla-del-valle', 'Madrid'),
  ('pinoso', 'Alicante'),
  ('pinto', 'Madrid'),
  ('pinuecar-gandullas', 'Madrid'),
  ('plasencia', 'Cáceres'),
  ('pollenca', 'Illes Balears'),
  ('polop', 'Alicante'),
  ('pomar-de-valdivia', 'Palencia'),
  ('ponferrada', 'León'),
  ('pontevedra', 'Pontevedra'),
  ('portell-de-morella', 'Castellón'),
  ('portugalete', 'Bizkaia'),
  ('potries', 'Valencia'),
  ('pozoblanco', 'Córdoba'),
  ('pozuelo-de-alarcon', 'Madrid'),
  ('pradena-del-rincon', 'Madrid'),
  ('prado-del-rey', 'Cádiz'),
  ('pradoluengo', 'Burgos'),
  ('priego-de-cordoba', 'Córdoba'),
  ('puebla-de-la-sierra', 'Madrid'),
  ('puebla-de-sanabria', 'Zamora'),
  ('puente-del-congosto', 'Salamanca'),
  ('puente-genil', 'Córdoba'),
  ('puentes-viejas', 'Madrid'),
  ('puerto-de-la-cruz', 'Santa Cruz de Tenerife'),
  ('puerto-del-rosario', 'Las Palmas'),
  ('puerto-real', 'Cádiz'),
  ('puertollano', 'Ciudad Real'),
  ('puig-de-santa-maria', 'Valencia'),
  ('pulpi', 'Almería'),
  ('puntallana', 'Santa Cruz de Tenerife'),
  ('quart-de-poblet', 'Valencia'),
  ('quatretonda', 'Valencia'),
  ('quijorna', 'Madrid'),
  ('rascafria', 'Madrid'),
  ('real-sitio-de-san-ildefonso', 'Segovia'),
  ('reduena', 'Madrid'),
  ('remondo', 'Segovia'),
  ('renedo-de-esgueva', 'Valladolid'),
  ('renera', 'Guadalajara'),
  ('requena', 'Valencia'),
  ('respenda-de-la-pena', 'Palencia'),
  ('reus', 'Tarragona'),
  ('riaza', 'Segovia'),
  ('ribatejada', 'Madrid'),
  ('rincon-de-la-victoria', 'Málaga'),
  ('riofrio', 'Ávila'),
  ('riofrio-de-riaza', 'Segovia'),
  ('ripollet', 'Barcelona'),
  ('rivas-vaciamadrid', 'Madrid'),
  ('rivilla-de-barajas', 'Ávila'),
  ('robledo-de-chavela', 'Madrid'),
  ('rocafort', 'Valencia'),
  ('rociana-del-condado', 'Huelva'),
  ('ronda', 'Málaga'),
  ('roquetas-de-mar', 'Almería'),
  ('rosinos-de-la-requejada', 'Zamora'),
  ('rota', 'Cádiz'),
  ('rozas-de-puerto-real', 'Madrid'),
  ('rubi', 'Barcelona'),
  ('ruente', 'Cantabria'),
  ('rute', 'Córdoba'),
  ('sabadell', 'Barcelona'),
  ('sagunt', 'Valencia'),
  ('sagunto', 'Valencia'),
  ('salamanca', 'Salamanca'),
  ('saldana', 'Palencia'),
  ('salou', 'Tarragona'),
  ('salt', 'Girona'),
  ('san-agustin-de-guadalix', 'Madrid'),
  ('san-agustin-del-guadalix', 'Madrid'),
  ('san-agustin-del-guadalix-pedrezuela-guadalix-de-la-sierra-venturada-y-cabanillas-de-la-sierra', 'Madrid'),
  ('san-andres-del-rabanedo', 'León'),
  ('san-antonio-de-benageber', 'Valencia'),
  ('san-bartolome-de-tirajana', 'Las Palmas'),
  ('san-cristobal-de-la-laguna', 'Santa Cruz de Tenerife'),
  ('san-cristobal-de-segovia', 'Segovia'),
  ('san-esteban-de-gormaz', 'Soria'),
  ('san-fernando', 'Cádiz'),
  ('san-fernando-de-henares', 'Madrid'),
  ('san-javier', 'Murcia'),
  ('san-juan-de-aznalfarache', 'Sevilla'),
  ('san-juan-de-la-ar', 'Asturias'),
  ('san-juan-de-la-rambla', 'Santa Cruz de Tenerife'),
  ('san-juan-del-puerto', 'Huelva'),
  ('san-lorenzo-de-el-escorial', 'Madrid'),
  ('san-martin-de-la-vega', 'Madrid'),
  ('san-martin-de-valdeiglesias', 'Madrid'),
  ('san-martin-del-rey-aurelio', 'Asturias'),
  ('san-miguel-de-abona', 'Santa Cruz de Tenerife'),
  ('san-miguel-de-cornezuelo', 'Burgos'),
  ('san-miguel-del-arroyo', 'Valladolid'),
  ('san-pedro-de-gaillos', 'Segovia'),
  ('san-pedro-de-rozados', 'Salamanca'),
  ('san-pedro-del-pinatar', 'Murcia'),
  ('san-roque', 'Cádiz'),
  ('san-sebastian', 'Santa Cruz de Tenerife'),
  ('san-sebastian-de-la-gomera', 'Santa Cruz de Tenerife'),
  ('san-sebastian-de-los-ballesteros', 'Córdoba'),
  ('san-sebastian-de-los-reyes', 'Madrid'),
  ('sancedo', 'León'),
  ('sanchonuno', 'Segovia'),
  ('sanlucar-de-barrameda', 'Cádiz'),
  ('sant-adria-de-besos', 'Barcelona'),
  ('sant-boi-de-llobregat', 'Barcelona'),
  ('sant-cugat-del-valles', 'Barcelona'),
  ('sant-feliu-de-llobregat', 'Barcelona'),
  ('sant-joan-d-alacant', 'Alicante'),
  ('sant-joan-dalacant', 'Alicante'),
  ('sant-joan-despi', 'Barcelona'),
  ('sant-josep-de-sa-talaia', 'Illes Balears'),
  ('sant-pere-de-ribes', 'Barcelona'),
  ('sant-vicent-del-raspeig', 'Alicante'),
  ('santa-coloma-de-gramenet', 'Barcelona'),
  ('santa-cruz-de-la-palma', 'Santa Cruz de Tenerife'),
  ('santa-cruz-de-pinares', 'Ávila'),
  ('santa-cruz-de-tenerife', 'Santa Cruz de Tenerife'),
  ('santa-eularia-des-riu', 'Illes Balears'),
  ('santa-fe', 'Granada'),
  ('santa-lucia-de-tirajana', 'Las Palmas'),
  ('santa-maria-de-guia', 'Las Palmas'),
  ('santa-maria-de-la-alameda', 'Madrid'),
  ('santa-maria-del-paramo', 'León'),
  ('santa-maria-la-real-de-nieva', 'Segovia'),
  ('santa-marta-de-tormes', 'Salamanca'),
  ('santa-pola', 'Alicante'),
  ('santa-ursula', 'Santa Cruz de Tenerife'),
  ('santander', 'Cantabria'),
  ('santas-martas', 'León'),
  ('santervas-de-la-vega', 'Palencia'),
  ('santiago-de-compostela', 'A Coruña'),
  ('santorcaz', 'Madrid'),
  ('santurtzi', 'Bizkaia'),
  ('segovia', 'Segovia'),
  ('serranillos-del-valle', 'Madrid'),
  ('sesena', 'Toledo'),
  ('sevilla', 'Sevilla'),
  ('sevilla-la-nueva', 'Madrid'),
  ('siero', 'Asturias'),
  ('sitges', 'Barcelona'),
  ('soria', 'Soria'),
  ('soto-del-real', 'Madrid'),
  ('talamanca-de-jarama', 'Madrid'),
  ('talavera-de-la-reina', 'Toledo'),
  ('tamames', 'Salamanca'),
  ('tapia-de-casariego', 'Asturias'),
  ('tarifa', 'Cádiz'),
  ('tarragona', 'Tarragona'),
  ('tazacorte', 'Santa Cruz de Tenerife'),
  ('telde', 'Las Palmas'),
  ('terradillos', 'Salamanca'),
  ('terrassa', 'Barcelona'),
  ('teruel', 'Teruel'),
  ('teulada', 'Alicante'),
  ('toledo', 'Toledo'),
  ('tomares', 'Sevilla'),
  ('tomelloso', 'Ciudad Real'),
  ('tordesillas', 'Valladolid'),
  ('torre-pacheco', 'Murcia'),
  ('torre-val-de-san-pedro', 'Segovia'),
  ('torrejon-de-ardoz', 'Madrid'),
  ('torrejon-de-la-calzada', 'Madrid'),
  ('torrejon-de-velasco', 'Madrid'),
  ('torrelaguna', 'Madrid'),
  ('torrelavega', 'Cantabria'),
  ('torrelodones', 'Madrid'),
  ('torremocha-de-jarama', 'Madrid'),
  ('torremolinos', 'Málaga'),
  ('torrent-46244', 'Valencia'),
  ('torres-de-la-alameda', 'Madrid'),
  ('torrevieja', 'Alicante'),
  ('tortosa', 'Tarragona'),
  ('totana', 'Murcia'),
  ('tres-cantos', 'Madrid'),
  ('trespaderne', 'Burgos'),
  ('tudela', 'Navarra'),
  ('ubeda', 'Jaén'),
  ('ubrique', 'Cádiz'),
  ('utiel', 'Valencia'),
  ('utrera', 'Sevilla'),
  ('valdaracete-brea-de-tajo-y-estremera', 'Madrid'),
  ('valdeavellano-de-tera', 'Soria'),
  ('valdeavero', 'Madrid'),
  ('valdemanco', 'Madrid'),
  ('valdemaqueda', 'Madrid'),
  ('valdemorillo', 'Madrid'),
  ('valdemoro', 'Madrid'),
  ('valdeolmos-alalpardo', 'Madrid'),
  ('valdepenas', 'Ciudad Real'),
  ('valdepielagos', 'Madrid'),
  ('valdes', 'Asturias'),
  ('valdetorres-de-jarama', 'Madrid'),
  ('valdilecha', 'Madrid'),
  ('valencia', 'Valencia'),
  ('valencia-de-don-juan', 'León'),
  ('valladolid', 'Valladolid'),
  ('valle-de-losa', 'Burgos'),
  ('valle-de-mena', 'Burgos'),
  ('valle-de-valdelaguna', 'Burgos'),
  ('valverde', 'Santa Cruz de Tenerife'),
  ('valverdon', 'Salamanca'),
  ('vejer-de-la-frontera', 'Cádiz'),
  ('velez-malaga', 'Málaga'),
  ('velilla-de-san-antonio', 'Madrid'),
  ('venturada', 'Madrid'),
  ('vera', 'Almería'),
  ('vigo', 'Pontevedra'),
  ('vila-real', 'Castellón'),
  ('viladecans', 'Barcelona'),
  ('vilafranca-del-penedes', 'Barcelona'),
  ('vilagarcia-de-arousa', 'Pontevedra'),
  ('vilanova-i-la-geltru', 'Barcelona'),
  ('villa-del-prado', 'Madrid'),
  ('villabanez', 'Valladolid'),
  ('villacarrillo', 'Jaén'),
  ('villadangos-del-paramo', 'León'),
  ('villafranca-de-cordoba', 'Córdoba'),
  ('villalbilla', 'Madrid'),
  ('villamanrique-de-tajo', 'Madrid'),
  ('villamanta', 'Madrid'),
  ('villamantilla', 'Madrid'),
  ('villamuriel-de-cerrato', 'Palencia'),
  ('villanueva-de-la-canada', 'Madrid'),
  ('villanueva-de-perales', 'Madrid'),
  ('villanueva-del-pardillo', 'Madrid'),
  ('villaquilambre', 'León'),
  ('villar-del-olmo', 'Madrid'),
  ('villarejo-de-salvanes', 'Madrid'),
  ('villasur-de-herreros', 'Burgos'),
  ('villaviciosa', 'Asturias'),
  ('villaviciosa-de-odon', 'Madrid'),
  ('villavieja-del-lozoya', 'Madrid'),
  ('villena', 'Alicante'),
  ('vinaros', 'Castellón'),
  ('vitoria-gasteiz', 'Álava'),
  ('xativa', 'Valencia'),
  ('xirivella', 'Valencia'),
  ('yecla', 'Murcia'),
  ('zamora', 'Zamora'),
  ('zaragoza', 'Zaragoza'),
  ('zuheros', 'Córdoba')
ON CONFLICT (slug) DO UPDATE SET provincia = EXCLUDED.provincia;

DROP MATERIALIZED VIEW IF EXISTS homes.radar_ficha;
CREATE MATERIALIZED VIEW homes.radar_ficha AS
WITH inv AS (
  SELECT a.proyecto_id, i.id AS inv_id, i.resumen, i.huecos, i.investigado_at, i.asunto_id, i.tipo_entrada
  FROM homes.proyecto_investigacion_actual a
  JOIN homes.proyecto_investigacion i ON i.id = a.investigacion_id
),
dato AS (
  SELECT d.*,
    ((d.confianza = 'alta')::int * 2 + COALESCE(d.destacado, false)::int + (d.fuente_tipo = 'oficial')::int) AS peso
  FROM homes.proyecto_dato_extra d
  WHERE d.publicable
),
hito_valido AS (
  SELECT d.investigacion_id, d.etiqueta, d.fuente_fecha, d.peso
  FROM dato d
  WHERE d.fuente_fecha <= current_date
    AND (d.bloque = 'cronologia'
      OR (d.bloque = 'situacion' AND d.etiqueta ~* 'aprob|aprov|public|informaci|licenc|adjudic|inicio|recepci|reparcel|urbaniz|exposici'))
    AND d.etiqueta !~* 'estado actual|situaci[oó]n actual|revisi[oó]n de la p[aá]gina|consulta (de|en|a)|fuente|documento'
),
hitos AS (
  SELECT h.investigacion_id,
    (array_agg(left(h.etiqueta, 120) ORDER BY h.fuente_fecha DESC, h.peso DESC))[1] AS hito,
    max(h.fuente_fecha) AS hito_fecha
  FROM hito_valido h
  GROUP BY h.investigacion_id
),
cifras AS (
  SELECT d.investigacion_id,
    (array_agg(d.valor_numero ORDER BY d.peso DESC, d.orden) FILTER (WHERE d.clave = 'num_viviendas' AND d.valor_numero > 0 AND d.valor_numero < 100000 AND COALESCE(d.unidad, 'viviendas') IN ('viviendas', '') AND d.etiqueta ~* 'vivien|habitatg|residencial|alojamient|unidades' AND d.valor !~* 'aves|cabezas|plazas|animales|existentes|actuales|censad'))[1] AS viviendas,
    (array_agg(left(d.valor, 220) ORDER BY d.peso DESC, d.orden) FILTER (WHERE d.clave = 'num_viviendas' AND d.valor_numero > 0 AND d.valor_numero < 100000 AND COALESCE(d.unidad, 'viviendas') IN ('viviendas', '') AND d.etiqueta ~* 'vivien|habitatg|residencial|alojamient|unidades' AND d.valor !~* 'aves|cabezas|plazas|animales|existentes|actuales|censad'))[1] AS viviendas_texto,
    (array_agg(d.valor_numero ORDER BY d.peso DESC, d.orden) FILTER (WHERE d.clave = 'sup_total_m2' AND d.valor_numero > 0))[1] AS superficie_m2,
    (array_agg(d.valor_numero ORDER BY d.peso DESC, d.orden) FILTER (WHERE (d.clave IN ('sup_edificable_m2', 'edificabilidad_total_m2', 'edificabilidad_maxima_m2t') OR (d.unidad = 'm2' AND d.etiqueta ~* 'edificab')) AND d.valor_numero > 0))[1] AS edificabilidad_m2,
    (array_agg(left(d.valor, 240) ORDER BY d.peso DESC, d.orden) FILTER (WHERE d.clave = 'promotor' AND d.valor !~* 'sin (entidad|identificar)|no (consta|identificad)'))[1] AS promotor,
    (array_agg(left(d.etiqueta, 90) ORDER BY d.peso DESC, d.orden) FILTER (WHERE d.clave = 'promotor' AND d.valor !~* 'sin (entidad|identificar)|no (consta|identificad)'))[1] AS promotor_rol,
    (array_agg(left(d.valor, 240) ORDER BY d.peso DESC, d.orden) FILTER (WHERE d.clave = 'constructor'))[1] AS constructor,
    left(string_agg(d.valor, ' ' ORDER BY d.orden) FILTER (WHERE d.bloque = 'programa'), 1500) AS programa,
    count(*) AS datos
  FROM dato d
  GROUP BY d.investigacion_id
),
tramite AS (
  SELECT DISTINCT ON (t.proyecto_id) t.proyecto_id, t.fecha, t.tramite
  FROM (SELECT x.proyecto_id, homes.radar_fecha(x.fecha) AS fecha, x.tramite, x.orden FROM homes.proyecto_tramite x) t
  WHERE t.fecha <= current_date
  ORDER BY t.proyecto_id, t.fecha DESC, t.orden DESC
),
base AS (
  SELECT
    p.id,
    COALESCE(NULLIF(btrim(a.titulo), ''), NULLIF(btrim(p.denominacion), ''), NULLIF(btrim(p.bocm_title), ''), p.id) AS titulo_bruto,
    COALESCE(m.nombre, p.municipio) AS municipio,
    p.municipio_slug,
    COALESCE(rp.provincia, rp2.provincia, m.provincia) AS provincia,
    i.asunto_id,
    a.tipo AS asunto_tipo,
    pa.titulo AS operacion,
    COALESCE(p.lat, p.centroid_lat) AS lat_ambito,
    COALESCE(p.lng, p.centroid_lng) AS lng_ambito,
    m.lat AS lat_municipio,
    m.lng AS lng_municipio,
    concat_ws(' ', p.tipo_figura, p.figura_codigo, p.tipo_legal, a.tipo, i.tipo_entrada) AS tipo_texto,
    p.fase_normalizada,
    COALESCE(NULLIF(p.enlace, ''), NULLIF(p.visor_url, ''), NULLIF(p.bocm_pdf_url, '')) AS enlace,
    i.inv_id, i.resumen, i.huecos, i.investigado_at,
    c.viviendas, c.viviendas_texto, c.superficie_m2, c.edificabilidad_m2,
    COALESCE(c.promotor, NULLIF(btrim(p.bocm_promotor), '')) AS promotor,
    CASE WHEN c.promotor IS NOT NULL THEN c.promotor_rol WHEN NULLIF(btrim(p.bocm_promotor), '') IS NOT NULL THEN 'Promotor' END AS promotor_rol,
    c.constructor, c.programa, COALESCE(c.datos, 0) AS datos,
    hito.fecha AS hito_fecha,
    hito.etiqueta AS hito
  FROM homes.proyecto p
  LEFT JOIN homes.municipio m ON m.slug = p.municipio_slug
  LEFT JOIN inv i ON i.proyecto_id = p.id
  LEFT JOIN homes.radar_municipio_provincia rp ON rp.slug = p.municipio_slug
  LEFT JOIN homes.radar_municipio_provincia rp2 ON p.municipio_slug IS NULL AND rp2.slug = lower(regexp_replace(p.municipio, '\s+', '-', 'g'))
  LEFT JOIN homes.asunto a ON a.id = i.asunto_id
  LEFT JOIN homes.asunto pa ON pa.id = a.padre_id
  LEFT JOIN cifras c ON c.investigacion_id = i.inv_id
  LEFT JOIN hitos hc ON hc.investigacion_id = i.inv_id
  LEFT JOIN tramite t ON t.proyecto_id = p.id
  LEFT JOIN LATERAL (
    SELECT x.fecha, x.etiqueta FROM (VALUES
      (hc.hito_fecha, hc.hito),
      (t.fecha, t.tramite),
      (CASE WHEN homes.radar_fecha(p.fecha_aprob) <= current_date THEN homes.radar_fecha(p.fecha_aprob) END, 'Aprobación'),
      (CASE WHEN p.bocm_pub_date <= current_date THEN p.bocm_pub_date END, 'Publicación en boletín oficial')
    ) AS x(fecha, etiqueta)
    WHERE x.fecha IS NOT NULL
    ORDER BY x.fecha DESC
    LIMIT 1
  ) hito ON true
),
texto AS (
  SELECT b.*,
    translate(lower(COALESCE(b.hito, '')), 'áéíóúàèìòùäëïöüâêîôûñç·', 'aeiouaeiouaeiouaeiounc') AS t_hito,
    translate(lower(concat_ws(' ', b.tipo_texto, b.titulo_bruto)), 'áéíóúàèìòùäëïöüâêîôûñç·', 'aeiouaeiouaeiouaeiounc') AS t_fase,
    translate(lower(concat_ws(' ', b.titulo_bruto, b.programa, left(b.resumen, 700))), 'áéíóúàèìòùäëïöüâêîôûñç', 'aeiouaeiouaeiouaeiounc') AS t_uso,
    translate(lower(concat_ws(' ', b.titulo_bruto, b.tipo_texto)), 'áéíóúàèìòùäëïöüâêîôûñç', 'aeiouaeiouaeiouaeiounc') AS t_titulo
  FROM base b
),
fichas AS (
SELECT
  t.id,
  CASE
    WHEN t.titulo_bruto ~* '\.(pdf|docx?|dwg|zip)\s*$|^https?://|^[A-Z0-9_ .\-/]{1,14}$|_[A-Za-z0-9]+_|^fichero\.'
      AND t.resumen IS NOT NULL
      THEN left(regexp_replace(split_part(t.resumen, '. ', 1), '\s+', ' ', 'g'), 140)
    ELSE left(regexp_replace(t.titulo_bruto, '\s+', ' ', 'g'), 180)
  END AS titulo,
  CASE
    WHEN t.inv_id IS NULL THEN 'registro'
    WHEN t.asunto_tipo = 'documento' THEN 'documento'
    ELSE 'operacion'
  END AS clase,
  t.municipio, t.municipio_slug, t.provincia,
  COALESCE(t.lat_ambito, t.lat_municipio) AS lat,
  COALESCE(t.lng_ambito, t.lng_municipio) AS lng,
  t.lat_ambito IS NOT NULL AS ubicacion_exacta,
  COALESCE(
    CASE
      WHEN t.t_hito ~ 'licencia|obras? de edificacion|construccion|primera ocupacion|inicio de (las )?obras|ejecucion de (las )?obras' THEN 'Edificación'
      WHEN t.t_hito ~ 'urbanitzacio|urbanizacion|recepcion de (las )?obras' THEN 'Urbanización'
      WHEN t.t_hito ~ 'reparcel|compensacio|estatutos|equidistribucion|programa de actuacion|expropiacio' THEN 'Gestión'
      WHEN t.t_hito ~ 'aprobacion definitiva|aprovacio definitiva|entrada en vigor|aprobado definitivamente' THEN 'Aprobado'
      WHEN t.t_hito ~ 'aprobacion (inicial|provisional)|aprovacio inicial|informacion publica|informacio publica|exposicion publica|avance|evaluacion ambiental|admision a tramite|consulta publica|alegaciones' THEN 'En tramitación'
    END,
    CASE
      WHEN t.fase_normalizada = 'urbanizacion' THEN 'Urbanización'
      WHEN t.fase_normalizada = 'gestion' THEN 'Gestión'
      WHEN t.fase_normalizada = 'aprobacion_definitiva' THEN 'Aprobado'
      WHEN t.fase_normalizada IN ('aprobacion_inicial', 'aprobacion_provisional', 'informacion_publica', 'en_tramitacion') THEN 'En tramitación'
      WHEN t.t_fase ~ 'proyecto de urbanizacion|projecte d.urbanitzacio' THEN 'Urbanización'
      WHEN t.t_fase ~ 'reparcel|junta de compensacion|estatutos y bases' THEN 'Gestión'
    END,
    'Otros trámites'
  ) AS etapa,
  CASE
    WHEN t.t_titulo ~ 'estudio de detalle|estudi de detall' THEN 'Estudio de detalle'
    WHEN t.t_titulo ~ 'plan parcial|pla parcial' THEN 'Plan parcial'
    WHEN t.t_titulo ~ 'plan especial|pla especial' THEN 'Plan especial'
    WHEN t.t_titulo ~ 'reparcel|compensacio|estatutos|equidistribucion' THEN 'Gestión urbanística'
    WHEN t.t_titulo ~ 'proyecto de urbanizacion|projecte d.urbanitzacio' THEN 'Proyecto de urbanización'
    WHEN t.t_titulo ~ 'plan general|pgou|pgom|normas subsidiarias|modificacion puntual|modificacio puntual|planeamiento general' THEN 'Plan general'
    WHEN t.t_titulo ~ 'catalogo|cataleg|proteccion' THEN 'Catálogo y protección'
    WHEN t.t_titulo ~ 'licencia' THEN 'Licencia'
    WHEN t.t_titulo ~ 'convenio' THEN 'Convenio'
    WHEN t.t_titulo ~ 'evaluacion ambiental|informe ambiental' THEN 'Evaluación ambiental'
  END AS instrumento,
  array_remove(ARRAY[
    CASE WHEN t.viviendas > 0 OR t.t_uso ~ 'viviendas?|residencial|habitatges?' THEN 'Residencial' END,
    CASE WHEN t.t_uso ~ 'hotel|hospedaje|apartamentos turisticos' THEN 'Hotelero' END,
    CASE WHEN t.t_uso ~ 'oficinas|terciari|comercial' THEN 'Terciario' END,
    CASE WHEN t.t_uso ~ 'industrial|logistic|naves?' THEN 'Industrial y logístico' END,
    CASE WHEN t.t_uso ~ 'equipamiento|dotacional|educativ|sanitari|deportiv|colegio|centro de salud' THEN 'Dotacional' END,
    CASE WHEN t.t_uso ~ 'fotovoltaic|eolic|subestacion|planta solar|energia renovable' THEN 'Energía' END
  ], NULL) AS usos,
  t.viviendas, t.superficie_m2, t.edificabilidad_m2,
  t.promotor IS NOT NULL AS tiene_promotor,
  t.hito, t.hito_fecha,
  t.inv_id,
  (t.t_titulo !~ 'plazas? de |puestos? de |concurso (general )?de meritos|oferta de empleo|bolsa de (trabajo|empleo)|proceso selectivo|oposicion|pleno (ordinario|extraordinario)|convocatoria (de )?pleno|plantilla|presupuesto|ordenanza fiscal|higiene|limpieza|residuos|ruidos?|tenencia de animales|trafico|mercadillo|venta ambulante|precio publico|tasas? (por|de) |impuesto|padron|subvencion|ayudas? (a|al|para) |becas?|campamento|calendario|fiestas|festejos|recogida de|archivo historico|plan de emergencia|policia local|cementerio|elecciones|mesa de contratacion|natalidad|cambio climatico|accion por el clima|movilidad|igualdad|plan estrategico|plan de accion|plan local de|agenda urbana'
    AND (t.t_titulo ~ 'plan (general|parcial|especial|de ordenacion|de sectorizacion|director|de reforma|de mejora|de actuacion)|pla (general|parcial|especial)|planeamiento|pgou|pgom|pgo |urban|normas subsidiarias|normas urbanisticas|estudio de detalle|reparcel|compensacion|edific|vivienda|habitatge|licencia|obras?|parcela|sector|ambito|suelo|actuacion|calificacion|catalogo|nave|hotel|turistic|industrial|logistic|equipamiento|fotovoltaic|eolic|parque|convenio|ordenacion|modificacion|ape\.|ue[ .-]|sau|plan parcial|plan especial'
      OR t.viviendas IS NOT NULL OR t.edificabilidad_m2 IS NOT NULL)) IS TRUE AS es_urbanismo,
  ((t.viviendas IS NOT NULL OR t.superficie_m2 IS NOT NULL OR t.edificabilidad_m2 IS NOT NULL)::int
    + (t.promotor IS NOT NULL)::int + (t.hito_fecha IS NOT NULL)::int + (t.resumen IS NOT NULL)::int
    + (t.lat_ambito IS NOT NULL)::int) AS completitud,
  translate(lower(concat_ws(' ', t.titulo_bruto, t.municipio, t.provincia, t.promotor, t.constructor, t.id, left(t.resumen, 1500))),
    'áéíóúàèìòùäëïöüâêîôûñç', 'aeiouaeiouaeiouaeiounc') AS buscar,
  t.asunto_id,
  1 AS reglas,
  now() AS generado_at
FROM texto t
)
SELECT f.*,
  (f.asunto_id IS NULL OR row_number() OVER (PARTITION BY f.asunto_id
    ORDER BY f.completitud DESC, f.hito_fecha DESC NULLS LAST, f.id) = 1) AS principal
FROM fichas f;

CREATE UNIQUE INDEX radar_ficha_id ON homes.radar_ficha (id);
CREATE INDEX radar_ficha_hito ON homes.radar_ficha (hito_fecha DESC NULLS LAST);
CREATE INDEX radar_ficha_provincia ON homes.radar_ficha (provincia, municipio_slug);
CREATE INDEX radar_ficha_etapa ON homes.radar_ficha (etapa);
REVOKE ALL ON homes.radar_ficha FROM PUBLIC, anon, authenticated;
GRANT SELECT ON homes.radar_ficha TO service_role;

-- Última versión vista de cada operación, con los campos que importan al cliente.
CREATE TABLE IF NOT EXISTS homes.radar_estado (
  proyecto_id text PRIMARY KEY,
  reglas integer NOT NULL,
  etapa text NOT NULL,
  hito text,
  hito_fecha date,
  viviendas double precision,
  superficie_m2 double precision,
  tiene_promotor boolean NOT NULL,
  visto_at timestamptz NOT NULL DEFAULT now()
);

-- Cambios detectados entre refrescos. Solo inserciones.
-- hecho_fecha: cuándo ocurrió (el hito); detectado_at: cuándo lo vimos.
-- notificable: el hecho es reciente; una carga histórica no se avisa.
CREATE TABLE IF NOT EXISTS homes.radar_evento (
  id bigserial PRIMARY KEY,
  proyecto_id text NOT NULL,
  tipo text NOT NULL CHECK (tipo IN ('nueva_operacion', 'nuevo_hito', 'avance_etapa', 'nuevo_dato')),
  detalle jsonb NOT NULL DEFAULT '{}'::jsonb,
  hecho_fecha date,
  detectado_at timestamptz NOT NULL DEFAULT now(),
  notificable boolean NOT NULL
);
CREATE INDEX IF NOT EXISTS radar_evento_proyecto ON homes.radar_evento (proyecto_id, detectado_at DESC);
CREATE INDEX IF NOT EXISTS radar_evento_detectado ON homes.radar_evento (detectado_at DESC) WHERE notificable;
REVOKE ALL ON homes.radar_estado, homes.radar_evento FROM PUBLIC, anon, authenticated;
GRANT SELECT ON homes.radar_estado, homes.radar_evento TO service_role;

CREATE OR REPLACE FUNCTION homes.radar_etapa_orden(p_etapa text)
RETURNS integer
LANGUAGE sql
IMMUTABLE
AS $$
  SELECT array_position(ARRAY['En tramitación', 'Aprobado', 'Gestión', 'Urbanización', 'Edificación'], p_etapa);
$$;

CREATE OR REPLACE FUNCTION homes.refresh_radar_ficha()
RETURNS jsonb
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = homes, pg_catalog
SET statement_timeout = '20min'
AS $$
DECLARE
  v_reglas integer;
  v_eventos integer := 0;
  v_recientes date := current_date - 90;
BEGIN
  REFRESH MATERIALIZED VIEW CONCURRENTLY homes.radar_ficha;
  SELECT max(reglas) INTO v_reglas FROM homes.radar_ficha;

  DROP TABLE IF EXISTS radar_actual;
  CREATE TEMP TABLE radar_actual ON COMMIT DROP AS
  SELECT id AS proyecto_id, etapa, hito, hito_fecha, viviendas,
    GREATEST(superficie_m2, edificabilidad_m2) AS superficie_m2, tiene_promotor
  FROM homes.radar_ficha
  WHERE es_urbanismo AND clase = 'operacion' AND principal;

  -- Primera carga o reglas nuevas: fijar la referencia sin avisar.
  IF NOT EXISTS (SELECT 1 FROM homes.radar_estado WHERE reglas = v_reglas) THEN
    DELETE FROM homes.radar_estado;
    INSERT INTO homes.radar_estado (proyecto_id, reglas, etapa, hito, hito_fecha, viviendas, superficie_m2, tiene_promotor)
    SELECT proyecto_id, v_reglas, etapa, hito, hito_fecha, viviendas, superficie_m2, tiene_promotor FROM radar_actual;
    RETURN jsonb_build_object('referencia', true, 'operaciones', (SELECT count(*) FROM radar_actual), 'eventos', 0);
  END IF;

  INSERT INTO homes.radar_evento (proyecto_id, tipo, detalle, hecho_fecha, notificable)
  SELECT a.proyecto_id, 'nueva_operacion',
    jsonb_build_object('etapa', a.etapa, 'hito', a.hito), a.hito_fecha,
    COALESCE(a.hito_fecha >= v_recientes, false)
  FROM radar_actual a
  LEFT JOIN homes.radar_estado s ON s.proyecto_id = a.proyecto_id
  WHERE s.proyecto_id IS NULL
  UNION ALL
  SELECT a.proyecto_id, 'nuevo_hito',
    jsonb_build_object('antes', s.hito, 'antesFecha', s.hito_fecha, 'despues', a.hito), a.hito_fecha,
    a.hito_fecha >= v_recientes
  FROM radar_actual a
  JOIN homes.radar_estado s ON s.proyecto_id = a.proyecto_id
  WHERE a.hito_fecha > COALESCE(s.hito_fecha, '-infinity'::date)
  UNION ALL
  SELECT a.proyecto_id, 'avance_etapa',
    jsonb_build_object('antes', s.etapa, 'despues', a.etapa), a.hito_fecha,
    COALESCE(a.hito_fecha >= v_recientes, false)
  FROM radar_actual a
  JOIN homes.radar_estado s ON s.proyecto_id = a.proyecto_id
  WHERE homes.radar_etapa_orden(a.etapa) > COALESCE(homes.radar_etapa_orden(s.etapa), 0)
  UNION ALL
  SELECT a.proyecto_id, 'nuevo_dato', jsonb_build_object('campo', d.campo, 'valor', d.valor), a.hito_fecha, true
  FROM radar_actual a
  JOIN homes.radar_estado s ON s.proyecto_id = a.proyecto_id
  CROSS JOIN LATERAL (VALUES
    ('viviendas', to_jsonb(a.viviendas), a.viviendas IS NOT NULL AND s.viviendas IS NULL),
    ('superficie', to_jsonb(a.superficie_m2), a.superficie_m2 IS NOT NULL AND s.superficie_m2 IS NULL),
    ('promotor', to_jsonb(true), a.tiene_promotor AND NOT s.tiene_promotor)
  ) AS d(campo, valor, nuevo)
  WHERE d.nuevo;
  GET DIAGNOSTICS v_eventos = ROW_COUNT;

  INSERT INTO homes.radar_estado AS s (proyecto_id, reglas, etapa, hito, hito_fecha, viviendas, superficie_m2, tiene_promotor)
  SELECT proyecto_id, v_reglas, etapa, hito, hito_fecha, viviendas, superficie_m2, tiene_promotor FROM radar_actual
  ON CONFLICT (proyecto_id) DO UPDATE SET
    etapa = EXCLUDED.etapa, hito = EXCLUDED.hito, hito_fecha = EXCLUDED.hito_fecha,
    viviendas = EXCLUDED.viviendas, superficie_m2 = EXCLUDED.superficie_m2,
    tiene_promotor = EXCLUDED.tiene_promotor, visto_at = now()
  WHERE (s.etapa, s.hito, s.hito_fecha, s.viviendas, s.superficie_m2, s.tiene_promotor)
    IS DISTINCT FROM (EXCLUDED.etapa, EXCLUDED.hito, EXCLUDED.hito_fecha, EXCLUDED.viviendas, EXCLUDED.superficie_m2, EXCLUDED.tiene_promotor);

  RETURN jsonb_build_object('referencia', false, 'operaciones', (SELECT count(*) FROM radar_actual), 'eventos', v_eventos);
END;
$$;
REVOKE ALL ON FUNCTION homes.refresh_radar_ficha() FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION homes.refresh_radar_ficha() TO service_role;

-- Tarjeta de una ficha: campos de la vista + textos leídos del origen
-- (resumen, promotor, constructor, detalle de viviendas, enlace) + el último
-- cambio notificable de los últimos 30 días.
CREATE OR REPLACE FUNCTION homes.radar_tarjeta(f homes.radar_ficha)
RETURNS jsonb
LANGUAGE sql
STABLE
SET search_path = homes, pg_catalog
AS $$
  WITH d AS (
    SELECT x.clave, x.etiqueta, x.valor, x.valor_numero, x.unidad, x.orden,
      ((x.confianza = 'alta')::int * 2 + COALESCE(x.destacado, false)::int + (x.fuente_tipo = 'oficial')::int) AS peso
    FROM homes.proyecto_dato_extra x
    WHERE x.investigacion_id = f.inv_id AND x.publicable AND x.clave IN ('promotor', 'constructor', 'num_viviendas')
  ),
  promotor AS (
    SELECT left(valor, 240) AS nombre, left(etiqueta, 90) AS rol FROM d
    WHERE clave = 'promotor' AND valor !~* 'sin (entidad|identificar)|no (consta|identificad)'
    ORDER BY peso DESC, orden LIMIT 1
  )
  SELECT jsonb_build_object(
    'id', f.id, 'titulo', f.titulo, 'clase', f.clase,
    'operacion', (SELECT left(pa.titulo, 180) FROM homes.asunto a JOIN homes.asunto pa ON pa.id = a.padre_id WHERE a.id = f.asunto_id),
    'municipio', f.municipio, 'municipioSlug', f.municipio_slug, 'provincia', f.provincia,
    'lat', f.lat, 'lng', f.lng, 'ubicacionExacta', f.ubicacion_exacta,
    'etapa', f.etapa, 'instrumento', f.instrumento, 'usos', to_jsonb(f.usos),
    'viviendas', f.viviendas,
    'viviendasTexto', (SELECT left(valor, 220) FROM d WHERE clave = 'num_viviendas' AND valor_numero = f.viviendas ORDER BY peso DESC, orden LIMIT 1),
    'superficieM2', f.superficie_m2, 'edificabilidadM2', f.edificabilidad_m2,
    'promotor', COALESCE((SELECT nombre FROM promotor), NULLIF(btrim(p.bocm_promotor), '')),
    'promotorRol', COALESCE((SELECT rol FROM promotor), CASE WHEN NULLIF(btrim(p.bocm_promotor), '') IS NOT NULL THEN 'Promotor' END),
    'constructor', (SELECT left(valor, 240) FROM d WHERE clave = 'constructor' ORDER BY peso DESC, orden LIMIT 1),
    'hito', f.hito, 'hitoFecha', f.hito_fecha,
    'resumen', (SELECT left(regexp_replace(i.resumen, '\s+', ' ', 'g'), 420) FROM homes.proyecto_investigacion i WHERE i.id = f.inv_id),
    'enlace', COALESCE(NULLIF(p.enlace, ''), NULLIF(p.visor_url, ''), NULLIF(p.bocm_pdf_url, '')),
    'investigado', f.inv_id IS NOT NULL, 'completitud', f.completitud,
    'cambio', (SELECT jsonb_build_object('tipo', e.tipo, 'detalle', e.detalle, 'detectadoAt', e.detectado_at)
      FROM homes.radar_evento e
      WHERE e.proyecto_id = f.id AND e.notificable AND e.detectado_at >= now() - interval '30 days'
      ORDER BY e.detectado_at DESC, e.id DESC LIMIT 1)
  )
  FROM (SELECT 1) one
  LEFT JOIN homes.proyecto p ON p.id = f.id;
$$;
REVOKE ALL ON FUNCTION homes.radar_tarjeta(homes.radar_ficha) FROM PUBLIC, anon, authenticated;

-- Búsqueda paginada. p: {q, provincia, municipio, etapa, uso, instrumento,
-- alcance: novedades|operaciones|archivo, desde, hasta, minViviendas,
-- minSuperficie, conPromotor, conUbicacion, ids[], orden, pagina, porPagina, mapa}.
CREATE OR REPLACE FUNCTION homes.radar_buscar(p jsonb)
RETURNS jsonb
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = homes, pg_catalog
SET statement_timeout = '30s'
AS $$
  WITH params AS (
    SELECT
      COALESCE(NULLIF(p->>'alcance', ''), 'novedades') AS alcance,
      NULLIF(p->>'provincia', '') AS provincia,
      NULLIF(p->>'municipio', '') AS municipio,
      NULLIF(p->>'etapa', '') AS etapa,
      NULLIF(p->>'uso', '') AS uso,
      NULLIF(p->>'instrumento', '') AS instrumento,
      homes.radar_fecha(p->>'desde') AS desde,
      homes.radar_fecha(p->>'hasta') AS hasta,
      CASE WHEN p->>'minViviendas' ~ '^\d{1,9}$' THEN (p->>'minViviendas')::numeric END AS min_viviendas,
      CASE WHEN p->>'minSuperficie' ~ '^\d{1,9}$' THEN (p->>'minSuperficie')::numeric END AS min_superficie,
      COALESCE((p->>'conPromotor')::boolean, false) AS con_promotor,
      COALESCE((p->>'conUbicacion')::boolean, false) AS con_ubicacion,
      CASE WHEN jsonb_typeof(p->'ids') = 'array' THEN ARRAY(SELECT jsonb_array_elements_text(p->'ids')) END AS ids,
      ARRAY(
        SELECT w FROM regexp_split_to_table(
          translate(lower(left(COALESCE(p->>'q', ''), 200)), 'áéíóúàèìòùäëïöüâêîôûñç', 'aeiouaeiouaeiouaeiounc'), '\s+') AS w
        WHERE length(w) > 0
      ) AS palabras,
      COALESCE(NULLIF(p->>'orden', ''), 'reciente') AS orden,
      GREATEST(COALESCE(CASE WHEN p->>'pagina' ~ '^\d{1,6}$' THEN (p->>'pagina')::int END, 1), 1) AS pagina,
      LEAST(GREATEST(COALESCE(CASE WHEN p->>'porPagina' ~ '^\d{1,5}$' THEN (p->>'porPagina')::int END, 25), 1), 5000) AS por_pagina,
      COALESCE((p->>'mapa')::boolean, false) AS mapa
  ),
  base AS (
    SELECT f.id, f.titulo, f.provincia, f.municipio, f.municipio_slug, f.lat, f.lng, f.ubicacion_exacta, f.etapa, f.viviendas, f.superficie_m2, f.edificabilidad_m2, f.tiene_promotor, f.hito_fecha, f.completitud
    FROM homes.radar_ficha f, params x
    WHERE (x.ids IS NULL OR f.id = ANY (x.ids))
      AND (x.ids IS NOT NULL OR x.alcance = 'archivo' OR (f.es_urbanismo AND f.clase = 'operacion' AND f.principal))
      AND (x.ids IS NOT NULL OR x.alcance <> 'novedades' OR f.hito_fecha >= current_date - 365)
      AND (x.provincia IS NULL OR f.provincia = x.provincia)
      AND (x.municipio IS NULL OR f.municipio_slug = x.municipio)
      AND (x.uso IS NULL OR x.uso = ANY (f.usos))
      AND (x.instrumento IS NULL OR f.instrumento = x.instrumento)
      AND (x.desde IS NULL OR f.hito_fecha >= x.desde)
      AND (x.hasta IS NULL OR f.hito_fecha <= x.hasta)
      AND (x.min_viviendas IS NULL OR f.viviendas >= x.min_viviendas)
      AND (x.min_superficie IS NULL OR GREATEST(f.superficie_m2, f.edificabilidad_m2) >= x.min_superficie)
      AND (NOT x.con_promotor OR f.tiene_promotor)
      AND (NOT x.con_ubicacion OR f.ubicacion_exacta)
      AND NOT EXISTS (SELECT 1 FROM unnest(x.palabras) w WHERE position(w IN f.buscar) = 0)
  ),
  filtrado AS (
    SELECT b.* FROM base b, params x WHERE x.etapa IS NULL OR b.etapa = x.etapa
  ),
  pagina_ids AS (
    SELECT f.id, f.viviendas, f.superficie_m2, f.edificabilidad_m2, f.completitud, f.titulo, f.hito_fecha
    FROM filtrado f, params x
    ORDER BY
      CASE WHEN x.orden = 'viviendas' THEN f.viviendas END DESC NULLS LAST,
      CASE WHEN x.orden = 'superficie' THEN GREATEST(f.superficie_m2, f.edificabilidad_m2) END DESC NULLS LAST,
      CASE WHEN x.orden = 'completitud' THEN f.completitud END DESC NULLS LAST,
      CASE WHEN x.orden = 'nombre' THEN f.titulo END ASC,
      f.hito_fecha DESC NULLS LAST, f.completitud DESC, f.id
    OFFSET ((SELECT pagina FROM params) - 1) * (SELECT por_pagina FROM params)
    LIMIT (SELECT por_pagina FROM params)
  ),
  pagina AS (
    SELECT rf AS ficha, row_number() OVER (ORDER BY
      CASE WHEN x.orden = 'viviendas' THEN o.viviendas END DESC NULLS LAST,
      CASE WHEN x.orden = 'superficie' THEN GREATEST(o.superficie_m2, o.edificabilidad_m2) END DESC NULLS LAST,
      CASE WHEN x.orden = 'completitud' THEN o.completitud END DESC NULLS LAST,
      CASE WHEN x.orden = 'nombre' THEN o.titulo END ASC,
      o.hito_fecha DESC NULLS LAST, o.completitud DESC, o.id) AS ord
    FROM pagina_ids o
    JOIN homes.radar_ficha rf ON rf.id = o.id, params x
  )
  SELECT jsonb_build_object(
    'total', (SELECT count(*) FROM filtrado),
    'pagina', (SELECT pagina FROM params),
    'porPagina', (SELECT por_pagina FROM params),
    'filas', COALESCE((SELECT jsonb_agg(homes.radar_tarjeta(pg.ficha) ORDER BY pg.ord) FROM pagina pg), '[]'::jsonb),
    'etapas', COALESCE((SELECT jsonb_object_agg(etapa, n) FROM (SELECT etapa, count(*) n FROM base GROUP BY etapa) e), '{}'::jsonb),
    'resumen', (SELECT jsonb_build_object(
      'municipios', count(DISTINCT municipio_slug),
      'conViviendas', count(*) FILTER (WHERE viviendas IS NOT NULL),
      'viviendas', COALESCE(sum(viviendas), 0),
      'conPromotor', count(*) FILTER (WHERE tiene_promotor),
      'ubicadas', count(*) FILTER (WHERE lat IS NOT NULL)
    ) FROM filtrado),
    'puntos', CASE WHEN (SELECT mapa FROM params) THEN COALESCE((
      SELECT jsonb_agg(jsonb_build_object('id', m.id, 'titulo', m.titulo, 'lat', m.lat, 'lng', m.lng,
        'etapa', m.etapa, 'exacta', m.ubicacion_exacta, 'municipio', m.municipio, 'viviendas', m.viviendas))
      FROM (SELECT * FROM filtrado WHERE lat IS NOT NULL ORDER BY ubicacion_exacta DESC, hito_fecha DESC NULLS LAST LIMIT 2500) m
    ), '[]'::jsonb) END
  );
$$;

-- Opciones de los filtros: provincias y municipios con actividad documentada.
CREATE OR REPLACE FUNCTION homes.radar_opciones()
RETURNS jsonb
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = homes, pg_catalog
SET statement_timeout = '20s'
AS $$
  WITH op AS (
    SELECT * FROM homes.radar_ficha WHERE es_urbanismo AND clase = 'operacion' AND principal
  )
  SELECT jsonb_build_object(
    'actualizado', (SELECT max(generado_at) FROM homes.radar_ficha),
    'total', (SELECT count(*) FROM op),
    'novedades', (SELECT count(*) FROM op WHERE hito_fecha >= current_date - 365),
    'provincias', COALESCE((SELECT jsonb_agg(jsonb_build_object('nombre', provincia, 'total', n, 'novedades', nov) ORDER BY provincia)
      FROM (SELECT provincia, count(*) n, count(*) FILTER (WHERE hito_fecha >= current_date - 365) nov
            FROM op WHERE provincia IS NOT NULL GROUP BY provincia) x), '[]'::jsonb),
    'municipios', COALESCE((SELECT jsonb_agg(jsonb_build_object('slug', municipio_slug, 'nombre', municipio, 'provincia', provincia,
        'total', n, 'novedades', nov) ORDER BY municipio)
      FROM (SELECT municipio_slug, min(municipio) municipio, min(provincia) provincia, count(*) n,
              count(*) FILTER (WHERE hito_fecha >= current_date - 365) nov
            FROM op WHERE municipio_slug IS NOT NULL GROUP BY municipio_slug) x), '[]'::jsonb),
    'usos', (SELECT COALESCE(jsonb_agg(u ORDER BY u), '[]'::jsonb) FROM (SELECT DISTINCT unnest(usos) u FROM op) x),
    'instrumentos', (SELECT COALESCE(jsonb_agg(i ORDER BY i), '[]'::jsonb) FROM (SELECT DISTINCT instrumento i FROM op WHERE instrumento IS NOT NULL) x)
  );
$$;

-- Ficha completa: tarjeta + investigación vigente (datos publicables,
-- hallazgos, huecos) + trámites estructurados.
CREATE OR REPLACE FUNCTION homes.radar_detalle(p_id text)
RETURNS jsonb
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = homes, pg_catalog
SET statement_timeout = '20s'
AS $$
  SELECT jsonb_build_object(
    'tarjeta', homes.radar_tarjeta(f),
    'investigacion', homes.get_proyecto_info_extra(f.id),
    'tramites', COALESCE((
      SELECT jsonb_agg(jsonb_build_object('fecha', homes.radar_fecha(t.fecha), 'tramite', t.tramite, 'organo', t.organo, 'url', t.visor_url)
        ORDER BY homes.radar_fecha(t.fecha) DESC NULLS LAST, t.orden DESC)
      FROM homes.proyecto_tramite t WHERE t.proyecto_id = f.id
    ), '[]'::jsonb)
  )
  FROM homes.radar_ficha f
  WHERE f.id = p_id;
$$;

CREATE OR REPLACE FUNCTION public.radar_buscar(p jsonb)
RETURNS jsonb LANGUAGE sql STABLE SECURITY DEFINER SET search_path = homes, pg_catalog
AS $$ SELECT homes.radar_buscar(p); $$;

CREATE OR REPLACE FUNCTION public.radar_opciones()
RETURNS jsonb LANGUAGE sql STABLE SECURITY DEFINER SET search_path = homes, pg_catalog
AS $$ SELECT homes.radar_opciones(); $$;

CREATE OR REPLACE FUNCTION public.radar_detalle(p_id text)
RETURNS jsonb LANGUAGE sql STABLE SECURITY DEFINER SET search_path = homes, pg_catalog
AS $$ SELECT homes.radar_detalle(p_id); $$;

REVOKE ALL ON FUNCTION homes.radar_buscar(jsonb), homes.radar_opciones(), homes.radar_detalle(text) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.radar_buscar(jsonb), public.radar_opciones(), public.radar_detalle(text) TO anon, authenticated, service_role;

-- Primera referencia de cambios (sin eventos).
SELECT homes.refresh_radar_ficha();

-- Refresco cada tres horas. Si pg_cron no está disponible, programar
-- `SELECT homes.refresh_radar_ficha()` desde el panel.
DO $cron$
BEGIN
  PERFORM cron.schedule('refresh-radar-ficha', '41 */3 * * *', 'SELECT homes.refresh_radar_ficha()');
EXCEPTION WHEN OTHERS THEN
  RAISE WARNING 'radar cron not scheduled: %', SQLERRM;
END
$cron$;
