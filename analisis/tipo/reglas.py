"""Tipo de registro de cada ficha de Radar (lista cerrada, versionada).

Una sola fuente de verdad para las reglas, como analisis/etiquetas/reglas.py:
  * en Python clasifica en bloque en local:  python3 reglas.py fichas.jsonl.gz salida.json
  * `python3 reglas.py --sql` genera homes.radar_tipo_de, que aplica las mismas
    reglas a las fichas nuevas en cada refresco (homes.radar_tipificar).

Los patrones usan la sintaxis común de Python y de Postgres: \\y es límite de palabra
(se traduce a \\b en Python). El texto se normaliza como homes.radar_norm
(minúsculas, sin tildes, espacios colapsados).

La regla devuelve (tipo, motivo). Si no hay señal suficiente devuelve tipo None
(«dudoso»): esas fichas las clasifica el LLM en local por lotes (llm_dudosos.py) y,
mientras tanto, se usa el tipo provisional de `provisional()`.
"""
import gzip
import json
import re
import sys
import unicodedata

VERSION = 'tipo-2026-12-05.3'

# ------------------------------------------------------------------ tipos
TIPOS = [
    # código, etiqueta para el cliente, descripción corta
    ('urbanistica', 'Operación urbanística', 'Planeamiento, gestión y urbanización: planes, estudios de detalle, reparcelaciones, PAI, proyectos de urbanización, convenios'),
    ('obra', 'Licencia u obra', 'Licencias, primeras ocupaciones, cédulas y certificados de edificios, y obra pública: proyectos, licitaciones y adjudicaciones de obras'),
    ('actividad', 'Actividad o medio ambiente', 'Licencias de actividad, calificación y evaluación ambiental de proyectos, energía, usos excepcionales en suelo rústico'),
    ('patrimonio', 'Patrimonio o suelo público', 'Venta, cesión o arrendamiento de suelo e inmuebles públicos, concesiones demaniales, expropiaciones, vías pecuarias'),
    ('normativa', 'Normativa general', 'Ordenanzas y reglamentos no urbanísticos, normas autonómicas y estatales sin ámbito'),
    ('otro', 'Otro trámite municipal', 'Presupuesto, personal, órganos de gobierno, tasas, servicios, cultura, notificaciones'),
]
CODIGOS = [t[0] for t in TIPOS]

# ------------------------------------------------------------------ normalización
# Como homes.radar_tipo_norm: NFC (89 fichas traen las tildes descompuestas), minúsculas, sin tildes,
# «_» como separador («NORMAS_APLICABLES_UE13») y espacios colapsados.
_ORIG, _DEST = 'áéíóúàèìòùäëïöüâêîôûñç·_', 'aeiouaeiouaeiouaeiounc. '
_TR = str.maketrans(_ORIG, _DEST)


def norm(t):
    return re.sub(r'\s+', ' ', unicodedata.normalize('NFC', t or '').lower().translate(_TR))


# ------------------------------------------------------------------ patrones
# Asunto ajeno al urbanismo, en el título. Gana al instrumento (que a veces está mal:
# «Ordenanza de aguas» con instrumento «Plan general»). En orden: la primera que encaja.
AJENO = [
    ('actividad', r'calificacion ambiental|l?licencia (municipal )?de (actividad|apertura|funcionamiento)|l?licencia ambiental|actividad(es)? clasificada|autorizacion ambiental|evaluacion de impacto ambiental (ordinaria|simplificada)? ?(del|de la|de un|de una) (proyecto|instalacion|explotacion|planta|parque|linea)|declaracion de impacto ambiental (del|de la) (proyecto|instalacion|planta|parque|linea)|comunicacion ambiental|apertura de (establecimiento|actividad)|establecimiento de hosteleria|(planta|instalacion|huerto|parque|central) (solar )?(fotovoltaic|solar|eolic|de biogas|de biometano|de hidrogeno|termosolar)|fotovoltaic|aerogenerador|\yeolic|linea(s)? (electrica|aerea|subterranea|de (alta|media|baja) tension|de evacuacion)|subestacion|centro de transformacion|\ykv\y|gasoducto|autorizacion de vertido|vertidos? (de|a) (aguas|cauce)|explotacion (minera|ganadera|porcina|avicola|agricola)|granja(s)? (avicola|porcina|de (cerdos|gallinas|pollos|vacuno|porcino))|explotacion de (la |una )?(cantera|gravera)|aprovechamiento de aguas|concesion de aguas|hidrogeno|metanol|biomasa|biogas|antena|telefonia movil|fibra optica'),
    ('otro', r'presupuest|credito(s)? (extraordinario|extraordinarios)|suplemento(s)? de credito|suplement de credit|modificacio de credit|credit extraordinari|domiciliacion|tributos|modificacion(es)? (presupuestaria|de credito)|transferencia(s)? de credito|cuenta general|\yremanente|plantilla (de personal|organica|municipal)|relacion de puestos|\yrpt\y|retribucion|proceso selectivo|procedimiento selectivo|oferta (publica )?de empleo|bolsa de (trabajo|empleo)|convocatoria (de|del|para) (una|la|las|el|\d)|\yplaza(s)? de (tecnic|auxiliar|administrativ|agente|policia|operari|arquitect|ingenier|letrad|conserje|peon|oficial|monitor)|oposicion(es)?\y|concurso[- ]oposicion|nombramiento|\ycese\y|toma de posesion|junta de gobierno|delegacion(es)? de (competencias|atribuciones|funciones)|teniente(s)? de alcalde|regimen de sesiones|sesion (ordinaria|extraordinaria)|pleno (ordinario|extraordinario)|convocatoria del pleno|orden del dia|\yactas?\y (de|del) (pleno|sesion)|juez de paz|elecciones|padron(es)? (municipal|de habitantes|fiscal|cobratori|de (la )?tasa|tasa|\d{4})|\ytasa(s)? (por|de|del)\y|ordenanza(s)? fiscal|ordenanca fiscal|\ytaxa\y|\yimpost (sobre|de)|impuesto|precio(s)? public|tarifa|\ytaxi|auto-?taxi|cementerio|funerari|\ynicho|sepultura|subvencion|ayudas? (para|a|de) (la|el|los|las)? ?(contratacion|familias|asociaciones|deportistas|alquiler|estudiantes|emprendedores|comercio|autonomos)|becas?\y|fiestas?\y|festejos|carnaval|concierto|cuentacuentos|masterclass|exposicion (de pintura|fotografica)|taller(es)? de (empleo|formacion|lectura|pintura|teatro|musica|cocina|manualidades|memoria)|curso de|jornadas?\y|semana (cultural|santa)|feria (de|del)|mercadillo|venta ambulante|vehiculo(s)? (abandonad|en situacion de abandono)|notificacion(es)? (fallida|por comparecencia|infructuosa)|edicto de notificacion|expediente sancionador|sancion(es)?\y|multas?\y|recurso de reposicion|contrato (de|del) (suministro|servicio)|suministro de|servicio(s)? de (limpieza|recogida|ayuda a domicilio|transporte|comedor|socorrismo|mantenimiento|conserjeria)|recogida de residuos|explotacion del bar|\ybar (de|del) (la|las|el|los)? ?(piscina|polideportivo|hogar)|proteccion civil|voluntari(os|ado)\y|honores y distinciones|hijo predilecto|hermanamiento|proceso participativo de presupuestos|presupuestos participativos|curso(s)? (gratuito|de|online)|formacion (gratuita|para|en)|bases del concurso|concurso (de|del) (paellas|fotografia|dibujo|pintura|carteles|belenes|disfraces|relatos|cuentos)|cobranza|recaudacion|padron fiscal|plantilla|bandera|\yescudo|carta de servicios|guardia urbana|policia local|extraescolar|plazas disponibles|inscripcion|matricula|escuela (de musica|municipal de)|exaltacion|tribunal de cuentas|inmatriculacion|autoliquidacion|plan (local )?de emergencia|proteccion civil|\yduprocim|agenda (urbana|2030)|movilidad (urbana )?sostenible|\ypmus\y|energia sostenible|\ypaes\y|igualdad|conciliacion|juventud|deportes?\y'),
    ('normativa', r'ordenanza|ordenanca|reglamento|reglament\y|\ydecreto[- ]ley|\yreal decreto\y|^ley \d|^decreto \d+/\d{4}|plan basico autonomico|directrices de ordenacion del territorio'),
    ('patrimonio', r'enajenacion|subasta|venta de (la |las |los |el )?(parcela|solar|finca|inmueble|vivienda|local|suelo|bien)|concesion (administrativa|demanial|de uso|del uso|para (el|la) (uso|explotacion|ocupacion))|uso privativo|\yquiosco|\ykiosco|arrendamiento (de|del) (una|un|la|el|las|los)? ?(vivienda|local|finca|parcela|nave|inmueble|solar|terreno|bien)|cesion (gratuita )?(de uso )?(de|del) (la |el |una |un )?(parcela|solar|terreno|inmueble|edificio|local|finca|bien)|permuta|desafectacion|mutacion demanial|inventario (municipal )?de bienes|patrimonio municipal del suelo|via(s)? pecuaria|dominio publico|recuperacion de oficio|monte(s)? (publico|vecinal|de utilidad publica)|derecho de superficie|expropiacion forzosa|justiprecio|ocupacion temporal'),
    ('obra', r'licitacion|adjudicacion (del contrato )?de (las |la )?obra|contrato (de|del) obra|(proyecto|obras?) (basico y )?de ejecucion|obras? de (reparacion|mejora|renovacion|pavimentacion|asfaltado|acondicionamiento|rehabilitacion|construccion|ampliacion|reforma|adecuacion|sustitucion|instalacion|conservacion|mantenimiento|demolicion|cubierta)|asfaltad|pavimentacion|reasfaltado|acerado|alumbrado( publico)?|abastecimiento|saneamiento|alcantarillado|colector|tuberia|deposito de agua|\yedar\y|depuradora|estacion depuradora|bombeo|(construccion|obras?|proyecto|ampliacion|reforma|mejora|rehabilitacion|cubierta|cubricion|adecuacion|licitacion)\y.{0,40}\y(pabellon|piscina|polideportivo|campo de futbol|pista)|nuevo (pabellon|polideportivo)|area de autocaravanas|urbanizacion (de|del) (la |el )?(calle|vial|avenida|plaza|camino|paseo|acceso|travesia)|\yc\.? ?p\.? ?[a-z]{1,3}-?\d|carril bici|(obra|proyecto|construccion|mejora|ensanche|acondicionamiento|reparacion|rehabilitacion|variante|desdoblamiento|licitacion)s?\y.{0,40}\y(de la |del |de un |de una |de )?(carretera|travesia|glorieta|rotonda|puente|pasarela)|l?licencia(s)? (de|municipal de) obra|l?licencia urbanistica|reurbanizacion (de|del) (la |el )?(calle|vial|avenida|plaza|camino|paseo|acceso|travesia)|declaracion responsable (de|para) obra|primera ocupacion|cedula de habitabilidad|certificado (de eficiencia )?energetico|orden de ejecucion|ruina|demolicion|electrificacion'),
]

# Excepciones: el título nombra un instrumento urbanístico aunque encaje un patrón ajeno
# («ordenanza de edificación», «modificación puntual del PGOU para ... piscina»,
#  «expropiación de la UE-3», «proyecto de urbanización del sector»).
URB = r'plan(es)? (general|parcial|especial|de ordenacion|de sectorizacion|director|de reforma interior|de mejora urbana)|\yp\.? ?g\.? ?o\.? ?u\.?\y|\ypgom\y|\yp\.? ?e\.? ?r\.? ?i\.?\y|\ypepri\y|normas subsidiarias|normas urbanisticas|\ynnss\y|modificacion puntual|modificacion (no )?(sustancial|estructural|pormenorizada)|\ymp\.? ?\d|\ympgm\y|\ypgm\y|pla (general|parcial|especial|de millora)|\yppu\y|\ypmu\y|estudio(s)? de detalle|\ye\.? ?d\.? ?\d|reparcel|compensacion|uso excepcional|suelo rustico|suelo no urbanizable|proyecto de actuacion|autorizacion excepcional|actuacion(es)? (especificas )?de interes publico|uso provisional|equidistribucion|normalizacion de fincas|unidad(es)? de (actuacion|ejecucion)|\yu\.? ?[ae]\.? ?-? ?\d|\yue[ .-]?\d|actuacion (aislada|integrada)|\ypai\y|programa de actuacion|agrupacion de interes urbanistico|junta de compensacion|proyecto(s)? de urbanizacion|(obras de )?urbanizacion (del|de la|de los) (sector|unidad|plan|ambito|poligono|ue|ua|area)|sector(es)? (de suelo )?(urbanizable|urbano|\d|[a-z]{1,4}[- ]?\d)|suelo urbanizable|reclasificacion|recalificacion|convenio urbanistico|catalogo (de|del) (bienes|patrimonio|edificios|proteccion|elementos)|ordenanza.{0,60}(licencias? (urbanistica|de obra|de ocupacion|de primera)|edificacion|urbanizacion|construccion)|ordenanza(s)? (municipal(es)? )?(de (la )?edificacion|urbanistic|de urbanizacion|de construccion|reguladora de (la )?(edificacion|urbanizacion|construccion)|de (usos|titulos habilitantes|intervencion urbanistica))|alineacion(es)?|rasante|ordenacion (pormenorizada|detallada|estructural|urbanistica|volumetrica)|area de (planeamiento|reparto|rehabilitacion|regeneracion)|\yarru?\y|\yape\.?\s?\d|\yapr\.?\s?\d|\yapi\.?\s?\d|\yapd\y|plan de (vivienda|accion territorial|ordenacion del territorio|ordenacion municipal)|texto refundido|avance (del|de) (plan|planeamiento)|planeamiento|planejament|urbanistic|urbanisti|vivienda(s)? (protegida|de proteccion)|reserva de suelo|\ypgo\y|\yp\.g\.o\.|reforma interior|plano(s)? (n\.? ?\d+ )?(de |d.)?(la )?(ordenacion|ordenacio|zonificacion|calificacion|clasificacion|usos del suelo|gestion)|planol|planimetria|plan (insular|territorial|director|de informacion del territorio)|parcelacion|parcel.lacio|segregacion|agregacion de (parcelas|fincas)|estudio(s)? de implantacion|interpretacion (n|del|de la|num)|integracion paisajistica|ambiental (y territorial )?estrategic|\yed (per|de|para|del|en)\y|^pe\y|\ysaur?\y|\ysuz\y|\yuzp?\y|\ysub\y|\ysunc?\y|\yp[oeru]\.\d\d\.\d{3}|ficha(s)? de (zona|ambito|ordenacion)|zonificacion|edificabilidad|aprovechamiento urbanistico|\yaa[ .-]?\d'

# Cuando el título nombra a la vez un instrumento urbanístico y un asunto ajeno, el ajeno
# solo gana si es uno de estos (el instrumento es solo el marco: «calificación ambiental ...
# en el sector 4», «licitación de las obras de urbanización», «quiosco en la UE-30»).
DOMINA = {
    'actividad': r'calificacion ambiental|l?licencia (municipal )?de (actividad|apertura)|establecimiento de hosteleria|fotovoltaic|\yeolic|aerogenerador|termosolar|hidrogeno|biogas|biometano|linea(s)? (electrica|aerea|subterranea|de (alta|media) tension|de evacuacion)|subestacion|fibra optica|antena|telefonia',
    'obra': r'licitacion|adjudicacion|contrato de obra',
    'otro': r'presupuest|credito|\ytasa|\ytaxa\y|impuesto|ordenanza fiscal|ordenanca fiscal|proceso selectivo|bases (de|para) (la )?convocatoria|convocatoria (de|para) (una|un|dos|tres|\d)|\yplaza(s)? de (tecnic|auxiliar|administrativ|agente|policia|operari|arquitect|ingenier|letrad|conserje|peon|oficial|monitor)|junta de gobierno',
    'patrimonio': r'quiosco|kiosco|concesion (administrativa|demanial|de uso)|uso privativo|enajenacion|subasta|arrendamiento|permuta',
}

# El título empieza nombrando el instrumento: el asunto es ese instrumento (regla 1 de la guía).
INSTRUMENTO_PRIMERO = r'^(\d+[.)-]? )?(aprobacion (inicial|provisional|definitiva) (de la |del |de )?)?(plan (general|parcial|especial|de reforma interior)|pla (general|parcial|especial|de millora)|proyecto de urbanizacion|projecte d.urbanitzacio|estudio de detalle|modificacion (puntual|menor|n)|modificacio puntual|normas (subsidiarias|urbanisticas)|programa de actuacion integrada|reparcelacion|proyecto de reparcelacion)'

# Instrumento asignado por el extractor → tipo (cuando no hay asunto ajeno en el título).
INSTRUMENTO = {
    'Plan general': 'urbanistica', 'Plan especial': 'urbanistica', 'Plan parcial': 'urbanistica',
    'Estudio de detalle': 'urbanistica', 'Gestión urbanística': 'urbanistica', 'Convenio': 'urbanistica',
    'Proyecto de urbanización': 'urbanistica', 'Catálogo y protección': 'urbanistica',
    'Vivienda protegida': 'urbanistica', 'Evaluación ambiental': 'urbanistica',
    'Licencia': 'obra', 'Certificado energético': 'obra', 'Cédula de habitabilidad': 'obra',
    'Licitación de obra': 'obra', 'Adjudicación de obra': 'obra',
    'Licencia de actividad': 'actividad', 'Venta de suelo y patrimonio': 'patrimonio',
    'Expropiación': 'patrimonio', 'Ordenanza': 'normativa',
}

# Clase del anuncio (tablón municipal) → tipo.
CLASE_ANUNCIO = {
    'planeamiento': 'urbanistica', 'urbanismo_otro': 'urbanistica', 'convenio': 'urbanistica',
    'vivienda_protegida': 'urbanistica', 'licencia_obra': 'obra', 'contratacion_licitacion': 'obra',
    'contratacion_adjudicacion': 'obra', 'ambiental': 'actividad', 'energia': 'actividad',
    'licencia_actividad': 'actividad', 'enajenacion_patrimonio': 'patrimonio', 'expropiacion': 'patrimonio',
    'normativa': 'normativa', 'bando_aviso': 'otro', 'otros': None,
}

# Señal mínima de ámbito para los registros de visores de planeamiento («Sector "El Quint"», «UBA-1.2»,
# «Z21-P11.S — Suelo Urbano Consolidado»).
REGISTRO_URB = r'urbaniz|urbanis|zonificaci|estudis? de detall|memoria (ambiental|justificativa)|\ymem just|\y(pri|pu|pemu|pmu|eae|residencial|densidad|macrosector|subsector|poum|pxom|pxou|dsu|expropiacion|avance|avanc|mpg|calificacion|qualificacio|pp|ppi|sur|sup|su|sau|ua|ue|ur|pau|pe|ped|peri|rp|sg|nucleo|plano|planos|solares|sector|sectores|sectors|dotacional|suelo|ambito|ambit|zona|poligono|poligon|area|unidad|manzana|parcela|plan|pla|estudio|tomo|ordenacion|ordenacio|normas|modificacion|modificacio|catalogo|equipamiento|sistema general|sg[a-z]*)\y|(^|[^a-z0-9])[a-z]{1,6} ?[./-]? ?\d|^(?!(anti|auto|semi|post|pre|pro|ex|co|bio|eco|micro|super|inter|tele|multi|mini|socio)-)[a-z]{2,4}-[a-z]{3,}|\([a-z]{1,5}[- .]?([a-z]{1,5}[- .]?)?\d'

UUID = r'^[0-9a-f]{8}-[0-9a-f]{4}-'
# Registros sin señal de ámbito que hablan de obras o de un proyecto.
OBRA_REGISTRO = r'\y(obras?|obres|proyectos?|projectes?|condicionament|acondicionamiento|reforma|rehabilitacio|construccion|construccio|ampliacion|ampliacio)\y'

# Títulos sin contenido (nombres de fichero, páginas de portal, metacomentarios).
VACIO = r'^[\w .,_()-]{0,60}\.(pdf|docx?|zip|dwg|jpe?g|kmz)\y|^\d[\d-]{8,}|\yes (un|el nombre de un|la denominacion|el documento|un archivo|un documento)\y|^(transparencia|urbanismo|ordenanzas|instrumentos de planeamiento|expedientes urbanisticos|anuncios|edictos|tablon)\y.{0,40}$'


# ------------------------------------------------------------------ límites de palabra
def palabra(p):
    """Antepone \\y a cada alternativa de primer nivel que empieza por letra o paréntesis, para que
    «curso de» no case con «concurso de», ni «licitacion» con «felicitacion», ni «antena» con «seixantena»."""
    partes, nivel, actual = [], 0, ''
    i = 0
    while i < len(p):
        ch = p[i]
        if ch == '\\':
            actual += p[i:i + 2]
            i += 2
            continue
        if ch == '(':
            nivel += 1
        elif ch == ')':
            nivel -= 1
        if ch == '|' and nivel == 0:
            partes.append(actual)
            actual = ''
        else:
            actual += ch
        i += 1
    partes.append(actual)
    return '|'.join(a if not a or not (a[0].isalpha() or a[0] == '(') else '\\y' + a for a in partes)


AJENO = [(t, palabra(p)) for t, p in AJENO]
URB = palabra(URB)
DOMINA = {t: palabra(p) for t, p in DOMINA.items()}

# ------------------------------------------------------------------ Python
_C = {}


def rx(p):
    if p not in _C:
        _C[p] = re.compile(p.replace(r'\y', r'\b'))
    return _C[p]


def ajeno(texto):
    for tipo, p in AJENO:
        m = rx(p).search(texto)
        if m:
            return tipo, m.group(0)
    return None, None


def tipo_de(fuente, clase, categoria, instrumento, titulo, objeto, es_urbanismo):
    """(tipo, motivo). Mismos argumentos que homes.radar_tipo_de. tipo None = dudoso."""
    tit = norm(titulo)
    if fuente == 'licencia':
        return 'obra', 'fuente:licencia'
    urb = rx(URB).search(tit)
    t_aj, m_aj = ajeno(tit)
    if t_aj and not urb:
        return t_aj, f'titulo:{m_aj}'
    if urb and rx(INSTRUMENTO_PRIMERO).search(tit):
        return 'urbanistica', f'titulo:{urb.group(0)}'
    if urb:
        # Un instrumento urbanístico nombrado en el título manda, salvo que el asunto
        # sea claramente de otro tipo y el instrumento solo sea el marco
        # («calificación ambiental ... en el sector 4», «licitación de las obras de urbanización»).
        for t, p in DOMINA.items():
            m = rx(p).search(tit)
            if m:
                return t, f'titulo:{m.group(0)}'
        return 'urbanistica', f'titulo:{urb.group(0)}'
    if fuente == 'anuncio':
        t = CLASE_ANUNCIO.get(clase or '')
        if t:
            return t, f'clase:{clase}'
    if instrumento in INSTRUMENTO:
        return INSTRUMENTO[instrumento], f'instrumento:{instrumento}'
    obj = norm(objeto)[:600]
    if obj:
        urb_o = rx(URB).search(obj)
        t_o, m_o = ajeno(obj)
        if urb_o and not t_o:
            return 'urbanistica', f'objeto:{urb_o.group(0)}'
        if t_o and not urb_o:
            return t_o, f'objeto:{m_o}'
    if rx(VACIO).search(tit):
        # Documento o página de un portal de planeamiento sin asunto propio.
        if fuente == 'planeamiento' and clase in ('documento', 'registro'):
            return 'urbanistica', 'titulo:documento'
        return None, 'titulo:vacio'
    if fuente == 'planeamiento' and clase == 'registro':
        # Ámbitos de los registros y visores de planeamiento (SITMURCIA, visores autonómicos), si hay
        # alguna señal de ámbito; sin ninguna, no se da por urbanístico (revisión del 5-dic).
        m = None if rx(UUID).search(tit) else rx(REGISTRO_URB).search(tit)
        if m:
            return 'urbanistica', f'registro:{m.group(0)}'
        m = rx(OBRA_REGISTRO).search(tit)
        if m:
            return 'obra', f'registro:{m.group(0)}'
        return 'otro', 'registro:sin_senal'
    return None, 'sin_senal'


def provisional(fuente, clase, es_urbanismo, etiquetas):
    """Tipo mientras el LLM no decide un dudoso: lo que hoy dice el sistema."""
    if fuente == 'licencia':
        return 'obra'
    if es_urbanismo is False or 'hace:no_urbanistico' in (etiquetas or []):
        return 'otro'
    return 'urbanistica'


def clasificar(f):
    t, motivo = tipo_de(f.get('fuente'), f.get('clase'), f.get('categoria'), f.get('instrumento'),
                        f.get('titulo'), f.get('objeto'), f.get('es_urbanismo'))
    return t, motivo


# ------------------------------------------------------------------ SQL
def q(s):
    return "'" + s.replace("'", "''") + "'"


def sql():
    aj = ',\n    '.join(f'({i}, {q(t)}, {q(p)})' for i, (t, p) in enumerate(AJENO))
    ins = ' '.join(f'WHEN {q(k)} THEN {q(v)}' for k, v in INSTRUMENTO.items())
    cla = ' '.join(f'WHEN {q(k)} THEN {q(v)}' for k, v in CLASE_ANUNCIO.items() if v)
    tipos = ', '.join(q(c) for c in CODIGOS)
    domina = '\n'.join(f"    t := substring(tit FROM {q('(' + p + ')')}); IF t IS NOT NULL THEN RETURN ARRAY[{q(k)}, 'titulo:' || t]; END IF;" for k, p in DOMINA.items())
    return f"""-- Generado por analisis/tipo/reglas.py ({VERSION}): no editar a mano.
-- Normalización propia del tipo (no se toca homes.radar_norm, que usan las etiquetas).
CREATE OR REPLACE FUNCTION homes.radar_tipo_norm(p text)
RETURNS text LANGUAGE sql IMMUTABLE PARALLEL SAFE
AS $f$ SELECT regexp_replace(translate(lower(normalize(COALESCE(p, ''), NFC)), {q(_ORIG)}, {q(_DEST)}), '\\s+', ' ', 'g'); $f$;
REVOKE ALL ON FUNCTION homes.radar_tipo_norm(text) FROM PUBLIC, anon, authenticated;

CREATE OR REPLACE FUNCTION homes.radar_tipo_ajeno(p text)
RETURNS text[] LANGUAGE sql IMMUTABLE PARALLEL SAFE
SET search_path = homes, pg_catalog
AS $f$
  SELECT ARRAY[a.tipo, substring(p FROM '(' || a.patron || ')')] FROM (VALUES
    {aj}) AS a(orden, tipo, patron)
  WHERE p ~ a.patron ORDER BY a.orden LIMIT 1;
$f$;
REVOKE ALL ON FUNCTION homes.radar_tipo_ajeno(text) FROM PUBLIC, anon, authenticated;

-- Devuelve {{tipo, motivo}}; tipo NULL = dudoso (lo decide el LLM en local).
CREATE OR REPLACE FUNCTION homes.radar_tipo_de(
  p_fuente text, p_clase text, p_categoria text, p_instrumento text, p_titulo text, p_objeto text, p_es_urbanismo boolean)
RETURNS text[]
LANGUAGE plpgsql IMMUTABLE PARALLEL SAFE
SET search_path = homes, pg_catalog
AS $f$
DECLARE
  tit text := homes.radar_tipo_norm(p_titulo);
  obj text := left(homes.radar_tipo_norm(p_objeto), 600);
  urb text;
  aj text[];
  t text;
BEGIN
  IF p_fuente = 'licencia' THEN RETURN ARRAY['obra', 'fuente:licencia']; END IF;
  urb := substring(tit FROM {q('(' + URB + ')')});
  aj := homes.radar_tipo_ajeno(tit);
  IF aj IS NOT NULL AND urb IS NULL THEN RETURN ARRAY[aj[1], 'titulo:' || aj[2]]; END IF;
  IF urb IS NOT NULL AND tit ~ {q(INSTRUMENTO_PRIMERO)} THEN RETURN ARRAY['urbanistica', 'titulo:' || urb]; END IF;
  IF urb IS NOT NULL THEN
{domina}
    RETURN ARRAY['urbanistica', 'titulo:' || urb];
  END IF;
  IF p_fuente = 'anuncio' THEN
    t := CASE p_clase {cla} END;
    IF t IS NOT NULL THEN RETURN ARRAY[t, 'clase:' || p_clase]; END IF;
  END IF;
  t := CASE p_instrumento {ins} END;
  IF t IS NOT NULL THEN RETURN ARRAY[t, 'instrumento:' || p_instrumento]; END IF;
  IF obj <> '' THEN
    urb := substring(obj FROM {q('(' + URB + ')')});
    aj := homes.radar_tipo_ajeno(obj);
    IF urb IS NOT NULL AND aj IS NULL THEN RETURN ARRAY['urbanistica', 'objeto:' || urb]; END IF;
    IF aj IS NOT NULL AND urb IS NULL THEN RETURN ARRAY[aj[1], 'objeto:' || aj[2]]; END IF;
  END IF;
  IF tit ~ {q(VACIO)} THEN
    IF p_fuente = 'planeamiento' AND p_clase IN ('documento', 'registro') THEN RETURN ARRAY['urbanistica', 'titulo:documento']; END IF;
    RETURN ARRAY[NULL, 'titulo:vacio'];
  END IF;
  IF p_fuente = 'planeamiento' AND p_clase = 'registro' THEN
    urb := CASE WHEN tit !~ {q(UUID)} THEN substring(tit FROM {q('(' + REGISTRO_URB + ')')}) END;
    IF urb IS NOT NULL THEN RETURN ARRAY['urbanistica', 'registro:' || urb]; END IF;
    urb := substring(tit FROM {q('(' + OBRA_REGISTRO + ')')});
    IF urb IS NOT NULL THEN RETURN ARRAY['obra', 'registro:' || urb]; END IF;
    RETURN ARRAY['otro', 'registro:sin_senal'];
  END IF;
  RETURN ARRAY[NULL, 'sin_senal'];
END;
$f$;
REVOKE ALL ON FUNCTION homes.radar_tipo_de(text, text, text, text, text, text, boolean) FROM PUBLIC, anon, authenticated;

CREATE OR REPLACE FUNCTION homes.radar_tipo_provisional(p_fuente text, p_es_urbanismo boolean, p_etiquetas text[])
RETURNS text LANGUAGE sql IMMUTABLE PARALLEL SAFE
AS $f$
  SELECT CASE WHEN p_fuente = 'licencia' THEN 'obra'
    WHEN p_es_urbanismo IS FALSE OR 'hace:no_urbanistico' = ANY (COALESCE(p_etiquetas, '{{}}')) THEN 'otro'
    ELSE 'urbanistica' END;
$f$;
REVOKE ALL ON FUNCTION homes.radar_tipo_provisional(text, boolean, text[]) FROM PUBLIC, anon, authenticated;

CREATE OR REPLACE FUNCTION homes.radar_tipo_version() RETURNS text LANGUAGE sql IMMUTABLE AS $f$ SELECT {q(VERSION)}::text $f$;
-- Tipos válidos: {tipos}
"""


def main():
    if sys.argv[1:] == ['--sql']:
        print(sql())
        return
    entrada, salida = sys.argv[1], sys.argv[2]
    abrir = gzip.open if entrada.endswith('.gz') else open
    out = {}
    with abrir(entrada, 'rt') as fh:
        for linea in fh:
            f = json.loads(linea)
            t, motivo = clasificar(f)
            out[f['id']] = {'tipo': t, 'motivo': motivo,
                            'provisional': provisional(f.get('fuente'), f.get('clase'), f.get('es_urbanismo'), f.get('etiquetas'))}
    json.dump(out, open(salida, 'w'), ensure_ascii=False)
    print(len(out), 'fichas →', salida)


if __name__ == '__main__':
    main()
