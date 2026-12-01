"""Etiquetas de contenido del radar («qué se hace», vivienda, promotor, señales).

Una sola fuente de verdad para las reglas:
  * en Python clasifica en bloque en local (python3 reglas.py todo.json salida.json);
  * `python3 reglas.py --sql` genera la función homes.radar_etiquetas_de, que
    aplica exactamente las mismas reglas a las fichas nuevas en cada refresco.

Los patrones están escritos en la sintaxis común de Python y de las expresiones
regulares de Postgres; el límite de palabra se escribe \\y (Postgres) y se
traduce a \\b para Python. Los textos se normalizan igual que homes.radar_plano
(minúsculas, sin tildes) y con los espacios colapsados.
"""
import json, re, sys

# ---------------------------------------------------------------- normalización
_TR = str.maketrans('áéíóúàèìòùäëïöüâêîôûñç·', 'aeiouaeiouaeiouaeiounc.')

def norm(t):
    return re.sub(r'\s+', ' ', (t or '').lower().translate(_TR))

# ---------------------------------------------------------------- reglas
# campo: 'tit' (solo título), 'breve' (título + objeto + instrumento),
#        'todo' (breve o los primeros 900 caracteres del resumen).
HACE = [
    ('nuevo_desarrollo', 'breve', r'plan(es)? parcial|pla parcial|plan de sectorizacion|\yp\.? ?a\.? ?u\.?\y|programa de actuacion urbanistica|sector(es)? (de suelo )?urbanizable|suelo urbanizable (sectorizado|delimitado|no sectorizado)|nuevo sector|sectors? urbanitzables?|urbanizacion del sector'),
    ('reclasificacion', 'todo', r'reclasific|clasificacion (como|de) suelo urbanizable|de (suelo )?(no urbanizable|rustico) a (suelo )?urban|desclasific'),
    ('cambio_uso', 'breve', r'cambio(s)? de uso|cambio de (la )?calificacion|recalific|nueva calificacion|transformacion de(l)? uso|de (uso )?(industrial|terciario|dotacional|oficinas) a (uso )?(residencial|vivienda)|de (uso )?residencial a (uso )?(terciario|hotelero|dotacional)|implantacion del uso'),
    ('mas_edificabilidad', 'breve', r'(incremento|aumento|mayor) (de |del |de la )?(la )?(edificabilidad|aprovechamiento|densidad|numero (maximo )?de viviendas)|(incremento|aumento) de (la )?altura|nueva planta adicional|remonta'),
    ('regeneracion', 'todo', r'regeneracion|renovacion urbana|rehabilitacion (urbana|de edificios|integral|de viviendas)|reforma interior|area de rehabilitacion|\yarru\y|area de regeneracion|reurbanizacion'),
    ('ordenacion_parcela', 'breve', r'estudio(s)? de detalle|ordena(r|cion de)? (los )?volumenes|ordenacion volumetrica|pla de millora urbana|pla especial de volums|plan especial (para|de) (la|el) (finca|parcela|edificio)'),
    ('implantacion_actividad', 'todo', r'control (urbanistico[- ]ambiental )?de usos|implantacion (del|de un|de la) (uso|actividad)|hospedaje|apartamentos turisticos|vivienda(s)? (de uso )?turistic|uso turistico'),
    ('equipamiento', 'breve', r'equipamiento|dotacional|colegio|centro (de salud|educativo|deportivo|cultural|de dia)|residencia (de mayores|de ancianos|para mayores|geriatrica|de estudiantes)|polideportivo|escuela|instituto de ensenanza|biblioteca|centro sociosanitario'),
    ('actividad_economica', 'breve', r'industrial|logistic|nave(s)? |terciario|oficinas|hotel|hotelero|centro comercial|parque empresarial|poligono'),
    ('gestion_suelo', 'breve', r'normalizacion de fincas|proyecto(s)? de urbanizacion|\ypu\.\d|\yu\.? ?[ae]\.? ?\d|\yue[ .-]?\d|reparcelacion|compensacion|expropiacion|unidad de (actuacion|ejecucion)|equidistribucion|convenio urbanistico'),
    ('proteccion_patrimonio', 'breve', r'plan especial de proteccion|pla especial de proteccio|\ypepri\y|catalogo|conjunto historico|bien(es)? de interes cultural|\ybic\y|casco historico|proteccion del patrimonio'),
    ('obra_publica', 'breve', r'obras? de (renovacion|mejora|urbanizacion de la|pavimentacion|reurbanizacion)|asfaltado|pavimentacion|renovacion (y mejora )?(urbana )?de la (avenida|calle|plaza)|proyecto de plaza|projecte de placa|carril bici|pantallas acusticas'),
    ('planeamiento_general', 'tit', r'plan general|normas subsidiarias|normas urbanisticas municipales|\ypgou\y|\ypgom\y|\ynnss\y|\ynum\y|pla general|plan de ordenacion municipal|plan municipal de vivienda'),
    ('ajuste_normativo', 'tit', r'correccion de error|error material|alineacion|rasante|ordenanza|normas? urbanistic|regulacion de|adaptacion (a la|al)|texto refundido|aparcamientos?|suspension de licencias'),
]
# Un plan general «de verdad», no una modificación puntual de un ámbito.
PG_CONCRETO = r'modificaci|\ymp\y|en el (ambito|area|sector)|parcela|calle'
CAMBIO_EN_RESUMEN = r'cambi\w* (de )?(la )?calificacion|recalific|cambio(s)? de uso'
RUIDO = r'\yacta\y|bolsa de (trabajo|empleo)|\ybando\y|fiestas?|dia del|convocatoria|taller de empleo|expediente sancionador|subvencion|reuniones? (sobre|con)|oferta de empleo|proceso selectivo|procedimiento selectivo|tracto sucesivo|presupuestari|licencia (de actividad )?temporal|piscinas|informacion urbanistica -|ordenanza fiscal|impuesto|tasas? (por|de)\y|jornadas|^decreto \d+/\d{4}|^ley \d'
RUIDO_SALVO = r'urban|suelo|vivienda|edifica|parcela'

VIVIENDA = [
    ('protegida', r'\yvpo\y|\yvpp[bl]?\y|\yvpt\y|\yhpo\y|vivienda(s)? (de )?(proteccion|protegida)|proteccion (publica|oficial)|precio (tasado|limitado)|vivienda(s)? asequible|vivienda(s)? de precio'),
    ('unifamiliar', r'unifamiliar|adosad|pareada|chalet'),
    ('colectiva', r'colectiva|plurifamiliar|multifamiliar|bloque abierto|manzana cerrada'),
]

QUIEN = [  # en orden: la primera que encaja
    ('junta_compensacion', r'junta de compensacion|junta de concertacion|agrupacion de interes urbanistico|\yaiu\y'),
    ('cooperativa', r'cooperativa|\ys\.? ?coop'),
    ('publico', r'ayuntamiento|ajuntament|concello|consejeria|conselleria|junta de (andalucia|castilla|extremadura|galicia|comunidades)|gobierno|generalitat|xunta|diputacion|cabildo|ministerio|\ysepes\y|\yemvs?\y|empresa municipal|sociedad (publica|municipal)|instituto (de la vivienda|municipal|valenciano)|\yivima\y|\yavs\y|\yadif\y|autoridad portuaria|comunidad de madrid|\yivvsa\y|\yvisesa\y|\yincasol\y|patronato|mancomunidad|universidad|\ysareb\y'),
    ('privado', r'\ys\.? ?l\.?\y|\ys\.? ?a\.?\y|\yslu\y|sociedad limitada|sociedad anonima|socimi|promociones|inmobiliaria|construcciones|desarrollos|real estate|properties|inversiones|holding'),
]

SENAL = [
    ('venta_suelo', r'enajenacion|subasta|venta de (la |las )?parcela|concurso (publico )?(para la )?(enajenacion|adjudicacion) de (parcelas|suelo|solares)|venta de suelo|derecho de superficie'),
    ('junta_constituida', r'constitucion de la junta de compensacion|constituida la junta|escritura de constitucion'),
    ('licitacion_obra', r'licitacion|adjudicacion de (las )?obras|contrato de obras'),
]

LICENCIA = {'obra nueva': 'obra_nueva', 'primera ocupacion': 'obra_terminada', 'local a vivienda': 'cambio_uso',
            'demolicion': 'demolicion', 'rehabilitacion integral': 'regeneracion', 'obra mayor residencial': 'obra_en_edificio',
            # Fuentes externas (radar_fuentes): certificados energéticos y registros urbanísticos.
            'obra nueva terminada': 'obra_terminada', 'edificio terminado': 'obra_terminada', 'reforma de edificio': 'regeneracion',
            'programa de actuacion integrada': 'gestion_suelo', 'programa de actuacion aislada': 'gestion_suelo',
            'agrupacion de interes urbanistico': 'gestion_suelo'}

USOS_ECONOMICOS = ['Industrial y logístico', 'Terciario', 'Hotelero']

# ---------------------------------------------------------------- Python
_C = {}
def rx(p):
    if p not in _C: _C[p] = re.compile(p.replace(r'\y', r'\b'))
    return _C[p]

def etiquetas_de(fuente, titulo, instrumento, usos, viviendas, es_urbanismo, resumen, objeto, cifras, promotores):
    """Mismos argumentos que homes.radar_etiquetas_de."""
    usos = usos or []
    tit = norm(titulo)
    if fuente == 'licencia':
        e = {'hace:' + LICENCIA.get(norm(titulo.split(' · ')[0]).strip(), 'obra_en_edificio')}
        return sorted(e)
    if es_urbanismo is False or (rx(RUIDO).search(tit) and not rx(RUIDO_SALVO).search(tit)):
        return ['hace:no_urbanistico']
    breve = f'{tit} {norm(objeto)} {norm(instrumento)}'
    res = norm(resumen)[:900]
    e = set()
    for k, campo, p in HACE:
        texto = tit if campo == 'tit' else breve
        if rx(p).search(texto) or (campo == 'todo' and rx(p).search(res)):
            e.add(k)
    if 'planeamiento_general' in e and rx(PG_CONCRETO).search(tit): e.discard('planeamiento_general')
    if rx(CAMBIO_EN_RESUMEN).search(res[:350]): e.add('cambio_uso')
    if instrumento == 'Estudio de detalle': e.add('ordenacion_parcela'); e.discard('nuevo_desarrollo')
    if instrumento == 'Plan parcial': e.add('nuevo_desarrollo')
    if instrumento in ('Gestión urbanística', 'Proyecto de urbanización'): e.add('gestion_suelo')
    if any(u in usos for u in USOS_ECONOMICOS) and 'planeamiento_general' not in e and len(usos) <= 2: e.add('actividad_economica')
    if usos == ['Dotacional']: e.add('equipamiento')
    out = {'hace:' + k for k in e}
    if ('Residencial' in usos or (viviendas or 0) > 0 or 'vivienda' in tit) and 'planeamiento_general' not in e:
        base = f'{breve} {norm(cifras)} {res[:400]}'
        out |= {'viv:' + k for k, p in VIVIENDA if rx(p).search(base)}
    for nombre in (promotores or [])[:3]:
        n = norm(nombre)
        for k, p in QUIEN:
            if rx(p).search(n): out.add('quien:' + k); break
    if rx(r'junta de compensacion').search(breve): out.add('quien:junta_compensacion')
    senal = f'{breve} {res[:600]}'
    out |= {'senal:' + k for k, p in SENAL if rx(p).search(senal)}
    return sorted(out)

def entradas(f, fuente):
    """Prepara los argumentos a partir de una ficha descargada (como hace homes.radar_etiquetar)."""
    datos = f.get('datos') or []
    objeto = ' '.join(v for b, k, et, v in datos if b == 'programa' or norm(et).startswith(('objeto', 'actividad', 'contenido')))
    cifras = ' '.join(f'{et} {v}' for b, k, et, v in datos if b in ('cifras', 'programa'))
    promotores = [v for b, k, et, v in datos if b == 'actores' and k == 'promotor']
    resumen = f.get('resumen') if fuente == 'planeamiento' else f.get('buscar')
    return (fuente, f.get('titulo') or '', f.get('instrumento'), f.get('usos'), f.get('viviendas'),
            f.get('es_urbanismo') if fuente == 'planeamiento' else None, resumen, objeto, cifras, promotores)

# ---------------------------------------------------------------- SQL
def q(s): return "'" + s.replace("'", "''") + "'"

def sql():
    hace = ',\n    '.join(f'({q(k)}, {q(c)}, {q(p)})' for k, c, p in HACE)
    viv = ',\n    '.join(f'({q(k)}, {q(p)})' for k, p in VIVIENDA)
    quien = ',\n    '.join(f'({q(k)}, {q(p)})' for k, p in QUIEN)
    senal = ',\n    '.join(f'({q(k)}, {q(p)})' for k, p in SENAL)
    lic = ' '.join(f'WHEN {q(k)} THEN {q("hace:" + v)}' for k, v in LICENCIA.items())
    return f"""-- Generado por analisis/etiquetas/reglas.py: no editar a mano.
CREATE OR REPLACE FUNCTION homes.radar_norm(p text)
RETURNS text LANGUAGE sql IMMUTABLE PARALLEL SAFE
AS $$ SELECT regexp_replace(translate(lower(COALESCE(p, '')), 'áéíóúàèìòùäëïöüâêîôûñç·', 'aeiouaeiouaeiouaeiounc.'), '\\s+', ' ', 'g'); $$;

CREATE OR REPLACE FUNCTION homes.radar_etiquetas_de(
  p_fuente text, p_titulo text, p_instrumento text, p_usos text[], p_viviendas double precision,
  p_es_urbanismo boolean, p_resumen text, p_objeto text, p_cifras text, p_promotores text[])
RETURNS text[]
LANGUAGE plpgsql IMMUTABLE PARALLEL SAFE
SET search_path = homes, pg_catalog
AS $f$
DECLARE
  tit text := homes.radar_norm(p_titulo);
  breve text;
  res text;
  e text[] := '{{}}';
  o text[] := '{{}}';
  r record;
  n text;
  usos text[] := COALESCE(p_usos, '{{}}');
BEGIN
  IF p_fuente = 'licencia' THEN
    RETURN ARRAY[CASE trim(homes.radar_norm(split_part(p_titulo, ' · ', 1))) {lic} ELSE 'hace:obra_en_edificio' END];
  END IF;
  IF p_es_urbanismo IS FALSE OR (tit ~ {q(RUIDO)} AND tit !~ {q(RUIDO_SALVO)}) THEN
    RETURN ARRAY['hace:no_urbanistico'];
  END IF;
  breve := tit || ' ' || homes.radar_norm(p_objeto) || ' ' || homes.radar_norm(p_instrumento);
  res := left(homes.radar_norm(p_resumen), 900);
  FOR r IN SELECT * FROM (VALUES
    {hace}) AS t(k, campo, p)
  LOOP
    IF (CASE WHEN r.campo = 'tit' THEN tit ELSE breve END) ~ r.p OR (r.campo = 'todo' AND res ~ r.p) THEN
      e := e || r.k;
    END IF;
  END LOOP;
  IF 'planeamiento_general' = ANY (e) AND tit ~ {q(PG_CONCRETO)} THEN e := array_remove(e, 'planeamiento_general'); END IF;
  IF left(res, 350) ~ {q(CAMBIO_EN_RESUMEN)} THEN e := e || 'cambio_uso'::text; END IF;
  IF p_instrumento = 'Estudio de detalle' THEN e := array_remove(e, 'nuevo_desarrollo') || 'ordenacion_parcela'::text; END IF;
  IF p_instrumento = 'Plan parcial' THEN e := e || 'nuevo_desarrollo'::text; END IF;
  IF p_instrumento IN ('Gestión urbanística', 'Proyecto de urbanización') THEN e := e || 'gestion_suelo'::text; END IF;
  IF usos && {q('{' + ','.join('"' + u + '"' for u in USOS_ECONOMICOS) + '}')}::text[] AND NOT ('planeamiento_general' = ANY (e)) AND cardinality(usos) <= 2 THEN
    e := e || 'actividad_economica'::text;
  END IF;
  IF usos = ARRAY['Dotacional'] THEN e := e || 'equipamiento'::text; END IF;
  SELECT COALESCE(array_agg(DISTINCT 'hace:' || x), '{{}}') INTO o FROM unnest(e) x;
  IF ('Residencial' = ANY (usos) OR COALESCE(p_viviendas, 0) > 0 OR position('vivienda' in tit) > 0) AND NOT ('planeamiento_general' = ANY (e)) THEN
    FOR r IN SELECT * FROM (VALUES
      {viv}) AS t(k, p)
    LOOP
      IF (breve || ' ' || homes.radar_norm(p_cifras) || ' ' || left(res, 400)) ~ r.p THEN o := o || ('viv:' || r.k); END IF;
    END LOOP;
  END IF;
  FOREACH n IN ARRAY COALESCE(p_promotores[1:3], '{{}}') LOOP
    FOR r IN SELECT * FROM (VALUES
      {quien}) AS t(k, p)
    LOOP
      IF homes.radar_norm(n) ~ r.p THEN o := o || ('quien:' || r.k); EXIT; END IF;
    END LOOP;
  END LOOP;
  IF breve ~ 'junta de compensacion' THEN o := o || 'quien:junta_compensacion'::text; END IF;
  FOR r IN SELECT * FROM (VALUES
    {senal}) AS t(k, p)
  LOOP
    IF (breve || ' ' || left(res, 600)) ~ r.p THEN o := o || ('senal:' || r.k); END IF;
  END LOOP;
  RETURN ARRAY(SELECT DISTINCT x FROM unnest(o) x ORDER BY x);
END;
$f$;
"""

if __name__ == '__main__':
    if sys.argv[1] == '--sql':
        print(sql()); sys.exit()
    d = json.load(open(sys.argv[1]))
    out = {}
    for f in d['fichas']: out[f['id']] = etiquetas_de(*entradas(f, 'planeamiento'))
    for f in d['lic']: out[f['id']] = etiquetas_de(*entradas(f, 'licencia'))
    for f in d['anu']: out[f['id']] = etiquetas_de(*entradas(f, 'anuncio'))
    json.dump(out, open(sys.argv[2], 'w'), ensure_ascii=False)
    print(len(out))
