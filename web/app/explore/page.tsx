import type { Metadata } from "next";
import { Suspense } from "react";
import { ExploreMadridApp } from "@/components/ExploreMadridApp";
import { JsonLd } from "@/components/seo/JsonLd";
import { ExplorePageSeoPanel } from "@/components/seo/ExplorePageSeo";
import { faqPageJsonLd } from "@/lib/json-ld";
import { EXPLORE_FAQ } from "@/lib/seo-faq-content";
import { withCanonical } from "@/lib/seo";

export const metadata: Metadata = withCanonical("/explore", {
  title: "Mapa de urbanismo: proyectos, planes y licencias",
  description:
    "Entérate el primero de lo que se mueve a tu alrededor: proyectos urbanísticos, planeamiento y licencias de obra en el mapa, con su fase y su fuente oficial.",
});

export default function ExplorePage() {
  return (
    <div className="relative isolate z-0 h-[calc(100dvh-3.5rem)] shrink-0 overflow-hidden">
      <JsonLd data={faqPageJsonLd("/explore", EXPLORE_FAQ)} />
      <Suspense
        fallback={
          <div className="flex h-full items-center justify-center bg-slate-100 text-sm text-slate-500">
            Cargando mapa…
          </div>
        }
      >
        <ExploreMadridApp />
      </Suspense>
      <ExplorePageSeoPanel />
    </div>
  );
}
