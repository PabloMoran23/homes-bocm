import styles from "./RadarModos.module.css";

/** Selector de modo dentro del radar (sin cambiar de página). */
export function RadarModoSelector({ modo, onChange }: { modo: "texto" | "direccion"; onChange: (modo: "texto" | "direccion") => void }) {
  return (
    <div className={styles.modos} role="tablist" aria-label="Cómo buscar en el radar">
      <button type="button" role="tab" className={styles.modo} aria-selected={modo === "texto"} onClick={() => onChange("texto")}>Por zona o texto</button>
      <button type="button" role="tab" className={styles.modo} aria-selected={modo === "direccion"} onClick={() => onChange("direccion")}>Por dirección: lo que hay cerca</button>
    </div>
  );
}
