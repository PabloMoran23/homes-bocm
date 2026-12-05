'use client';

import {useEffect, useState, type ReactNode} from 'react';
import styles from './RadarHero.module.css';

export type RadarModo = 'texto' | 'direccion';

/** «6.011» y no «6011»: en español el punto de miles no sale por defecto con 4 cifras. */
const MILES = new Intl.NumberFormat('es-ES', {useGrouping: 'always'});

/** Pantalla de radar animada: anillos, barrido y señales que aparecen al pasar. */
export function RadarScope({className = ''}: {className?: string}) {
  const blips = [
    {x: 68, y: 30, d: .3}, {x: 30, y: 38, d: 1.4}, {x: 74, y: 66, d: 2.1}, {x: 44, y: 72, d: 2.9},
    {x: 58, y: 48, d: 3.5}, {x: 24, y: 60, d: 1.9}, {x: 82, y: 46, d: .9},
  ];
  return (
    <div className={`${styles.scope} ${className}`} aria-hidden="true">
      <div className={styles.rings} />
      <div className={styles.cross} />
      <div className={styles.sweep} />
      {blips.map((b, i) => <span key={i} className={styles.blip} style={{left: `${b.x}%`, top: `${b.y}%`, animationDelay: `${b.d}s`}} />)}
      <span className={styles.core} />
    </div>
  );
}

/** Radar pequeño para los estados de carga. */
export function RadarBuscando({texto = 'Buscando…'}: {texto?: string}) {
  return <div className={styles.loading} role="status"><RadarScope className={styles.scopeMini} /><span>{texto}</span></div>;
}

const MODOS: {id: RadarModo; titulo: string; como: string; das: string; icono: ReactNode}[] = [
  {
    id: 'texto',
    titulo: 'Por zona o texto',
    como: 'Escribe una calle, un ámbito, un promotor o un expediente, o elige provincia y municipio.',
    das: 'Proyectos con su fase, cifras y promotor, y todas las licencias que coinciden.',
    icono: <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round"><circle cx="10.5" cy="10.5" r="6.5" /><path d="m15.5 15.5 5 5" /></svg>,
  },
  {
    id: 'direccion',
    titulo: 'Por dirección',
    como: 'Elige una dirección y un radio: 300 m, 500 m, 1 km o 2 km.',
    das: 'El mapa con todo lo que hay alrededor: proyectos y licencias, del más cercano al más lejano.',
    icono: <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"><path d="M12 21s-7-5.6-7-11a7 7 0 1 1 14 0c0 5.4-7 11-7 11Z" /><circle cx="12" cy="10" r="2.5" /></svg>,
  },
];

/** Cifra que sube de 0 a su valor al aparecer (sin animación si el sistema lo pide). */
function Contador({valor: exacto}: {valor: number}) {
  // Como el resto del radar: redondeado a la centena hacia abajo y con «+» («36.700+»).
  const valor = exacto >= 1000 ? Math.floor(exacto / 100) * 100 : exacto;
  const [visto, setVisto] = useState(0);
  useEffect(() => {
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
      const frame = requestAnimationFrame(() => setVisto(valor));
      return () => cancelAnimationFrame(frame);
    }
    const inicio = performance.now();
    const duracion = 1400;
    let frame = 0;
    const paso = (ahora: number) => {
      const t = Math.min(1, (ahora - inicio) / duracion);
      // También mientras sube, en centenas: nunca se ve una cifra exacta con «+».
      const actual = valor * (1 - Math.pow(1 - t, 3));
      setVisto(t >= 1 ? valor : valor >= 1000 ? Math.floor(actual / 100) * 100 : Math.round(actual));
      if (t < 1) frame = requestAnimationFrame(paso);
    };
    frame = requestAnimationFrame(paso);
    return () => cancelAnimationFrame(frame);
  }, [valor]);
  return <>{MILES.format(visto)}{exacto >= 10 ? '+' : ''}</>;
}

export type RadarCifra = {valor: number; texto: string};

/**
 * Cabecera del radar: qué es, las dos formas de buscar (y qué da cada una),
 * el buscador del modo elegido y las cifras de todo lo que hay.
 */
export function RadarHero({modo, onModo, children, cifras}: {
  modo: RadarModo;
  onModo: (modo: RadarModo) => void;
  children: ReactNode;
  /** Cifras grandes de lo que hay en el radar. */
  cifras?: RadarCifra[] | null;
}) {
  return (
    <section className={styles.hero} aria-labelledby="radar-hero-titulo">
      <RadarScope className={styles.scopeHero} />
      <div className={styles.content}>
        <p className={styles.kicker}><span className={styles.live} /> Homes Radar · Toda España</p>
        <h1 id="radar-hero-titulo">Entérate el primero de lo que se mueve</h1>
        <p className={styles.lead}>Proyectos urbanísticos y licencias, con su fase, sus cifras y su fuente oficial. Elige cómo quieres buscar:</p>
        <div className={styles.modos} role="tablist" aria-label="Cómo buscar en el radar">
          {MODOS.map(m => (
            <button key={m.id} type="button" role="tab" aria-selected={modo === m.id} className={styles.modo} onClick={() => onModo(m.id)}>
              <span className={styles.modoIcono}>{m.icono}</span>
              <span className={styles.modoTexto}>
                <strong>{m.titulo}</strong>
                <span>{m.como}</span>
                <em><b>Te da:</b> {m.das}</em>
              </span>
            </button>
          ))}
        </div>
        <div className={styles.buscador}>{children}</div>
        {cifras?.length ? <dl className={styles.cifras}>
          {cifras.map(c => <div key={c.texto}><dt>{c.texto}</dt><dd><Contador valor={c.valor} /></dd></div>)}
        </dl> : null}
      </div>
    </section>
  );
}
