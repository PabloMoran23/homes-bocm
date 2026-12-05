'use client';

import {LockGlyph} from './LockGlyph';
import {useEffect, useId, useRef, useState, type CSSProperties, type ReactNode} from 'react';
import {RADAR_STAGES, documentMatches, recordTypeLabel, safeUrl, sourceUrl, type RadarFact, type RadarItem, type RadarOpportunity, type RadarStage} from '@/lib/radar';
import {headlineFacts, relativeDate} from './radarFormat';
import {PHASE_HINT, PHASE_STEPS, phaseTone} from './radarTheme';
import styles from './RadarApp.module.css';

const numberFormat = new Intl.NumberFormat('es-ES');
const dateFormat = new Intl.DateTimeFormat('es-ES', {day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC'});

export function formatDate(value: string | null) {
  return value ? dateFormat.format(new Date(value)) : 'Sin fecha';
}

export function metric(value: RadarOpportunity['homes']) {
  if (value.conflict) return 'Cifras en conflicto';
  return value.value === null ? 'Sin dato' : numberFormat.format(value.value);
}

function Source({url, children}: {url: string | null; children: ReactNode}) {
  const href = safeUrl(url);
  return href ? <a href={href} target="_blank" rel="noopener noreferrer">{children}</a> : null;
}

export function RadarDialog({title, onClose, children, drawer = false, kicker, accent}: {
  title: string; onClose: () => void; children: ReactNode; drawer?: boolean; kicker?: ReactNode; accent?: string;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  const titleId = useId();
  useEffect(() => {
    const dialog = ref.current;
    dialog?.showModal();
    return () => dialog?.close();
  }, []);

  return (
    <dialog ref={ref} className={drawer ? styles.drawer : styles.dialog} aria-labelledby={titleId}
      style={accent ? {'--phase': accent} as CSSProperties : undefined}
      onCancel={event => {event.preventDefault(); onClose();}}
      onClick={event => {if (event.target === event.currentTarget) onClose();}}>
      <div className={styles.dialogBody}>
        <header className={styles.dialogHeader}>
          <div>{kicker && <p className={styles.dialogKicker}>{kicker}</p>}<h2 id={titleId}>{title}</h2></div>
          <button type="button" onClick={onClose} aria-label="Cerrar">×</button>
        </header>
        {children}
      </div>
    </dialog>
  );
}

/** Convierte los enlaces Markdown del resumen en enlaces seguros. */
/** Enlace del hito que se muestra (rótulo y fecha de la ficha), no del primero de la cronología. */
function lastEventUrl(o: RadarOpportunity): string | null {
  const same = o.events.find(event => event.date === o.lastEvent && (!o.lastEventLabel || event.label === o.lastEventLabel));
  return same?.url || o.link || o.events[0]?.url || null;
}

function RichText({text}: {text: string}) {
  const parts: ReactNode[] = [];
  const pattern = /\[([^\]]+)\]\(([^)\s]+)\)/g;
  let last = 0;
  for (const match of text.matchAll(pattern)) {
    const index = match.index ?? 0;
    parts.push(text.slice(last, index));
    const href = safeUrl(sourceUrl(match[2]));
    parts.push(href ? <a key={index} href={href} target="_blank" rel="noopener noreferrer">{match[1]}</a> : match[1]);
    last = index + match[0].length;
  }
  parts.push(text.slice(last));
  return <>{parts}</>;
}

function FactList({facts}: {facts: RadarFact[]}) {
  if (!facts.length) return <p className={styles.muted}>Sin datos documentados en esta selección.</p>;
  return (
    <ul className={styles.factList}>
      {facts.map((fact, index) => (
        <li key={index}>
          <strong>{fact.label}</strong>
          <p>{fact.value}</p>
          {fact.excerpt && <blockquote>{fact.excerpt}</blockquote>}
          <Source url={fact.url}>{fact.sourceName || 'Abrir fuente'}</Source>
          {fact.sourceDate && <small> · {formatDate(fact.sourceDate)}</small>}
        </li>
      ))}
    </ul>
  );
}

function TrackingEditor({id, item, onSave, disabled}: {
  id: string; item?: RadarItem; onSave: (item: RadarItem) => void; disabled: boolean;
}) {
  const [stage, setStage] = useState<RadarStage>(item?.stage || 'Por revisar');
  const [note, setNote] = useState(item?.note || '');
  const [nextStep, setNextStep] = useState(item?.next_step || '');
  const [dueDate, setDueDate] = useState(item?.due_date || '');
  return (
    <form className={styles.stack} onSubmit={event => {
      event.preventDefault();
      const date = new FormData(event.currentTarget).get('due_date');
      onSave({opportunity_id: id, stage, note, next_step: nextStep, due_date: typeof date === 'string' && date ? date : null});
    }}>
      <div className={styles.fieldPair}>
        <label>Estado de trabajo<select value={stage} onChange={event => setStage(event.target.value as RadarStage)}>
          {RADAR_STAGES.map(value => <option key={value}>{value}</option>)}
        </select></label>
        <label>Fecha objetivo<input type="date" name="due_date" value={dueDate} onInput={event => setDueDate(event.currentTarget.value)} /></label>
      </div>
      <label>Próximo paso<input value={nextStep} onChange={event => setNextStep(event.target.value)} maxLength={500}
        placeholder="Ej. comprobar si se ha solicitado licencia" /></label>
      <label>Notas privadas<textarea value={note} onChange={event => setNote(event.target.value)} maxLength={4000} rows={4} /></label>
      <button className={styles.primary} disabled={disabled}>Guardar seguimiento</button>
    </form>
  );
}

export function RadarDetails({opportunity, query, item, onSave, onRemove, onClose, disabled, feedback, loading = false,
  signedIn = true, onSignIn, onUnlock}: {
  opportunity: RadarOpportunity; query: string; item?: RadarItem; onSave: (item: RadarItem) => void;
  onRemove: () => void; onClose: () => void; disabled: boolean; feedback: string; loading?: boolean;
  /** Sin sesión, «Añadir a cartera» pide entrar. */
  signedIn?: boolean; onSignIn?: () => void;
  /** Ficha recortada por el plan: muestra cómo desbloquearla. */
  onUnlock?: () => void;
}) {
  const facts = headlineFacts(opportunity);
  const stageIndex = PHASE_STEPS.indexOf(opportunity.phase);
  const matches = documentMatches(opportunity, query);
  const [section, setSection] = useState(matches.length ? 'Fuentes' : 'Resumen');
  const [copyStatus, setCopyStatus] = useState('');
  const [confirmRemoval, setConfirmRemoval] = useState(false);

  async function copyLink() {
    const url = new URL('/radar', window.location.origin);
    url.searchParams.set('o', opportunity.id);
    try {
      await navigator.clipboard.writeText(url.href);
      setCopyStatus('Enlace copiado.');
    } catch {
      setCopyStatus(url.href);
    }
  }

  return (
    <RadarDialog title={opportunity.title} onClose={onClose} drawer accent={phaseTone(opportunity.phase).ink}
      kicker={<><span className={styles.phasePill}>{opportunity.phase || recordTypeLabel(opportunity.recordType) || 'Sin etapa'}</span>{[opportunity.municipality, opportunity.district, opportunity.province !== opportunity.municipality ? opportunity.province : null, opportunity.kind].filter(Boolean).join(' · ')}</>}>
      <div className={styles.detailLead}>
        {opportunity.phase ? <div className={styles.journey} aria-label={`Etapa: ${opportunity.phase}`}>
          <ol>{PHASE_STEPS.map((step, index) => <li key={step} data-on={stageIndex >= 0 && index <= stageIndex} data-current={index === stageIndex}>{step}</li>)}</ol>
          <p>{PHASE_HINT[opportunity.phase]}</p>
        </div> : <p className={styles.figureNote}>No es una operación urbanística: no tiene etapa del plan a la obra.</p>}
        <dl className={styles.figurePair}>
          {facts.length ? facts.map(fact => <div key={fact.label}><dt>{fact.label}</dt><dd title={fact.title}>{fact.value}</dd></div>)
            : opportunity.locked ? <><div className={styles.lockedFigure}><dt>Viviendas</dt><dd aria-label="Con un plan de pago">███</dd></div>
              <div className={styles.lockedFigure}><dt>Promotor</dt><dd aria-label="Con un plan de pago">████████</dd></div></>
            : <div data-empty><dt>Cifras</dt><dd>Sin cifras documentadas</dd></div>}
          <div><dt>Último hito{opportunity.lastEvent && ` · ${relativeDate(opportunity.lastEvent)}`}</dt>
            <dd className={styles.figureText}>{(opportunity.lastEventLabel ?? opportunity.events[0]?.label) || 'Sin hito fechado'}{opportunity.lastEvent && <small>{formatDate(opportunity.lastEvent)}</small>}</dd></div>
        </dl>
        {opportunity.homesText && <p className={styles.figureNote}>{opportunity.homesText}</p>}
        {(opportunity.promoter || opportunity.builder) && <dl className={styles.people}>
          {opportunity.promoter && <div><dt>{opportunity.promoter.role}</dt><dd>{opportunity.promoter.name}</dd></div>}
          {opportunity.builder && <div><dt>Constructor</dt><dd>{opportunity.builder}</dd></div>}
        </dl>}
        <div className={styles.tagGroup}>
          {recordTypeLabel(opportunity.recordType) && <span>{recordTypeLabel(opportunity.recordType)}</span>}
          {opportunity.uses.map(use => <span key={use}>{use}</span>)}
          {(opportunity.intervention || opportunity.reportedType) && <span>{opportunity.intervention || opportunity.reportedType}</span>}
          {opportunity.designation && <span>{opportunity.designation}</span>}
        </div>
        <div className={styles.actions}>
          {item ? <button type="button" className={styles.tracked} onClick={() => {setSection('Seguimiento'); setConfirmRemoval(false);}}>✓ En cartera · {item.stage}</button>
            : <button type="button" className={styles.primary} disabled={disabled} onClick={() => {
              if (!signedIn) {onSignIn?.(); return;}
              setSection('Seguimiento');
              onSave({opportunity_id: opportunity.id, stage: 'Por revisar', note: ''});
            }}>+ Añadir a cartera</button>}
          <button type="button" className={styles.ghost} onClick={copyLink}>Copiar enlace</button>
          {safeUrl(opportunity.link) && <a className={styles.officialLink} href={safeUrl(opportunity.link)!} target="_blank" rel="noopener noreferrer">Ver expediente oficial ↗</a>}
        </div>
        {loading && <p className={styles.muted} role="status">Cargando la investigación completa…</p>}
        {(copyStatus || feedback) && <p className={styles.muted} role="status">{copyStatus || feedback}</p>}
      </div>
      {opportunity.locked ? <div className={styles.detailContent}>
        {opportunity.summary && <p className={styles.lockedSummary}>{opportunity.summary}</p>}
        <div className={styles.lockedDetail}>
          <p className={styles.lockedKicker}><span aria-hidden><LockGlyph /></span> Ficha completa</p>
          <h3>Todo lo que sabemos de este proyecto</h3>
          <ul className={styles.lockedList}>
            <li>Cifras: viviendas, superficie y edificabilidad</li>
            <li>Quién está detrás: promotor y su papel</li>
            <li>Cronología completa y qué falta por confirmar</li>
            <li>El enlace a cada fuente oficial</li>
          </ul>
          <div className={styles.lockedActions}>
            <button type="button" className={styles.lockedPrimary} onClick={onUnlock}>Probar Profesional 14 días gratis</button>
            <span>Sin permanencia · cancela cuando quieras</span>
          </div>
        </div>
      </div> : <>
      <div className={styles.detailTabs} aria-label="Secciones de la ficha">
        {['Resumen', 'Fuentes', 'Cronología', 'Seguimiento'].map(value => (
          <button key={value} type="button" aria-pressed={section === value} onClick={() => setSection(value)}>{value}
            {value === 'Fuentes' && matches.length > 0 && <span>{matches.length}</span>}
            {value === 'Cronología' && <span>{opportunity.events.length}</span>}</button>
        ))}
      </div>
      <div className={styles.detailContent}>
        {section === 'Resumen' && <>
          {opportunity.hypothesis && <div className={styles.hypothesis}><strong>Siguiente comprobación sugerida</strong><p>{opportunity.hypothesis}</p></div>}
          {opportunity.operation && opportunity.operation !== opportunity.title && <p className={styles.muted}>Forma parte de: {opportunity.operation}</p>}
          <h3>Qué se está preparando</h3>
          {opportunity.summary ? <p className={styles.preserve}><RichText text={opportunity.summary} /></p>
            : <p className={styles.muted}>Ficha de catálogo. Consulta el expediente para ampliar la información.</p>}
          <Source url={opportunity.records[0]?.url || null}>Abrir fuente del expediente</Source>
          {opportunity.gaps.length > 0 && <><h3>Qué falta por confirmar</h3><ul className={styles.bullets}>
            {opportunity.gaps.map(gap => <li key={gap}>{gap}</li>)}
          </ul></>}
        </>}
        {section === 'Fuentes' && <>
          {matches.length > 0 && <><h3>Fragmentos que coinciden con «{query}»</h3><FactList facts={matches} /></>}
          <h3>Actores y roles documentados</h3><FactList facts={opportunity.actors} />
          <h3>Cifras y alcance</h3><FactList facts={opportunity.figures} />
          <h3>Otros hechos documentados</h3><FactList facts={opportunity.useEvidence} />
          <h3>Expedientes</h3>
          <ul className={styles.factList}>{opportunity.records.map(record => <li key={record.id}>
            <strong>{record.number}</strong><p>{record.title}</p><Source url={record.url}>Abrir fuente del expediente</Source>
          </li>)}</ul>
        </>}
        {section === 'Cronología' && <>
          <h3>Hitos recogidos</h3>
          {!opportunity.events.length && <p className={styles.muted}>Sin hitos fechados en este corte.</p>}
          <ol className={styles.timeline}>{opportunity.events.map((event, index) => (
            <li key={index} data-latest={index === 0}>
              <time dateTime={event.date}>{formatDate(event.date)}</time>
              <strong>{event.label}</strong><p>{event.text}</p>
              <Source url={event.url}>Abrir evidencia</Source>
              {event.source_date && <small> · Fecha de la fuente {formatDate(event.source_date)}</small>}
            </li>
          ))}</ol>
        </>}
        {section === 'Seguimiento' && <>
          <TrackingEditor id={opportunity.id} item={item} onSave={onSave} disabled={disabled} />
          {item && <div className={styles.actions}>
            {confirmRemoval ? <>
              <span>Se eliminarán también las notas y el próximo paso.</span>
              <button disabled={disabled} onClick={() => {onRemove(); setConfirmRemoval(false);}}>Confirmar retirada</button>
              <button onClick={() => setConfirmRemoval(false)}>Cancelar</button>
            </> : <button onClick={() => setConfirmRemoval(true)}>Quitar de la cartera</button>}
          </div>}
        </>}
      </div>
      </>}
    </RadarDialog>
  );
}

export function RadarComparison({opportunities, onClose}: {opportunities: RadarOpportunity[]; onClose: () => void}) {
  const fields: Array<[string, (opportunity: RadarOpportunity) => ReactNode]> = [
    ['Ubicación', o => [o.municipality, o.district, o.province !== o.municipality ? o.province : null].filter(Boolean).join(' · ')],
    ['Uso', o => o.uses.join(', ') || 'Sin clasificar'],
    ['Etapa', o => o.phase],
    ['Viviendas totales', o => metric(o.homes)],
    ['Edificabilidad total', o => metric(o.buildable) + (o.buildable.value !== null ? ' m²' : '')],
    ['Último hito', o => o.events[0] ? <>{o.lastEventLabel ?? o.events[0].label}<br />{formatDate(o.lastEvent)} · <Source url={lastEventUrl(o)}>Fuente</Source></> : 'Sin hito fechado'],
    ['Actor documentado', o => o.actors[0]?.value || 'Sin dato'],
    ['Por comprobar', o => o.hypothesis || o.gaps[0] || 'Sin revisión editorial'],
  ];
  return (
    <RadarDialog title="Comparar actuaciones" onClose={onClose}>
      <div className={styles.tableScroll}>
        <table className={styles.compareTable}><thead><tr><th scope="col">Campo</th>
          {opportunities.map(o => <th key={o.id} scope="col">{o.title}</th>)}</tr></thead>
          <tbody>{fields.map(([label, value]) => <tr key={label}><th scope="row">{label}</th>
            {opportunities.map(o => <td key={o.id}>{value(o)}</td>)}</tr>)}</tbody></table>
      </div>
    </RadarDialog>
  );
}
