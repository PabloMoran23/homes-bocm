import Link from "next/link";

/**
 * Invitación al radar desde la ficha: quien llega por un proyecto descubre
 * que hay miles más como este, con avisos de lo nuevo en su zona.
 */
export function RadarPromo({ variante, municipio }: { variante: "lateral" | "final"; municipio?: string | null }) {
  const donde = municipio ? `en ${municipio} y en toda España` : "en toda España";
  if (variante === "lateral") {
    return (
      <div className="radar-promo-lateral">
        <p className="ficha-lateral-titulo">¿Buscas proyectos como este?</p>
        <p className="ficha-lateral-texto">El radar reúne miles de proyectos urbanísticos {donde}, con su fase y avisos de lo nuevo.</p>
        <Link href="/radar" className="radar-promo-enlace">Explorar el radar <span aria-hidden="true">→</span></Link>
      </div>
    );
  }
  return (
    <section className="radar-promo-final" aria-labelledby="radar-promo-titulo">
      <div>
        <p className="radar-promo-kicker">Homes Radar</p>
        <h2 id="radar-promo-titulo">Este es uno de los miles de proyectos que seguimos.</h2>
        <p>Descubre qué se mueve {donde}: planes, reparcelaciones, urbanizaciones y licencias, ordenados por fase y con aviso de cada novedad.</p>
      </div>
      <Link href="/radar" className="radar-promo-boton">Descubrir más proyectos <span aria-hidden="true">→</span></Link>
    </section>
  );
}
