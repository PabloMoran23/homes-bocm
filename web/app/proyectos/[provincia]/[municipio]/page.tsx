import Link from "next/link";
import { DirectoryMap } from "@/components/directory/DirectoryMap";
import styles from "@/components/directory/Directory.module.css";
import { notFound, permanentRedirect } from "next/navigation";
import {
  DirectoryBreadcrumbs,
  DirectoryFeaturedProjects,
  DirectoryPagination,
  DirectoryProjectCards,
} from "@/components/directory/DirectoryNavigation";
import {
  DIRECTORY_PAGE_SIZE,
  directoryPagePath,
  getDirectoryMunicipality,
  getProjectDirectory,
  municipalityPath,
  municipalityProjects,
  parseDirectoryPage,
  provincePath,
} from "@/lib/project-directory";
import { withCanonical } from "@/lib/seo";

type Props = {
  params: Promise<{ provincia: string; municipio: string }>;
  searchParams: Promise<{ pagina?: string | string[] }>;
};

async function pageData({ params, searchParams }: Props) {
  const { provincia, municipio } = await params;
  const municipality = getDirectoryMunicipality(provincia, municipio);
  if (!municipality) notFound();
  const projects = municipalityProjects(municipality);
  const { pagina } = await searchParams;
  const page = parseDirectoryPage(pagina, projects.length);
  if (page === null) notFound();
  if (pagina === "1") permanentRedirect(municipalityPath(municipality));
  const province = getProjectDirectory().provinces.find(
    (p) => p.slug === provincia,
  )!;
  return { municipality, province, projects, page };
}

export async function generateMetadata(props: Props) {
  const { municipality, page } = await pageData(props);
  return withCanonical(directoryPagePath(municipality, page), {
    title: `Proyectos urbanísticos en ${municipality.name}${page > 1 ? ` · Página ${page}` : ""}`,
    description: `Proyectos urbanísticos en ${municipality.name}: planes, actuaciones y licencias con su fase y su fuente oficial. Entérate el primero de cada novedad.${page > 1 ? ` Página ${page}.` : ""}`,
  });
}

export default async function MunicipalityPage(props: Props) {
  const { municipality, province, projects, page } = await pageData(props);
  const start = (page - 1) * DIRECTORY_PAGE_SIZE;
  const visible = projects.slice(start, start + DIRECTORY_PAGE_SIZE);
  const featured =
    page === 1 ? visible.filter((p) => p.researched).slice(0, 2) : [];
  const list = visible.filter((p) => !featured.includes(p));
  return (
    <div className={styles.shell}>
      <DirectoryBreadcrumbs
        crumbs={[
          { name: "Inicio", path: "/" },
          { name: "Proyectos", path: "/proyectos" },
          { name: province.name, path: provincePath(province.slug) },
          { name: municipality.name },
        ]}
      />
      <section className={styles.hero}>
        <div className={`${styles.heroCopy} ${styles.heroCopyWide}`}>
          <span className={styles.eyebrow}>{province.name} · Municipio</span>
          <h1>{municipality.name}</h1>
          <p>
            Todo lo que se mueve en el urbanismo de {municipality.name}:
            proyectos, planes y licencias con su fase y su fuente oficial.
            Entérate el primero de cada novedad.
          </p>
          <Link className={styles.heroAction} href="#actuaciones">
            Ver qué se está moviendo <span>↓</span>
          </Link>
        </div>
        <DirectoryMap
          local
          points={[{ name: municipality.name, center: municipality.center }]}
          label="Referencia del municipio · No ubica actuaciones"
        />
      </section>
      <div id="actuaciones">
        <DirectoryFeaturedProjects projects={featured} />
        {list.length > 0 && (
          <section className={styles.catalogue}>
            <div>
              <div className={styles.sectionHeading}>
                <div>
                  <span className={styles.eyebrow}>
                    Planeamiento y desarrollo
                  </span>
                  <h2>Planes y actuaciones</h2>
                </div>
              </div>
              <DirectoryProjectCards projects={list} headingLevel={3} />
            </div>
            <aside className={styles.catalogueAside}>
              <span className={styles.eyebrow}>Entérate el primero</span>
              <h3>Lo nuevo en {municipality.name}</h3>
              <p>
                El radar te avisa en cuanto aparece un proyecto nuevo o cambia de
                fase uno existente en {municipality.name}.
              </p>
              <div className={styles.asideNote}>
                Las fichas investigadas por Homes reúnen fase, cifras, promotor y
                documentos oficiales de cada actuación.
              </div>
              <Link href="/radar">
                Abrir el radar <span>↗</span>
              </Link>
              <Link href={provincePath(province.slug)}>
                Explora {province.name} <span>↗</span>
              </Link>
              <Link href="/proyectos">
                Volver al atlas <span>↗</span>
              </Link>
            </aside>
          </section>
        )}
        <DirectoryPagination
          municipality={municipality}
          total={projects.length}
          page={page}
        />
      </div>
    </div>
  );
}
