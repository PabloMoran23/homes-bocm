'use client';

import dynamic from 'next/dynamic';
import {useEffect, useMemo, useState, useSyncExternalStore, type CSSProperties} from 'react';
import {
  ADVANCED_FILTERS, EMPTY_FILTERS, NEAR_RADII, RADAR_RECORD_TYPES, RADAR_STAGES, RADAR_TAGS, radarCsv, recordTypeLabel, recordTypesValue,
  selectedRecordTypes, sortRadar, tagLabel, workLabels,
  type RadarCatalogInfo, type RadarRecordType, type RadarTagGroup, type RadarFilters, type RadarItem, type RadarNear, type RadarOpportunity, type RadarScope, type RadarSearch, type RadarSort,
} from '@/lib/radar';
import {RadarComparison, RadarDetails, RadarDialog, formatDate} from './RadarDetails';
import {approxCount, changeLabel, completenessLabel, formatNumber, headlineFacts, municipiosElegibles, novedadesLabel, provinciasElegibles, relativeDate} from './radarFormat';
import {PHASE_HINT, PHASE_ORDER, PHASE_STEPS, phaseTone} from './radarTheme';
import {exportRadarCatalog, useRadarCatalog, useRadarDetail, useRadarRecords} from './useRadarCatalog';
import {useRadarAccount} from './useRadarAccount';
import {RadarBuscando, RadarHero} from './RadarHero';
import {LockGlyph} from './LockGlyph';
import {RadarLicencias, RadarLicenciasResumen} from './RadarLicencias';
import {AddressAutocomplete} from '@/components/AddressAutocomplete';
import {RadarAccountPanel, RadarAlerts, RadarFirstSteps, RadarPlans, zoneAllowance, zoneLabel} from './RadarAccountViews';
import {MUNICIPIO_POR_DISTRITOS, isPaidPlan, zoneFits, type RadarZone} from '@/lib/radar-plans';
import styles from './RadarApp.module.css';
import {OPEN_VIEW_EVENT} from '@/lib/radar-links';

const RadarMap = dynamic(() => import('./RadarMap'), {
  ssr: false,
  loading: () => <p className={styles.empty}>Cargando mapa…</p>,
});

const views = ['Explorador', 'Avisos', 'Mis búsquedas', 'Mi cartera'] as const;
type View = typeof views[number] | 'Planes' | 'Mi cuenta';
const scopes: {value: RadarScope; label: string; hint: string}[] = [
  {value: 'novedades', label: 'Últimos 12 meses', hint: 'Operaciones con un hito en los últimos 12 meses'},
  {value: 'operaciones', label: 'Todas las fechas', hint: 'Todo el urbanismo investigado, también lo antiguo'},
  {value: 'archivo', label: 'Archivo completo', hint: 'Incluye documentos sueltos y registros sin investigar'},
];
const labels: Partial<Record<keyof RadarFilters, string>> = {
  query: 'Texto', use: 'Uso', phase: 'Etapa', province: 'Provincia', municipality: 'Municipio',
  intervention: 'Instrumento', from: 'Hito desde', to: 'Hito hasta', minHomes: 'Viviendas mín.',
  minBuildable: 'Superficie mín.', withActor: 'Con promotor', mapped: 'Ubicación exacta', followed: 'Solo mi cartera',
  recordTypes: 'Tipo', work: 'Qué se hace', housing: 'Vivienda', promoterKind: 'Promotor', signal: 'Señal',
};
const TAG_FIELDS: {group: RadarTagGroup; label: string}[] = [
  {group: 'housing', label: 'Vivienda'}, {group: 'promoterKind', label: 'Promotor'}, {group: 'signal', label: 'Señales'},
];
const presets: Array<{name: string; filters: Partial<RadarFilters>}> = [
  {name: 'Residencial · 100+ viviendas', filters: {use: 'Residencial', minHomes: '100', alcance: 'operaciones'}},
  {name: 'Nuevos desarrollos', filters: {work: 'nuevo_desarrollo'}},
  {name: 'Locales a vivienda y cambios de uso', filters: {work: 'cambio_uso'}},
  {name: 'Suelo público en venta', filters: {signal: 'venta_suelo', alcance: 'operaciones'}},
  {name: 'Aprobados este año', filters: {phase: 'Aprobado'}},
  {name: 'Suelo en gestión', filters: {phase: 'Gestión', alcance: 'operaciones'}},
  {name: 'Con promotor identificado', filters: {withActor: true}},
];
const stageTones: Record<string, string> = {
  'Por revisar': '#7d746a', Investigar: '#1f4f53', Contactar: '#445a78', 'En conversación': '#4f7339', Descartada: '#a39a8f',
};

function filterLabel(key: keyof RadarFilters, value: string | boolean, info: RadarCatalogInfo | null) {
  if (key === 'municipality') {
    const place = info?.municipalities.find(item => item.slug === value);
    return place ? `Municipio · ${place.name}` : 'Municipio';
  }
  if (key === 'alcance') return scopes.find(scope => scope.value === value)?.label || '';
  if (key === 'recordTypes' && typeof value === 'string') return `Tipo · ${selectedRecordTypes({recordTypes: value, alcance: 'novedades'}).map(t => RADAR_RECORD_TYPES[t]).join(', ')}`;
  if (key in RADAR_TAGS && typeof value === 'string') return `${labels[key]} · ${tagLabel(key as RadarTagGroup, value)}`;
  return typeof value === 'boolean' ? labels[key] : `${labels[key]} · ${value}`;
}

/** Filtros visibles como chips: la zona y el alcance tienen su propio control. */
function activeFilters(filters: RadarFilters) {
  return (Object.keys(EMPTY_FILTERS) as Array<keyof RadarFilters>)
    .filter(key => !['alcance', 'scope', 'province', 'municipality'].includes(key) && filters[key] !== EMPTY_FILTERS[key]);
}

function tone(phase: string) {
  return {'--phase': phaseTone(phase).ink, '--glow': phaseTone(phase).glow} as CSSProperties;
}

/** Recorrido del plan a la obra con la etapa actual marcada. */
function StageTrack({phase, recordType}: {phase: string; recordType?: string | null}) {
  // Lo que no es operación urbanística ni licencia no tiene etapa: se dice qué tipo de registro es.
  if (!phase) return <span className={styles.stage} style={tone(phase)}>{recordTypeLabel(recordType) || 'Sin etapa'}</span>;
  const index = PHASE_STEPS.indexOf(phase);
  return (
    <span className={styles.stage} style={tone(phase)} title={PHASE_HINT[phase]}>
      <span className={styles.stageDots} aria-hidden>
        {PHASE_STEPS.map((step, i) => <i key={step} data-on={index >= 0 && i <= index} data-current={i === index} />)}
      </span>
      {phase}
    </span>
  );
}

/** Periodo de cada alcance, para decirlo junto a las cifras. */
const PERIODO: Record<RadarScope, string> = {novedades: 'últimos 12 meses', operaciones: 'todas las fechas', archivo: 'archivo completo'};

function PhaseBar({counts, value, onChange, periodo}: {counts: Record<string, number>; value: string; onChange: (phase: string) => void; periodo: string}) {
  const phases = PHASE_ORDER.filter(phase => counts[phase]);
  if (!phases.length) return null;
  return (
    <div className={styles.phaseBar} role="group" aria-label="Filtrar por etapa">
      <div className={styles.phaseHeading}>
        <span>Del plan a la obra <b className={styles.phasePeriod}>· {periodo}</b></span>
        {value && <button type="button" className={styles.textButton} onClick={() => onChange('')}>Todas las etapas</button>}
      </div>
      <div className={styles.phaseTrack}>
        {phases.map(phase => (
          <button key={phase} type="button" aria-pressed={value === phase} data-dim={Boolean(value) && value !== phase}
            title={PHASE_HINT[phase]} style={{...tone(phase), flexGrow: Math.log10(counts[phase] + 1) + 2}}
            onClick={() => onChange(value === phase ? '' : phase)}>
            <span className={styles.phaseFill} />
            <span className={styles.phaseCount}>{approxCount(counts[phase])}</span>
            <span className={styles.phaseName}>{phase}</span>
          </button>
        ))}
      </div>
    </div>
  );
}

function ZonePicker({filters, onChange, info, zones}: {
  filters: RadarFilters; onChange: (patch: Partial<RadarFilters>) => void; info: RadarCatalogInfo | null;
  /** Zona contratada: limita las opciones. Vacío = sin límite. */
  zones: RadarZone[];
}) {
  const zoneProvinces = new Set(zones.filter(zone => zone.type === 'provincia').map(zone => zone.value));
  const zoneTowns = new Set([...zones.filter(zone => zone.type === 'municipio').map(zone => zone.value),
    ...(zones.some(zone => zone.type === 'distrito') ? [MUNICIPIO_POR_DISTRITOS] : [])]);
  const limited = zones.length > 0;
  const townProvinces = new Set((info?.municipalities || []).filter(m => zoneTowns.has(m.slug)).map(m => m.province));
  const provinces = provinciasElegibles(info?.provinces || [], filters.province).filter(p => !limited || zoneProvinces.has(p.name) || townProvinces.has(p.name));
  const municipalities = municipiosElegibles(info?.municipalities || [], filters.municipality).filter(place => (!filters.province || place.province === filters.province)
    && (!limited || zoneProvinces.has(place.province) || zoneTowns.has(place.slug)));
  return (
    <div className={styles.zone} role="group" aria-label="Zona">
      <span className={styles.zoneLabel}>Zona</span>
      <label className={styles.sr} htmlFor="radar-province">Provincia</label>
      <select id="radar-province" value={filters.province} data-set={Boolean(filters.province)}
        onChange={event => onChange({province: event.target.value, municipality: ''})}>
        <option value="">{limited ? 'Toda mi zona' : 'Toda España'}</option>
        {provinces.map(p => <option key={p.name} value={p.name}>{p.name} · {novedadesLabel(p.recent)}</option>)}
      </select>
      <label className={styles.sr} htmlFor="radar-municipality">Municipio</label>
      <select id="radar-municipality" value={filters.municipality} data-set={Boolean(filters.municipality)}
        onChange={event => {
          const place = info?.municipalities.find(item => item.slug === event.target.value);
          onChange({municipality: event.target.value, ...(place?.province ? {province: place.province} : {})});
        }}>
        <option value="">Todos los municipios</option>
        {municipalities.map(place => <option key={place.slug} value={place.slug}>
          {place.name}{!filters.province && place.province ? ` (${place.province})` : ''} · {novedadesLabel(place.recent)}
        </option>)}
      </select>
    </div>
  );
}

function FilterPanel({filters, onChange, info, advanced = true, onPlans}: {
  filters: RadarFilters; onChange: (patch: Partial<RadarFilters>) => void; info: RadarCatalogInfo | null;
  /** Filtros de contenido, tamaño, fechas y promotor: solo se muestran si el plan los incluye. */
  advanced?: boolean;
  /** Sin filtros avanzados: enlace discreto a los planes. */
  onPlans?: () => void;
}) {
  const [expanded, setExpanded] = useState(false);
  const count = activeFilters(filters).filter(key => key !== 'query' && key !== 'phase').length;

  return (
    <aside className={styles.filters} aria-label="Filtros de búsqueda">
      <div className={styles.filterHeading}>
        <h2>Afinar <span className={styles.badge} data-empty={count === 0}>{count}</span></h2>
        <button type="button" className={styles.textButton}
          onClick={() => onChange({...EMPTY_FILTERS, alcance: filters.alcance, province: filters.province, municipality: filters.municipality})}>Limpiar</button>
      </div>
      <button type="button" className={styles.mobileFilters} aria-expanded={expanded} onClick={() => setExpanded(!expanded)}>
        {expanded ? 'Ocultar filtros' : 'Mostrar filtros'}{count ? ` · ${count} activos` : ''}
      </button>
      <div className={styles.filterFields} data-expanded={expanded}>
        <fieldset>
          <legend>Qué</legend>
          <RecordTypeChecks filters={filters} onChange={onChange} />
          {advanced && <TagSelect group="work" label="Qué se hace" filters={filters} onChange={onChange} info={info} />}
          <label>Uso
            <select value={filters.use} data-set={Boolean(filters.use)} onChange={event => onChange({use: event.target.value})}>
              <option value="">Cualquiera</option>
              {info?.uses.map(value => <option key={value}>{value}</option>)}
            </select>
          </label>
          <label>Instrumento
            <select value={filters.intervention} data-set={Boolean(filters.intervention)} onChange={event => onChange({intervention: event.target.value})}>
              <option value="">Cualquiera</option>
              {info?.instruments.map(value => <option key={value}>{value}</option>)}
            </select>
          </label>
        </fieldset>
        {advanced && <>
        <fieldset>
          <legend>Quién y cómo</legend>
          {TAG_FIELDS.map(field => <TagSelect key={field.group} group={field.group} label={field.label} filters={filters} onChange={onChange} info={info} />)}
        </fieldset>
        <fieldset>
          <legend>Tamaño mínimo</legend>
          <div className={styles.fieldPair}>
            <label>Viviendas<input type="number" inputMode="numeric" min="0" max="999999999" step="1" placeholder="100"
              value={filters.minHomes} onChange={event => {if (/^\d{0,9}$/.test(event.target.value)) onChange({minHomes: event.target.value});}} /></label>
            <label>m² de suelo<input type="number" inputMode="numeric" min="0" max="999999999" step="1" placeholder="10000"
              value={filters.minBuildable} onChange={event => {if (/^\d{0,9}$/.test(event.target.value)) onChange({minBuildable: event.target.value});}} /></label>
          </div>
          <small>Solo cuentan las cifras documentadas en las fuentes.</small>
        </fieldset>
        <fieldset>
          <legend>Fecha del último hito</legend>
          <div className={styles.fieldPair}>
            <label>Desde<input type="date" max={filters.to || undefined} value={filters.from}
              onInput={event => onChange({from: event.currentTarget.value})} /></label>
            <label>Hasta<input type="date" min={filters.from || undefined} value={filters.to}
              onInput={event => onChange({to: event.currentTarget.value})} /></label>
          </div>
        </fieldset>
        </>}
        <fieldset className={styles.toggles}>
          <legend className={styles.sr}>Datos disponibles</legend>
          {advanced && <label className={styles.toggle}><input type="checkbox" role="switch" checked={filters.withActor}
            onChange={event => onChange({withActor: event.target.checked})} /><span>Con promotor identificado</span></label>}
          <label className={styles.toggle}><input type="checkbox" role="switch" checked={filters.mapped}
            onChange={event => onChange({mapped: event.target.checked})} /><span>Con ubicación exacta</span></label>
        </fieldset>
        {!advanced && onPlans && <p className={styles.planHint}>Más filtros, exportación y comparador con Profesional.{' '}
          <button type="button" className={styles.textButton} onClick={onPlans}>Ver planes</button></p>}
      </div>
    </aside>
  );
}

/** Desplegable de una etiqueta de contenido, con el recuento de operaciones de cada valor. */
/**
 * Tipo de registro. Sin tocar: operaciones urbanísticas y licencias u obras (lo que avisa por
 * defecto). Marcar más tipos los añade a la búsqueda y a los avisos de esa búsqueda guardada.
 */
function RecordTypeChecks({filters, onChange}: {filters: RadarFilters; onChange: (next: Partial<RadarFilters>) => void}) {
  const selected = selectedRecordTypes(filters);
  const toggle = (type: RadarRecordType) => onChange({recordTypes: recordTypesValue(
    selected.includes(type) ? selected.filter(t => t !== type) : [...selected, type], filters.alcance)});
  return (
    <div role="group" aria-label="Tipo de registro" className={styles.recordTypes}>
      <span>Tipo de registro</span>
      {(Object.entries(RADAR_RECORD_TYPES) as [RadarRecordType, string][]).map(([type, text]) => (
        <label key={type}>
          <input type="checkbox" checked={selected.includes(type)} onChange={() => toggle(type)} /> {text}
        </label>
      ))}
    </div>
  );
}

function TagSelect({group, label, filters, onChange, info, disabled = false}: {
  group: RadarTagGroup; label: string; filters: RadarFilters; onChange: (next: Partial<RadarFilters>) => void; info: RadarCatalogInfo | null;
  disabled?: boolean;
}) {
  const {prefix, values} = RADAR_TAGS[group];
  const recent = filters.alcance === 'novedades';
  const options = Object.entries(values as Record<string, string>).map(([value, text]) => {
    const n = info?.tags?.[`${prefix}:${value}`];
    return {value, text, count: n ? (recent ? n.recent : n.total) : 0};
  }).filter(option => option.count > 0 || option.value === filters[group]);
  return (
    <label>{label}
      <select value={filters[group]} data-set={Boolean(filters[group])} disabled={disabled} onChange={event => onChange({[group]: event.target.value})}>
        <option value="">Cualquiera</option>
        {options.map(option => <option key={option.value} value={option.value}>{option.text} ({approxCount(option.count)})</option>)}
      </select>
    </label>
  );
}

/** Pantalla ancha (escritorio grande): lista y mapa a la vez. */
const PANTALLA_GRANDE = '(min-width: 1280px)';
function usePantallaGrande() {
  return useSyncExternalStore(
    onChange => {
      const query = window.matchMedia(PANTALLA_GRANDE);
      query.addEventListener('change', onChange);
      return () => query.removeEventListener('change', onChange);
    },
    () => window.matchMedia(PANTALLA_GRANDE).matches,
    () => false,
  );
}

function Results({opportunities, items, selected, onSelect, onOpen, onUnlock, selectable = true}: {
  opportunities: RadarOpportunity[]; items: Record<string, RadarItem>; selected: string[];
  onSelect: (id: string) => void; onOpen: (id: string) => void; onUnlock: () => void;
  /** Casillas para comparar o exportar: solo si el plan incluye alguna de las dos cosas. */
  selectable?: boolean;
}) {
  return (
    <ol className={styles.cards}>
      {opportunities.map(o => {
        const isSelected = selected.includes(o.id);
        const facts = headlineFacts(o);
        const quality = completenessLabel(o.completeness);
        const when = relativeDate(o.lastEvent);
        const change = changeLabel(o.change);
        const work = workLabels(o.tags).slice(0, 2);
        return (
          <li key={o.id} className={styles.card} data-selected={isSelected} data-selectable={selectable} style={tone(o.phase)}>
            {selectable && <label className={styles.cardCheck}>
              <input type="checkbox" checked={isSelected} onChange={() => onSelect(o.id)} />
              <span className={styles.sr}>Seleccionar {o.title} para comparar</span>
            </label>}
            <div className={styles.cardMain}>
              <div className={styles.cardKicker}>
                <StageTrack phase={o.phase} recordType={o.recordType} />
                <span className={styles.place}>{[o.municipality, o.province !== o.municipality ? o.province : null].filter(Boolean).join(', ')}</span>
                {when && <time dateTime={o.lastEvent || undefined} className={styles.when}>{when}</time>}
                {items[o.id] && <span className={styles.trackingTag}>En cartera · {items[o.id].stage}</span>}
                {change && <span className={styles.changeTag} title={`Detectado ${change.when}`}>{change.text}</span>}
              </div>
              <h3><button type="button" className={styles.cardTitle} onClick={() => onOpen(o.id)}>{o.title}</button></h3>
              {o.operation && o.operation !== o.title && <p className={styles.cardOperation}>Parte de: {o.operation}</p>}
              {(facts.length > 0 || o.uses.length > 0 || o.intervention || work.length > 0 || (o.phase && o.recordType && o.recordType !== 'urbanistica')) && <div className={styles.factRow}>
                {o.phase && o.recordType && o.recordType !== 'urbanistica' && <span className={styles.recordTypeTag}>{recordTypeLabel(o.recordType)}</span>}
                {facts.map(fact => <span key={fact.label} className={styles.fact} title={fact.title}><strong>{fact.value}</strong> {fact.label}</span>)}
                {work.map(label => <span key={label} className={styles.workTag}>{label}</span>)}
                {o.uses.slice(0, 3).map(use => <span key={use} className={styles.useTag}>{use}</span>)}
                {o.intervention && <span className={styles.instrument}>{o.intervention}</span>}
              </div>}
              {o.summary && <p className={styles.cardSummary}>{o.summary}</p>}
              {o.locked && <button type="button" className={styles.lockHint} onClick={onUnlock} aria-label="Cifras, promotor y fuentes oficiales: ver con un plan de pago">
                <span className={styles.lockIcon} aria-hidden><LockGlyph /></span>
                <span className={styles.lockBlur} aria-hidden>███ viviendas</span>
                <span className={styles.lockBlur} aria-hidden>Promotor ████████</span>
                <span className={styles.lockCta} aria-hidden>Cifras, promotor y fuentes <b>· Desbloquear</b></span>
              </button>}
              <dl className={styles.cardFooter}>
                {o.events[0] && <div><dt>Último hito</dt><dd>{o.lastEventLabel ?? o.events[0].label}{o.lastEvent && <> · {formatDate(o.lastEvent)}</>}</dd></div>}
                {o.promoter && <div><dt>{o.promoter.role}</dt><dd title={o.promoter.name}>{o.promoter.name}</dd></div>}
                {quality && <div className={styles.quality} data-level={quality.level}><dt className={styles.sr}>Calidad de la ficha</dt>
                  <dd><span aria-hidden>{[0, 1, 2].map(i => <i key={i} data-on={i < quality.level} />)}</span>{quality.label}</dd></div>}
              </dl>
            </div>
          </li>
        );
      })}
    </ol>
  );
}

function SearchEditor({search, filters, onSave, onClose, disabled, info, wholeZone, failure, onUpgrade}: {
  wholeZone: string; failure: string; onUpgrade?: () => void; search?: RadarSearch; filters: RadarFilters; onSave: (search: RadarSearch) => Promise<boolean>;
  onClose: () => void; disabled: boolean; info: RadarCatalogInfo | null;
}) {
  const [name, setName] = useState(search?.name || '');
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState(false);
  const zone = [filters.municipality && info?.municipalities.find(m => m.slug === filters.municipality)?.name, filters.province].filter(Boolean).join(', ');
  return (
    <RadarDialog title={search ? 'Renombrar búsqueda' : 'Guardar búsqueda'} onClose={onClose}>
      <form className={styles.modalForm} onSubmit={async event => {
        event.preventDefault();
        if (!name.trim() || saving) return;
        setSaving(true);
        const ok = await onSave({id: search?.id || crypto.randomUUID(), name: name.trim(), filters});
        if (ok) onClose();
        else {setError(true); setSaving(false);}
      }}>
        <label>Nombre de la búsqueda<input autoFocus value={name} onChange={event => setName(event.target.value)}
          placeholder="Ej. Suelo residencial en Málaga" maxLength={80} required /></label>
        <div className={styles.tagGroup}>
          <span>{zone || wholeZone}</span>
          <span>{filterLabel('alcance', filters.alcance, info)}</span>
          {activeFilters(filters).map(key => <span key={key}>{filterLabel(key, filters[key], info)}</span>)}
        </div>
        <p className={styles.muted}>Se guardarán estos filtros para volver a lanzar la consulta cuando quieras.</p>
        {error && <p role="alert">{failure || 'No se pudo guardar la búsqueda. Reintenta.'}</p>}
        {error && onUpgrade && <button type="button" className={styles.ghost} onClick={onUpgrade}>Ver planes</button>}
        <button className={styles.primary} disabled={disabled || saving || !name.trim()}>Guardar</button>
      </form>
    </RadarDialog>
  );
}

export function RadarApp() {
  const ws = useRadarAccount();
  const [view, setView] = useState<View>('Explorador');
  const [filters, setFilters] = useState<RadarFilters>({...EMPTY_FILTERS});
  const [sort, setSort] = useState<RadarSort>('date');
  const [map, setMap] = useState(false);
  const [page, setPage] = useState(1);
  // Dos formas de buscar: por zona o texto, y por dirección (lo que hay cerca).
  const [modo, setModo] = useState<'texto' | 'direccion'>('texto');
  const [near, setNear] = useState<RadarNear | null>(null);
  const [addressText, setAddressText] = useState('');
  const [radius, setRadius] = useState<number>(500);
  // Resultados: operaciones del radar y licencias, de la misma búsqueda.
  // «Todo» por defecto: operaciones con un bloque de licencias dentro y las dos capas en el mapa.
  const [resultTab, setResultTab] = useState<'todo' | 'proyectos' | 'licencias'>('todo');
  const [licensePage, setLicensePage] = useState(1);
  const split = usePantallaGrande();
  const [exporting, setExporting] = useState(false);
  const [selected, setSelected] = useState<string[]>([]);
  const [openId, setOpenId] = useState<string | null>(null);
  const [comparing, setComparing] = useState(false);
  const [searchEditor, setSearchEditor] = useState<RadarSearch | true | null>(null);
  const [removingSearch, setRemovingSearch] = useState<RadarSearch | null>(null);
  const [notice, setNotice] = useState('');
  const [returnHandled, setReturnHandled] = useState(false);
  const [firstStepsClosed, setFirstStepsClosed] = useState(false);
  // Primeros pasos: solo tras un alta de pago (Profesional o Equipo), una vez.
  const firstSteps = Boolean(ws.ready && ws.account && !firstStepsClosed && !ws.account.firstStepsDone
    && isPaidPlan(ws.account.subscribedPlan) && ws.account.status !== 'cancelada');

  // Búsqueda por dirección enlazada (`/radar?modo=direccion&q=…&lat=…&lng=…`), p. ej. desde la portada.
  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    if (params.get('modo') !== 'direccion') return;
    const lat = Number(params.get('lat')), lng = Number(params.get('lng'));
    const radio = Number(params.get('radio'));
    const label = params.get('q') || '';
    queueMicrotask(() => {
      setModo('direccion');
      setAddressText(label);
      if ((NEAR_RADII as readonly number[]).includes(radio)) setRadius(radio);
      if (Number.isFinite(lat) && Number.isFinite(lng) && params.get('lat') && params.get('lng')) {
        setNear({lat, lng, radius: 500, label});
        setMap(true);
      }
    });
  }, []);

  useEffect(() => {
    const read = () => setOpenId(new URLSearchParams(window.location.search).get('o'));
    read();
    window.addEventListener('popstate', read);
    return () => window.removeEventListener('popstate', read);
  }, []);

  // Enlace directo a una vista (`/radar?vista=avisos`, desde el contador de la cabecera).
  useEffect(() => {
    const show = (wanted: string) => {
      const match = views.find(name => name.toLowerCase() === wanted.toLowerCase());
      if (match) {setView(match); setNotice('');}
    };
    const read = (event?: Event) => {
      if (event instanceof CustomEvent && typeof event.detail === 'string') return show(event.detail);
      const url = new URL(window.location.href);
      const wanted = url.searchParams.get('vista');
      if (!wanted) return;
      show(wanted);
      url.searchParams.delete('vista');
      window.history.replaceState(null, '', url);
    };
    read();
    window.addEventListener('popstate', read);
    window.addEventListener(OPEN_VIEW_EVENT, read);
    return () => {
      window.removeEventListener('popstate', read);
      window.removeEventListener(OPEN_VIEW_EVENT, read);
    };
  }, []);

  // Vuelta de Stripe o del enlace de acceso.
  useEffect(() => {
    if (returnHandled || !ws.ready) return;
    const params = new URLSearchParams(window.location.search);
    const payment = params.get('pago');
    const welcome = params.get('bienvenida');
    if (!payment && !welcome) return;
    queueMicrotask(() => {
      setReturnHandled(true);
      if (payment === 'ok' || payment === 'portal') void ws.confirmPayment(params.get('session_id'));
      if (payment === 'cancelado') setNotice('Pago cancelado: no se ha hecho ningún cargo.');
      if (welcome && ws.account && !ws.account.zones.length && ws.plan.zone.type !== 'nacional' && !firstSteps) setView('Mi cuenta');
      const url = new URL(window.location.href);
      ['pago', 'session_id', 'bienvenida'].forEach(key => url.searchParams.delete(key));
      window.history.replaceState(null, '', url);
    });
  }, [returnHandled, ws, firstSteps]);

  const items = ws.workspace.items;
  const followed = useMemo(() => Object.keys(items), [items]);
  const identity = `${ws.account?.email || 'anon'}|${ws.plan.id}|${JSON.stringify(ws.account?.zones || [])}`;
  const activeNear = useMemo(() => modo === 'direccion' && near ? {...near, radius} : null, [modo, near, radius]);
  // Por dirección manda el punto: el texto y el municipio del otro modo no se aplican.
  const searchFilters = useMemo(() => modo === 'direccion' ? {...filters, query: '', province: '', municipality: ''} : filters, [modo, filters]);
  const catalog = useRadarCatalog(searchFilters, followed, sort, page, map || split, identity, activeNear, licensePage, modo === 'texto' || Boolean(near));
  const {info, result} = catalog;
  const results = useMemo(() => result?.rows || [], [result]);
  const licenses = result?.licenses || null;
  const licensePoints = useMemo(() => (licenses?.points || []).map(point => ({
    id: point.id, title: point.title, lat: point.lat, lng: point.lng, phase: 'Edificación', precise: true, municipality: point.type || '', homes: null,
  })), [licenses]);
  const lastLicensePage = licenses ? Math.max(1, Math.ceil(Math.min(licenses.count, 1000) / licenses.pageSize)) : 1;
  const waitingAddress = modo === 'direccion' && !near;
  const count = result?.count || 0;
  const portfolioIds = useMemo(() => [...new Set([...followed, ...selected])], [followed, selected]);
  const {records, error: recordsError} = useRadarRecords(portfolioIds, identity);
  const detail = useRadarDetail(openId, identity);
  const access = result?.access;
  const plan = ws.plan;
  const accountZones = ws.account?.zones;
  const zones = useMemo(() => accountZones && plan.zone.type !== 'nacional'
    ? accountZones.filter(zone => zoneFits(plan, zone)).slice(0, plan.zone.max) : [], [accountZones, plan]);
  const known = useMemo(() => new Map([...records, ...results.map(o => [o.id, o] as const)]), [records, results]);
  const compared = selected.flatMap(id => known.get(id) || []);
  const opportunity = openId ? (detail?.record || known.get(openId)) : undefined;
  const portfolio = sortRadar(followed.flatMap(id => known.get(id) || []), 'date');
  const disabled = ws.busy;
  const active = activeFilters(searchFilters);
  const lastPage = result ? Math.max(1, Math.ceil(count / result.pageSize)) : 1;
  const place = filters.municipality ? info?.municipalities.find(m => m.slug === filters.municipality) : null;
  const zonePlaces = useMemo(() => zones.flatMap(zone => {
    const place = zone.type === 'municipio' ? info?.municipalities.find(m => m.slug === zone.value)
      : zone.type === 'distrito' ? info?.districts.find(d => d.slug === zone.value)
      : info?.provinces.find(p => p.name === zone.value);
    return place ? [{name: zoneLabel(zone, info), total: place.total, recent: place.recent}] : [];
  }), [zones, info]);
  const wholeZone = zonePlaces.length ? zonePlaces.map(z => z.name).join(', ') : zones.length ? 'Toda mi zona' : 'Toda España';
  const zoneName = place?.name || filters.province
    || (zonePlaces.length ? zonePlaces.map(z => z.name).join(', ') : 'España');
  const zoneTotals = place ? {total: place.total, recent: place.recent}
    : filters.province ? info?.provinces.find(p => p.name === filters.province)
    : zonePlaces.length ? zonePlaces.reduce((sum, z) => ({total: sum.total + z.total, recent: sum.recent + z.recent}), {total: 0, recent: 0})
    : zones.length ? null : info;

  function showPlans(reason?: string) {
    setView('Planes');
    setNotice(reason || '');
    window.scrollTo({top: 0});
  }

  function requireAccount(action: () => void) {
    if (ws.account) action();
    else ws.signIn();
  }

  function openDetails(id: string | null) {
    const url = new URL(window.location.href);
    if (id) url.searchParams.set('o', id);
    else url.searchParams.delete('o');
    window.history.replaceState(null, '', url);
    setOpenId(id);
  }

  function changeMode(next: 'texto' | 'direccion') {
    setModo(next);
    setPage(1);
    setLicensePage(1);
    if (next === 'direccion' && near) setMap(true);
  }

  function goToLicensePage(nextPage: number) {
    setLicensePage(nextPage);
    document.getElementById('radar-results')?.scrollIntoView({block: 'start'});
  }

  function goToPage(nextPage: number) {
    setPage(nextPage);
    document.getElementById('radar-results')?.scrollIntoView({block: 'start'});
  }

  function changeFilters(patch: Partial<RadarFilters>) {
    setPage(1);
    setLicensePage(1);
    setFilters(current => ({...current, ...patch}));
    setNotice('');
  }

  function toggleSelection(id: string) {
    if (selected.includes(id)) {
      setSelected(current => current.filter(value => value !== id));
      return;
    }
    if (selected.length >= 4) {
      setNotice('Puedes comparar hasta cuatro actuaciones. Quita una para añadir otra.');
      return;
    }
    setSelected(current => [...current, id]);
    setNotice('');
  }

  /** `keepMode`: quitar filtros no saca de la búsqueda por dirección (atajos y búsquedas guardadas sí). */
  function runSearch(next: Partial<RadarFilters>, keepZone = false, keepMode = false) {
    setPage(1);
    // Una búsqueda guardada con filtros que el plan ya no incluye se lanza sin ellos (como hace el servidor).
    const usable = plan.advancedFilters ? next : Object.fromEntries(Object.entries(next).filter(([key]) => !(ADVANCED_FILTERS as readonly string[]).includes(key)));
    setFilters(current => ({...EMPTY_FILTERS, ...(keepZone ? {province: current.province, municipality: current.municipality} : {}), ...usable}));
    setView('Explorador');
    // Una búsqueda guardada o un atajo son de texto o zona: sale del modo dirección.
    if (!keepMode) setModo('texto');
    setLicensePage(1);
    if (!keepMode) setMap(false);
    setSelected([]);
    setNotice('');
  }

  async function exportResults(rows?: RadarOpportunity[]) {
    setExporting(true);
    try {
      const blob = rows ? new Blob([radarCsv(rows, view === 'Mi cartera' ? items : {})], {type: 'text/csv;charset=utf-8'})
        : await exportRadarCatalog(filters, followed, sort);
      const url = URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = `homes-radar-${new Date().toISOString().slice(0, 10)}.csv`;
      link.click();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
    } catch {
      setNotice('No se pudo exportar la búsqueda. Vuelve a intentarlo.');
    } finally {
      setExporting(false);
    }
  }

  return (
    <div className={styles.app}>
      <div className={styles.topBar}>
        <span className={styles.brand}><span className={styles.brandDot} aria-hidden />Homes Radar</span>
        <nav className={styles.viewNav} aria-label="Vistas de Radar">
          {views.map(name => <button key={name} type="button" aria-current={view === name ? 'page' : undefined}
            onClick={() => {setView(name); setNotice('');}}>
            {name}{name === 'Mis búsquedas' && <span>{ws.workspace.searches.length}</span>}
            {name === 'Mi cartera' && <span>{followed.length}</span>}
            {name === 'Avisos' && ws.account && ws.account.unreadAlerts > 0 && <span className={styles.unread}>{ws.account.unreadAlerts}</span>}
          </button>)}
        </nav>
        {info?.updatedAt && <p className={styles.snapshot}>Datos actualizados el {formatDate(info.updatedAt.slice(0, 10))}</p>}
        <div className={styles.account}>
          <button type="button" className={styles.planPill} data-plan={plan.id} aria-current={view === 'Planes' ? 'page' : undefined}
            onClick={() => showPlans()}>{ws.account ? `Plan ${plan.name}` : 'Planes'}</button>
          {ws.account ? <button type="button" aria-current={view === 'Mi cuenta' ? 'page' : undefined} onClick={() => setView('Mi cuenta')}>Mi cuenta</button>
            : <button type="button" className={styles.primary} onClick={() => ws.signIn()}>Entrar</button>}
        </div>
      </div>
      {recordsError && <div className={styles.status} role="alert">No se pudieron cargar algunas fichas.</div>}
      {(ws.error || ws.message || notice) && view !== 'Mi cuenta' && <div className={styles.status} role={ws.error ? 'alert' : 'status'}>
        {ws.error || notice || ws.message}
        {ws.limitHit && <button type="button" className={styles.textButton} onClick={() => showPlans()}>Ver planes</button>}
      </div>}

      {view === 'Explorador' && <>
        <RadarHero modo={modo} onModo={changeMode}
          cifras={info ? [
            {valor: info.total, texto: 'proyectos y operaciones en seguimiento'},
            {valor: info.recent, texto: 'con novedades en los últimos 12 meses'},
            ...(info.licenses ? [{valor: info.licenses, texto: 'licencias de obra y actividad'}] : []),
          ] : null}>
        {modo === 'direccion' ? <>
          <div className={styles.nearBar}>
            <AddressAutocomplete value={addressText} onChange={setAddressText} label="Dirección"
              onSelect={location => {setNear({lat: location.lat, lng: location.lng, radius, label: location.label}); setPage(1); setLicensePage(1); setMap(true);}} />
            <div className={styles.radiusChips} role="group" aria-label="Radio de búsqueda"><span>Radio</span>
              {NEAR_RADII.map(r => <button key={r} type="button" aria-pressed={radius === r} onClick={() => {setRadius(r); setPage(1); setLicensePage(1);}}>{r < 1000 ? `${r} m` : `${r / 1000} km`}</button>)}
            </div>
          </div>
          <p className={styles.nearNotice}><strong>No todos los proyectos tienen una ubicación concreta.</strong> Algunos solo constan por municipio y no aparecen al buscar por distancia: para verlos, busca por municipio en «Por zona o texto».</p>
        </> : <div className={`${styles.toolbar} ${styles.heroToolbar}`}>
          <ZonePicker filters={filters} onChange={changeFilters} info={info} zones={zones} />
          <form className={styles.searchBar} role="search" onSubmit={event => event.preventDefault()}>
            <svg aria-hidden viewBox="0 0 20 20" className={styles.searchIcon}><circle cx="8.5" cy="8.5" r="5.5" /><path d="m13 13 4 4" /></svg>
            <label className={styles.sr} htmlFor="radar-query">Buscar</label>
            <input id="radar-query" type="search" maxLength={200} value={filters.query} autoComplete="off"
              placeholder="Ámbito, calle, promotor, expediente…"
              onChange={event => changeFilters({query: event.target.value})} />
          </form>
          <button type="button" className={styles.primary} disabled={disabled} onClick={() => requireAccount(() => setSearchEditor(true))}>Guardar búsqueda</button>
        </div>}
        </RadarHero>
        {access && !access.signedIn && <div className={styles.accessBanner}>
          <p><strong>Estás viendo una muestra.</strong> Entra gratis para recorrer los proyectos de tu zona, o prueba Profesional 14 días para ver las cifras y el promotor de todos y enterarte el primero de cada novedad.</p>
          <div className={styles.actions}><button type="button" className={styles.primary} onClick={() => ws.signIn()}>Entrar</button>
            <button type="button" className={styles.ghost} onClick={() => showPlans()}>Ver planes</button></div>
        </div>}
        {access?.signedIn && access.showcase && <div className={styles.accessBanner}>
          <p><strong>Elige tu zona para empezar.</strong> Tu plan {plan.name} incluye {zoneAllowance(plan)}: el explorador y los avisos se centrarán en ella.</p>
          <div className={styles.actions}><button type="button" className={styles.primary} onClick={() => setView('Mi cuenta')}>Elegir zona</button></div>
        </div>}
        {access?.signedIn && !access.showcase && !access.fullCards && <div className={styles.accessBanner} data-tone="soft">
          <p><strong>Plan Gratis:</strong> ves qué se mueve y en qué fase está. Con Profesional ves las cifras y el promotor de todos los proyectos y te enteras el primero de lo nuevo en tu zona, con aviso diario.</p>
          <div className={styles.actions}><button type="button" className={styles.primary} onClick={() => showPlans()}>Probar Profesional 14 días</button></div>
        </div>}
        {modo === 'texto' && <div className={styles.presets}><span>Atajos</span>
          {presets.filter(preset => (plan.advancedFilters || !ADVANCED_FILTERS.some(key => key in preset.filters))
            && (!preset.filters.alcance || plan.scopes.includes(preset.filters.alcance)))
            .map(preset => <button key={preset.name} type="button" onClick={() => runSearch(preset.filters, true)}>{preset.name}</button>)}
        </div>}

        <div className={styles.scopeTabs} role="tablist" aria-label="Qué mostrar">
          {scopes.filter(scope => plan.scopes.includes(scope.value)).map(scope => (
            <button key={scope.value} type="button" role="tab" aria-selected={(access?.scope || filters.alcance) === scope.value} title={scope.hint}
              onClick={() => changeFilters({alcance: scope.value})}>
              {scope.label}
              {zoneTotals && scope.value !== 'archivo' && <span>{approxCount(scope.value === 'novedades' ? zoneTotals.recent : zoneTotals.total)}</span>}
            </button>
          ))}
          <p>{scopes.find(scope => scope.value === filters.alcance)?.hint}{filters.alcance !== 'archivo' ? ` en ${zoneName}.` : '.'}</p>
        </div>

        {resultTab !== 'licencias' && <PhaseBar counts={result?.phaseCounts || {}} value={filters.phase} onChange={phase => changeFilters({phase})} periodo={PERIODO[access?.scope || filters.alcance]} />}

        <div className={styles.layout}>
          <FilterPanel filters={filters} onChange={changeFilters} info={info} advanced={plan.advancedFilters} onPlans={() => showPlans()} />
          <section id="radar-results" className={styles.results} aria-label="Resultados" aria-busy={catalog.pending}>
            {!waitingAddress && <div className={styles.resultTabs} role="tablist" aria-label="Tipo de resultado">
              <button type="button" role="tab" aria-selected={resultTab === 'todo'} onClick={() => setResultTab('todo')}>Todo</button>
              <button type="button" role="tab" aria-selected={resultTab === 'proyectos'} onClick={() => setResultTab('proyectos')}>Proyectos{result && <span>{approxCount(count)}</span>}</button>
              <button type="button" role="tab" aria-selected={resultTab === 'licencias'} onClick={() => setResultTab('licencias')}>Licencias{licenses && <span>{licenses.more ? '1.000+' : approxCount(licenses.count)}</span>}</button>
            </div>}
            {!waitingAddress && <div className={styles.resultBar}>
              <div>
                <h2 aria-live="polite">{catalog.pending && !result ? 'Buscando…' : catalog.error ? 'Error al buscar'
                  : resultTab === 'licencias' ? (licenses ? `${licenses.more ? 'Más de 1.000' : approxCount(licenses.count)} ${licenses.count === 1 ? 'licencia' : 'licencias'}` : 'Licencias')
                  : resultTab === 'todo' && licenses?.count ? `${approxCount(count)} ${count === 1 ? 'operación' : 'operaciones'} y ${licenses.more ? 'más de 1.000' : approxCount(licenses.count)} ${licenses.count === 1 ? 'licencia' : 'licencias'}`
                  : `${approxCount(count)} ${count === 1 ? 'operación' : 'operaciones'}`}</h2>
                {activeNear && <p className={styles.summary}><span>A menos de <strong>{activeNear.radius < 1000 ? `${activeNear.radius} m` : `${activeNear.radius / 1000} km`}</strong> de {activeNear.label || 'la dirección'}</span></p>}
                {result && resultTab !== 'licencias' && !activeNear && <p className={styles.summary}>
                  <span><strong>{approxCount(result.summary.municipalities)}</strong> {result.summary.municipalities === 1 ? 'municipio' : 'municipios'}</span>
                  <span><strong>{approxCount(result.summary.withHomes)}</strong> con viviendas cuantificadas</span>
                  <span><strong>{approxCount(result.summary.withPromoter)}</strong> con promotor</span>
                </p>}
              </div>
              <div className={styles.actions}>
                {!split && <div className={styles.switch} role="group" aria-label="Vista de resultados">
                  <button type="button" aria-pressed={!map} onClick={() => setMap(false)}>Lista</button>
                  <button type="button" aria-pressed={map} onClick={() => setMap(true)}>Mapa</button>
                </div>}
                {!activeNear && resultTab !== 'licencias' && <label className={styles.sortLabel}><span>Ordenar</span>
                  <select value={sort} onChange={event => {setPage(1); setSort(event.target.value as RadarSort);}}>
                    <option value="date">Más recientes</option><option value="homes">Más viviendas</option>
                    <option value="buildable">Más superficie</option><option value="completeness">Fichas más completas</option>
                    <option value="title">Nombre</option>
                  </select>
                </label>}
                {plan.exportRows > 0 && resultTab !== 'licencias' && !activeNear && <button type="button" className={styles.ghost} disabled={!count || catalog.pending || exporting || Boolean(catalog.error)}
                  onClick={() => void exportResults()}>{exporting ? 'Exportando…' : 'Exportar CSV'}</button>}
              </div>
            </div>}
            {active.length > 0 && <div className={styles.filterChips}>
              {active.map(key => <button key={key} type="button" aria-label={`Quitar filtro ${filterLabel(key, filters[key], info)}`}
                onClick={() => changeFilters({[key]: EMPTY_FILTERS[key]})}>{filterLabel(key, filters[key], info)} <span aria-hidden>×</span></button>)}
              {active.length > 1 && <button type="button" className={styles.clearChips} onClick={() => runSearch({alcance: filters.alcance}, true, true)}>Quitar todos</button>}
            </div>}
            {(() => {
              if (waitingAddress) return <div className={styles.nearEmpty}>Escribe una dirección y elige el radio para ver los proyectos y las licencias que hay cerca.</div>;
              if (catalog.error) return <div className={styles.empty} role="alert"><p>{catalog.error}</p><button type="button" onClick={catalog.retry}>Reintentar</button></div>;
              // Sin resultado, o con el de otra búsqueda (cambio de modo o de dirección): radar buscando.
              if (!result || catalog.resultNear !== activeNear) return <RadarBuscando texto={activeNear ? 'Buscando lo que hay cerca…' : 'Buscando en el radar…'} />;
              if (resultTab === 'licencias' && !licenses) return <div className={styles.empty}><p>No se han podido cargar las licencias.</p><button type="button" onClick={catalog.retry}>Reintentar</button></div>;

              const showcaseMore = (what: string, total: string) => <div className={styles.showcaseMore}>
                <p>Hay <strong>{total}</strong> {what} con esta búsqueda. {access?.signedIn ? 'Elige tu zona para recorrerlas todas.' : 'Entra gratis para recorrerlas todas.'}</p>
                {access?.signedIn ? <button type="button" className={styles.primary} onClick={() => setView('Mi cuenta')}>Elegir zona</button>
                  : <button type="button" className={styles.primary} onClick={() => ws.signIn()}>Entrar</button>}
              </div>;

              const list = resultTab === 'licencias' ? (licenses!.rows.length ? <div data-pending={catalog.pending} className={styles.resultList}>
                <RadarLicencias licenses={licenses!.rows} />
                {access?.showcase && lastLicensePage > 1 ? showcaseMore('licencias', licenses!.more ? 'más de 1.000' : approxCount(licenses!.count))
                  : lastLicensePage > 1 && <nav className={styles.pagination} aria-label="Paginación de licencias">
                    <button type="button" disabled={licenses!.page <= 1} onClick={() => goToLicensePage(licenses!.page - 1)}>Anterior</button>
                    <span>Página {formatNumber(licenses!.page)}</span>
                    <button type="button" disabled={licenses!.page >= lastLicensePage} onClick={() => goToLicensePage(licenses!.page + 1)}>Siguiente</button>
                  </nav>}
              </div> : <div className={styles.empty}><h3>No hay licencias con esta búsqueda</h3><p>Prueba con otra calle, otra palabra{activeNear ? ' o un radio mayor' : ''}.</p></div>)
                : results.length ? <div data-pending={catalog.pending} className={styles.resultList}>
                  {resultTab === 'todo' && result.page === 1 && licenses?.rows.length ? <>
                    {/* Las licencias, dentro del listado: tras las primeras operaciones, para que siempre se vean. */}
                    <Results opportunities={results.slice(0, 3)} items={items} selected={selected} onSelect={toggleSelection} onOpen={openDetails}
                      onUnlock={() => showPlans()} selectable={plan.compare || plan.exportRows > 0} />
                    <RadarLicenciasResumen licenses={licenses.rows.slice(0, 5)} total={licenses.count} more={licenses.more} near={Boolean(activeNear)} onVerTodas={() => setResultTab('licencias')} />
                    {results.length > 3 && <Results opportunities={results.slice(3)} items={items} selected={selected} onSelect={toggleSelection} onOpen={openDetails}
                      onUnlock={() => showPlans()} selectable={plan.compare || plan.exportRows > 0} />}
                  </> : <Results opportunities={results} items={items} selected={selected} onSelect={toggleSelection} onOpen={openDetails}
                    onUnlock={() => showPlans()} selectable={plan.compare || plan.exportRows > 0} />}
                  {access?.showcase && lastPage > 1 ? showcaseMore('operaciones', approxCount(count))
                    : lastPage > 1 && <nav className={styles.pagination} aria-label="Paginación de resultados">
                      <button type="button" disabled={result.page <= 1} onClick={() => goToPage(result.page - 1)}>Anterior</button>
                      <span>Página {formatNumber(result.page)}</span>
                      <button type="button" disabled={result.page >= lastPage} onClick={() => goToPage(result.page + 1)}>Siguiente</button>
                    </nav>}
                </div> : resultTab === 'todo' && licenses?.rows.length ? <div data-pending={catalog.pending} className={styles.resultList}>
                  <p className={styles.contextLine}>Ninguna operación con esta búsqueda{filters.alcance === 'novedades' ? ' en los últimos 12 meses' : ''}, pero sí licencias:</p>
                  <RadarLicenciasResumen licenses={licenses.rows.slice(0, 10)} total={licenses.count} more={licenses.more} near={Boolean(activeNear)} onVerTodas={() => setResultTab('licencias')} />
                </div> : <div className={styles.empty}>
                  <h3>Nada en el radar con estos filtros</h3>
                  {filters.alcance === 'novedades'
                    ? <><p>No hay hitos en los últimos 12 meses en {activeNear ? 'esta zona' : zoneName} con estos criterios.</p>
                      <button type="button" className={styles.primary} onClick={() => changeFilters({alcance: 'operaciones'})}>Ver también operaciones anteriores</button></>
                    : <><p>Prueba un criterio más amplio: muchas fichas aún no tienen cifras o promotor documentado.</p>
                      <button type="button" className={styles.primary} onClick={() => runSearch({alcance: filters.alcance}, true, true)}>Quitar filtros</button></>}
                </div>;

              const mapView = resultTab === 'licencias'
                ? <div className={styles.mapFrame} data-pending={catalog.pending}>
                  {licensePoints.length > 0 ? <RadarMap points={licensePoints} onOpen={() => {}} center={activeNear} licencias />
                    : <p className={styles.empty}>Sin licencias ubicadas con esta búsqueda.</p>}
                </div>
                : <div className={styles.mapFrame} data-pending={catalog.pending}>
                  <p className={styles.contextLine}>{approxCount(result.summary.located)} de {approxCount(count)} operaciones ubicadas.
                    {result.points.length < result.summary.located && ` Se muestran las ${formatNumber(result.points.length)} más recientes.`}
                    {!activeNear && ' Los puntos huecos están en el centro del municipio porque la fuente no delimita el ámbito.'}</p>
                  {result.points.length > 0 || activeNear || (resultTab === 'todo' && licensePoints.length > 0)
                    ? <RadarMap points={result.points} onOpen={openDetails} center={activeNear} licencePoints={resultTab === 'todo' ? licensePoints : []} />
                    : <p className={styles.empty}>Sin operaciones ubicadas con estos filtros.</p>}
                </div>;

              // Pantallas grandes: lista y mapa a la vez; el mapa acompaña al bajar.
              if (split) return <div className={styles.split}><div className={styles.splitList}>{list}</div><div className={styles.splitMap}>{mapView}</div></div>;
              return map ? mapView : list;
            })()}
          </section>
        </div>

        <div className={styles.tray} data-open={selected.length > 0} aria-hidden={selected.length === 0}>
          <div className={styles.trayStack} aria-hidden>
            {compared.map(o => <span key={o.id} style={tone(o.phase)} />)}
          </div>
          <p><strong>{selected.length} {selected.length === 1 ? 'seleccionada' : 'seleccionadas'}</strong><small>hasta 4 para comparar</small></p>
          {plan.compare && <button type="button" className={styles.trayPrimary} tabIndex={selected.length ? 0 : -1} disabled={compared.length < 2}
            onClick={() => setComparing(true)}>Comparar</button>}
          {plan.exportRows > 0 && <button type="button" tabIndex={selected.length ? 0 : -1} onClick={() => exportResults(compared)}>Exportar</button>}
          <button type="button" tabIndex={selected.length ? 0 : -1} aria-label="Limpiar selección" onClick={() => setSelected([])}>×</button>
        </div>
      </>}

      {view === 'Mis búsquedas' && <section className={styles.workspacePanel} aria-labelledby="searches-title">
        <header className={styles.pageHeader}>
          <div><p className={styles.kicker}>Tu espacio</p><h1 id="searches-title">Búsquedas guardadas</h1>
            <p>Vuelve a lanzar tus criterios: cada búsqueda consulta los datos más recientes.</p></div>
          <button type="button" className={styles.primary} onClick={() => setView('Explorador')}>Ir al explorador</button>
        </header>
        {ws.workspace.searches.length ? <ul className={styles.savedGrid}>{ws.workspace.searches.map(search => {
          const zone = [search.filters.municipality && info?.municipalities.find(m => m.slug === search.filters.municipality)?.name, search.filters.province].filter(Boolean).join(', ');
          return <li key={search.id}>
            <h3>{search.name}</h3>
            <div className={styles.tagGroup}>
              <span>{zone || wholeZone}</span>
              <span>{filterLabel('alcance', search.filters.alcance, info)}</span>
              {activeFilters(search.filters).map(key => <span key={key}>{filterLabel(key, search.filters[key], info)}</span>)}
            </div>
            <div className={styles.actions}>
              <button type="button" className={styles.primary} onClick={() => runSearch(search.filters)}>Lanzar búsqueda</button>
              <button type="button" className={styles.ghost} disabled={disabled} onClick={() => setSearchEditor(search)}>Renombrar</button>
              <button type="button" className={styles.ghost} disabled={disabled} onClick={() => setRemovingSearch(search)}>Eliminar</button>
            </div>
          </li>;
        })}</ul> : <div className={styles.empty}>
          <h3>Aún no has guardado ninguna búsqueda</h3>
          <p>Elige una zona, filtra el explorador y pulsa «Guardar búsqueda» para tenerla a mano.</p>
          <button type="button" className={styles.primary} onClick={() => setView('Explorador')}>Explorar operaciones</button>
        </div>}
      </section>}

      {view === 'Mi cartera' && <section className={styles.workspacePanel} aria-labelledby="portfolio-title">
        <header className={styles.pageHeader}>
          <div><p className={styles.kicker}>Tu espacio</p><h1 id="portfolio-title">Mi cartera</h1>
            <p>{followed.length} {followed.length === 1 ? 'operación' : 'operaciones'} en seguimiento. Abre una ficha para cambiar su estado o anotar el próximo paso.</p></div>
          {plan.exportRows > 0 && <button type="button" className={styles.ghost} disabled={!portfolio.length} onClick={() => exportResults(portfolio)}>Exportar cartera</button>}
        </header>
        {followed.length ? <div className={styles.board}>
          {RADAR_STAGES.map(stage => {
            const column = portfolio.filter(o => items[o.id]?.stage === stage);
            return <section key={stage} className={styles.column} style={{'--stage': stageTones[stage]} as CSSProperties} aria-label={stage}>
              <h2>{stage}<span>{column.length}</span></h2>
              {column.length ? <ul>{column.map(o => <li key={o.id} style={tone(o.phase)}>
                <button type="button" className={styles.boardCard} onClick={() => openDetails(o.id)}>
                  <StageTrack phase={o.phase} />
                  <strong>{o.title}</strong>
                  <small>{o.municipality}</small>
                  <span className={styles.boardNext}>{items[o.id].next_step || 'Sin próximo paso'}</span>
                  <small>{items[o.id].due_date ? `Objetivo · ${formatDate(items[o.id].due_date!)}` : o.lastEvent ? `Último hito · ${formatDate(o.lastEvent)}` : ''}</small>
                </button>
              </li>)}</ul> : <p className={styles.columnEmpty}>Vacío</p>}
            </section>;
          })}
        </div> : <div className={styles.empty}>
          <h3>Todavía no sigues ninguna operación</h3>
          <p>Abre una ficha y pulsa «Añadir a cartera» para guardar notas y el próximo paso.</p>
          <button type="button" className={styles.primary} onClick={() => setView('Explorador')}>Explorar operaciones</button>
        </div>}
      </section>}

      {view === 'Avisos' && <RadarAlerts account={ws} onOpen={openDetails} onPlans={() => showPlans()} />}
      {view === 'Planes' && <RadarPlans account={ws} onSignIn={next => ws.signIn(next)} />}
      {view === 'Mi cuenta' && (ws.account ? <RadarAccountPanel account={ws} info={info} onPlans={() => showPlans()} />
        : <div className={styles.empty}><h3>Entra para ver tu cuenta</h3><button type="button" className={styles.primary} onClick={() => ws.signIn()}>Entrar</button></div>)}

      <p className={styles.footnote}>Cada cifra enlaza a su fuente oficial en la ficha. Varios registros pueden corresponder a una misma operación.</p>

      {/* Sin sesión no se abre la ficha (taparía el acceso); el enlace ?o= se conserva para después de entrar. */}
      {openId && opportunity && (ws.account || !ws.accountsEnabled) && <RadarDetails key={opportunity.id} opportunity={opportunity}
        loading={!detail} query={view === 'Explorador' ? filters.query : ''}
        item={items[opportunity.id]} disabled={disabled} feedback={ws.error || ws.message}
        onUnlock={() => {openDetails(null); showPlans();}} signedIn={Boolean(ws.account)} onSignIn={() => ws.signIn()}
        onSave={item => void ws.saveItem(item)} onRemove={() => void ws.removeItem(opportunity.id)} onClose={() => openDetails(null)} />}
      {firstSteps && <RadarFirstSteps account={ws} info={info} onClose={finished => {
        setFirstStepsClosed(true);
        setView('Explorador');
        setNotice(finished ? 'Todo listo: te avisaremos por correo cuando aparezcan operaciones que encajen con tu búsqueda.'
          : 'Puedes elegir zona, búsquedas y avisos cuando quieras en Mi cuenta y Mis búsquedas.');
      }} />}
      {comparing && <RadarComparison opportunities={compared} onClose={() => setComparing(false)} />}
      {searchEditor && <SearchEditor wholeZone={wholeZone} failure={ws.error}
        onUpgrade={ws.limitHit ? () => {setSearchEditor(null); showPlans(ws.error);} : undefined} search={searchEditor === true ? undefined : searchEditor}
        filters={searchEditor === true ? filters : searchEditor.filters} onSave={ws.saveSearch} info={info}
        onClose={() => setSearchEditor(null)} disabled={disabled} />}
      {removingSearch && <RadarDialog title="Eliminar búsqueda" onClose={() => setRemovingSearch(null)}>
        <div className={styles.modalForm}><p>¿Eliminar «{removingSearch.name}»? No afecta a tu cartera.</p>
          <button className={styles.primary} disabled={disabled} onClick={async () => {
            if (await ws.removeSearch(removingSearch.id)) setRemovingSearch(null);
          }}>Eliminar búsqueda</button></div>
      </RadarDialog>}
    </div>
  );
}
