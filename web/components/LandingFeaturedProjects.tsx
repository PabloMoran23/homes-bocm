import Link from "next/link";
import type { FeaturedProject } from "@/lib/landing-featured-projects";

export function LandingFeaturedProjects({ projects }: { projects: FeaturedProject[] }) {
  return <section className="landing-editorial" aria-labelledby="landing-projects-heading">
    <header className="landing-section-heading">
      <div><p className="landing-eyebrow">Investigado por Homes</p><h2 id="landing-projects-heading">Lo que hay detrás de cada proyecto</h2></div>
      <p>Fase, cifras, promotor y documentación oficial, reunidos y contrastados en una sola ficha.</p>
    </header>
    {projects.length ? <div className="landing-news-grid">
      {projects.map((item, index) => <article key={item.id} className={index === 0 ? "landing-news-lead" : "landing-news-brief"}>
        <div className="landing-news-meta"><span>{item.municipality}</span><span>{item.category}</span></div>
        <h3><Link href={item.href}>{item.name}</Link></h3>
        <p className="landing-news-body">{item.description}</p>
        <footer><Link href={item.href}>Explorar proyecto <span aria-hidden>↗</span></Link></footer>
      </article>)}
    </div> : <p className="py-8 text-slate-600">Consulta las fichas de proyectos para acceder a la documentación disponible.</p>}
    <div className="landing-news-bottom"><span>Cada dato, con su fuente oficial</span><Link href="/radar">Ver todos en el radar ↗</Link></div>
  </section>;
}
