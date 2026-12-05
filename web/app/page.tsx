import type { Metadata } from "next";
import Link from "next/link";
import Image from "next/image";
import { Suspense } from "react";
import { LandingMunicipioSearch } from "@/components/LandingMunicipioSearch";
import { LandingFeaturedProjects } from "@/components/LandingFeaturedProjects";
import { LandingTuZonaSection } from "@/components/LandingTuZonaSection";
import { loadLandingFeaturedProjects } from "@/lib/landing-featured-projects";

// Prerender at build, then refresh. A database outage falls back to the
// checked-in dashboard snapshot instead of failing static generation.
export const revalidate = 300;

// Solo `alternates`: `withCanonical` también fijaría `openGraph`, y en Next el
// `openGraph` de la página reemplaza entero al del layout (título, descripción…).
// metadataBase (layout) resuelve "/" a https://homes-urbanismo.es/.
export const metadata: Metadata = {
  alternates: { canonical: "/" },
};

export default function Home() {
  return (
    <main className="flex-1">
      <section className="landing-search-hero">
        <div className="landing-search-map" aria-hidden="true" inert>
          <Image
            src="/maps/landing-madrid.webp"
            alt=""
            fill
            unoptimized
            loading="eager"
            fetchPriority="high"
            className="landing-map-image"
          />
        </div>
        <div className="landing-search-wash" aria-hidden="true" />
        <div className="landing-search-content">
          <p className="mb-5 text-xs font-medium uppercase tracking-[.22em] text-[var(--portal-accent)]">Radar urbanístico de España</p>
          <h1>Entérate el primero<br />de lo que se mueve en España.</h1>
          <p className="landing-hero-description">Planes, suelos, licencias, subastas y obras, con la información más completa: fase, cifras, promotor y fuente oficial de cada proyecto.<br className="hidden sm:block" /> Y te avisamos en cuanto hay algo nuevo en tu zona.</p>
          <LandingMunicipioSearch />
          <p className="mt-8 flex flex-wrap items-center justify-center gap-x-5 gap-y-2 text-xs font-medium">
            <Link href="/radar" className="text-[var(--portal-accent)] underline underline-offset-4">Explorar el radar</Link>
            <Link href="/planes" className="text-[var(--portal-accent)] underline underline-offset-4">Ver planes</Link>
          </p>
        </div>
        <div className="landing-map-credit">© OpenStreetMap · © OpenMapTiles</div>
        <div className="landing-search-caption"><span>Proyectos · Planeamiento · Licencias</span><span>Lo que se está moviendo ↓</span></div>
      </section>

      <Suspense fallback={null}>
        <HomeFeatured />
      </Suspense>

      <LandingTuZonaSection />

      <section className="landing-business" aria-labelledby="landing-business-heading">
        <header className="landing-section-heading"><div><p className="landing-eyebrow">Homes para profesionales</p><h2 id="landing-business-heading">Llega antes<br />que tu competencia.</h2></div><p>La información urbanística más completa, para quien vive de anticiparse.</p></header>
        <div className="landing-business-grid">
          {[
            { number: "01", name: "Inversión y suelo", text: "Detecta suelos y ámbitos en cuanto empiezan a tramitarse y sigue cada paso, del plan a la obra.", action: "Explorar el radar", href: "/radar", tags: "Suelo / Planeamiento" },
            { number: "02", name: "Promoción y construcción", text: "Entérate de quién promueve, cuántas viviendas y en qué fase está cada proyecto, cuando aún estás a tiempo de ofrecer tus servicios.", action: "Ver proyectos", href: "/proyectos", tags: "Proyectos / Promotores" },
            { number: "03", name: "Consultoría y arquitectura", text: "Prepara estudios de entorno con expedientes, cifras y fuentes oficiales, y recibe aviso de cada cambio.", action: "Buscar por dirección", href: "/radar?modo=direccion", tags: "Entorno / Documentación" },
          ].map(item => <article key={item.number}><span className="landing-business-number">{item.number}</span><p className="landing-business-tags">{item.tags}</p><h3>{item.name}</h3><p>{item.text}</p><Link href={item.href}>{item.action} ↗</Link></article>)}
        </div>
        <div className="landing-business-contact"><div><h3>¿Tu equipo cubre un territorio amplio?</h3><p>Cuéntanos en qué zonas trabajáis y os preparamos el acceso para todo el equipo.</p></div><a href="mailto:info@homes-urbanismo.es">Hablemos ↗</a></div>
      </section>

    </main>
  );
}

async function HomeFeatured() {
  const featuredProjects = await loadLandingFeaturedProjects();
  return <LandingFeaturedProjects projects={featuredProjects} />;
}
