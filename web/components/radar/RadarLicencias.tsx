'use client';

import type {RadarLicense} from '@/lib/radar';
import {approxCount, relativeDate} from './radarFormat';
import styles from './RadarApp.module.css';

function fecha(value: string | null) {
  if (!value) return null;
  const date = new Date(`${value.slice(0, 10)}T12:00:00`);
  return Number.isNaN(date.getTime()) ? null : date.toLocaleDateString('es-ES', {day: 'numeric', month: 'short', year: 'numeric'});
}

/** Licencias que encajan con la búsqueda, con el mismo formato de tarjeta que las operaciones. */
export function RadarLicencias({licenses, onLocate}: {licenses: RadarLicense[]; onLocate?: (license: RadarLicense) => void}) {
  return (
    <ol className={styles.cards}>
      {licenses.map(l => {
        const when = relativeDate(l.date);
        const meta = [l.type && l.type !== l.title ? l.type : null, l.use, l.procedure && l.procedure !== l.type ? l.procedure : null].filter(Boolean);
        return (
          <li key={l.id} className={styles.card} data-selectable={false} style={{'--phase': '#4f7339'} as React.CSSProperties}>
            <div className={styles.cardMain}>
              <div className={styles.cardKicker}>
                <span className={styles.stage}>Licencia</span>
                <span className={styles.place}>{[l.municipality, l.province !== l.municipality ? l.province : null].filter(Boolean).join(', ')}</span>
                {when && <time dateTime={l.date || undefined} className={styles.when} title={fecha(l.date) || undefined}>{when}</time>}
              </div>
              <h3 className={styles.licenseTitle}>{l.title}</h3>
              {l.address && <p className={styles.cardOperation}>{l.address}{l.district ? ` · ${l.district}` : ''}</p>}
              {meta.length > 0 && <p className={styles.cardMeta}>{meta.join(' · ')}</p>}
              <div className={styles.factRow}>
                {fecha(l.date) && <span className={styles.fact}>Fecha <strong>{fecha(l.date)}</strong></span>}
                {l.holder && <span className={styles.fact}>Titular <strong>{l.holder}</strong></span>}
                {onLocate && l.lat != null && l.lng != null && <button type="button" className={styles.textButton} onClick={() => onLocate(l)}>Ver en el mapa</button>}
              </div>
            </div>
          </li>
        );
      })}
    </ol>
  );
}

/**
 * Bloque compacto de licencias dentro del listado general: las más relevantes
 * (más recientes o más cercanas) y un acceso a todas.
 */
export function RadarLicenciasResumen({licenses, total, more, near, onVerTodas}: {
  licenses: RadarLicense[];
  total: number;
  more: boolean;
  near: boolean;
  onVerTodas: () => void;
}) {
  if (!licenses.length) return null;
  const cuantas = more ? 'Más de 1.000' : approxCount(total);
  return (
    <section className={styles.licenseBlock} aria-label="Licencias de esta búsqueda">
      <header>
        <div>
          <p className={styles.licenseBlockKicker}>Licencias</p>
          <h3>{cuantas} {total === 1 ? 'licencia' : 'licencias'} {near ? 'alrededor' : 'en esta búsqueda'}</h3>
        </div>
        <button type="button" className={styles.licenseBlockAll} onClick={onVerTodas}>Ver {total === 1 ? 'la licencia' : 'todas'} <span aria-hidden>→</span></button>
      </header>
      <ul>
        {licenses.map(l => (
          <li key={l.id}>
            <span className={styles.licenseDot} aria-hidden />
            <span className={styles.licenseMain}>
              <strong>{l.title}</strong>
              <span>{[l.address, l.municipality].filter(Boolean).join(' · ')}</span>
            </span>
            <time dateTime={l.date || undefined}>{fecha(l.date) || ''}</time>
          </li>
        ))}
      </ul>
    </section>
  );
}
