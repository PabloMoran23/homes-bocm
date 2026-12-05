import {comparativaPlanes, type Celda} from '@/lib/plan-comparativa';
import {RADAR_PLAN_IDS, RADAR_PLANS} from '@/lib/radar-plans';
import styles from './PlanComparativa.module.css';

function Valor({celda}: {celda: Celda}) {
  if (celda === true) return <span className={styles.si} aria-label="Incluido">✓</span>;
  if (celda === false) return <span className={styles.no} aria-label="No incluido">—</span>;
  return <span>{celda}</span>;
}

/** Tabla con lo que da cada plan, fila a fila. */
export function PlanComparativa() {
  const grupos = comparativaPlanes();
  return (
    <section className={styles.wrap} aria-labelledby="comparativa-title">
      <header className={styles.header}>
        <p className={styles.kicker}>Comparativa</p>
        <h2 id="comparativa-title">Qué incluye cada plan</h2>
      </header>
      <div className={styles.scroll}>
        <table className={styles.table}>
          <thead>
            <tr>
              <th scope="col"><span className="sr-only">Función</span></th>
              {RADAR_PLAN_IDS.map(id => <th key={id} scope="col" data-plan={id}>
                {RADAR_PLANS[id].name}
                <small>{RADAR_PLANS[id].price} €/mes</small>
              </th>)}
            </tr>
          </thead>
          {grupos.map(grupo => (
            <tbody key={grupo.titulo}>
              <tr className={styles.grupo}><th scope="rowgroup" colSpan={RADAR_PLAN_IDS.length + 1}>{grupo.titulo}</th></tr>
              {grupo.filas.map(fila => (
                <tr key={fila.etiqueta}>
                  <th scope="row">{fila.etiqueta}{fila.detalle ? <small>{fila.detalle}</small> : null}</th>
                  {RADAR_PLAN_IDS.map(id => <td key={id} data-plan={id}><Valor celda={fila.valores[id]} /></td>)}
                </tr>
              ))}
            </tbody>
          ))}
        </table>
      </div>
    </section>
  );
}
