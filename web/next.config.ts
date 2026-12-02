import type { NextConfig } from "next";
import { networkInterfaces } from "node:os";

// En desarrollo, permite abrir la web desde el móvil por la IP local (enlaces de los correos de acceso).
const lanHosts = Object.values(networkInterfaces())
  .flat()
  .filter((item) => item && item.family === "IPv4" && !item.internal)
  .map((item) => item!.address);

const nextConfig: NextConfig = {
  allowedDevOrigins: lanHosts,
  outputFileTracingIncludes: {
    "/api/boletin-area/national": ["./data/project-directory.json"],
    "/api/boletin-area/context": ["./data/project-directory.json"],
    "/proyectos": ["./data/project-directory.json"],
    "/proyectos/**/*": ["./data/project-directory.json"],
    "/proyecto/*": ["./data/project-directory.json"],
    "/admin/analitica": ["./data/project-directory.json"],
    "/sitemap.xml": ["./data/project-directory.json"],
  },
  async redirects() {
    return [
      {
        source: "/madrid",
        destination: "/explore",
        permanent: true,
      },
      {
        source: "/sigma/:slug*",
        destination: "/proyecto/:slug*",
        permanent: true,
      },
    ];
  },
  // public/data/* is served from Supabase Storage (lib/web-data.ts); a local
  // copy (build-data / pull-data) must never be bundled into functions.
  outputFileTracingExcludes: {
    "*": ["./public/data/**"],
  },
};

export default nextConfig;
