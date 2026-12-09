'use client';

import {useEffect, useId, useState, type CSSProperties, type ReactNode} from 'react';
import {HERO_MAP_CIUDADES, HERO_MAP_FILAS, HERO_MAP_H, HERO_MAP_PASO, HERO_MAP_W} from '@/lib/radar-hero-map';
import styles from './RadarHero.module.css';

export type RadarModo = 'texto' | 'direccion';

/** «6.011» y no «6011»: en español el punto de miles no sale por defecto con 4 cifras. */
const MILES = new Intl.NumberFormat('es-ES', {useGrouping: 'always'});

const DURACION = 9; // segundos que tarda el barrido en cruzar el mapa
const BANDA = 150;   // anchura de la franja de luz (unidades del mapa)

/** La retícula entera como un solo trazado: cada punto es un segmento nulo con extremo redondo. */
const PUNTOS = HERO_MAP_FILAS.map(([y, ...tramos]) => {
  let d = '';
  for (let i = 0; i < tramos.length; i += 2) {
    for (let k = 0; k < tramos[i + 1]; k++) d += `M${+(tramos[i] + k * HERO_MAP_PASO).toFixed(1)} ${y}h0`;
  }
  return d;
}).join('');

/**
 * España en puntos con un barrido de luz de oeste a este: cada ciudad emite su señal
 * justo cuando la franja pasa por encima. La mitad de las ciudades salta en pasadas alternas.
 */
export function RadarMapa({className = '', rotulos = true}: {className?: string; rotulos?: boolean}) {
  const id = useId().replace(/:/g, '');
  const ciclo = (x: number) => ((x + BANDA / 2) / (HERO_MAP_W + BANDA)) * DURACION;
  return (
    <svg className={`${styles.mapa} ${className}`} viewBox={`0 0 ${HERO_MAP_W} ${HERO_MAP_H}`} aria-hidden="true"
      style={{'--dur': `${DURACION}s`, '--banda': `${HERO_MAP_W + BANDA}px`} as CSSProperties}>
      <defs>
        <linearGradient id={`${id}-luz`} x1="0" x2="1" y1="0" y2="0">
          <stop offset="0" stopColor="#fff" stopOpacity="0" />
          <stop offset=".78" stopColor="#fff" stopOpacity=".85" />
          <stop offset="1" stopColor="#fff" stopOpacity="0" />
        </linearGradient>
        <linearGradient id={`${id}-linea`} x1="0" x2="0" y1="0" y2="1">
          <stop offset="0" stopColor="#c6efe7" stopOpacity="0" />
          <stop offset=".5" stopColor="#c6efe7" stopOpacity=".7" />
          <stop offset="1" stopColor="#c6efe7" stopOpacity="0" />
        </linearGradient>
        <mask id={`${id}-barrido`} maskUnits="userSpaceOnUse" x="0" y="0" width={HERO_MAP_W} height={HERO_MAP_H}>
          <rect className={styles.banda} x={-BANDA} y="0" width={BANDA} height={HERO_MAP_H} fill={`url(#${id}-luz)`} />
        </mask>
      </defs>
      <path className={styles.puntos} d={PUNTOS} />
      <path className={styles.puntosLuz} d={PUNTOS} mask={`url(#${id}-barrido)`} />
      <rect className={`${styles.banda} ${styles.linea}`} x={-BANDA * .22 - 1} y="0" width="1.5" height={HERO_MAP_H} fill={`url(#${id}-linea)`} />
      {HERO_MAP_CIUDADES.map((c, i) => {
        const alterna = i % 2 === 1;
        const style = {
          '--retraso': `${ciclo(c.x) + (alterna ? DURACION : 0)}s`,
          '--ciclo': `${DURACION * 2}s`,
        } as CSSProperties;
        return (
          <g key={c.nombre} transform={`translate(${c.x} ${c.y})`} style={style}>
            <circle className={styles.onda} r="22" />
            <circle className={styles.senal} r="3.6" />
            {rotulos && c.rotulo && <g className={styles.rotulo}>
              <rect x="10" y="-11" width={c.nombre.length * 7.4 + 18} height="22" rx="11" />
              <text x="19" y="4">{c.nombre}</text>
            </g>}
          </g>
        );
      })}
    </svg>
  );
}

/** Radar pequeño para los estados de carga: el mapa con su barrido. */
export function RadarBuscando({texto = 'Buscando…'}: {texto?: string}) {
  return <div className={styles.loading} role="status"><span className={styles.mapaMiniCaja}><RadarMapa className={styles.mapaMini} rotulos={false} /></span><span>{texto}</span></div>;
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
  const elegido = MODOS.find(m => m.id === modo) || MODOS[0];
  return (
    <section className={styles.hero} aria-labelledby="radar-hero-titulo">
      <div className={styles.fondo} aria-hidden="true" />
      <div className={styles.copy}>
        <p className={styles.kicker}><span className={styles.live} /> Homes Radar · Toda España</p>
        <h1 id="radar-hero-titulo">Entérate el primero de lo que se mueve</h1>
        <p className={styles.lead}>Proyectos urbanísticos y licencias, con su fase, sus cifras y su fuente oficial.</p>
      </div>
      <div className={styles.visual}><RadarMapa /></div>
      <div className={styles.busqueda}>
        <div className={styles.modos} role="tablist" aria-label="Cómo buscar en el radar">
          {MODOS.map(m => (
            <button key={m.id} type="button" role="tab" aria-selected={modo === m.id} className={styles.modo} onClick={() => onModo(m.id)}>
              <span className={styles.modoIcono}>{m.icono}</span>{m.titulo}
            </button>
          ))}
        </div>
        <p className={styles.modoAyuda}>{elegido.como} <span>Te da: {elegido.das}</span></p>
        <div className={styles.buscador}>{children}</div>
      </div>
      {cifras?.length ? <dl className={styles.cifras}>
        {cifras.map(c => <div key={c.texto}><dt>{c.texto}</dt><dd><Contador valor={c.valor} /></dd></div>)}
      </dl> : null}
    </section>
  );
}
