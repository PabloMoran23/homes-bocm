"use client";

import dynamic from "next/dynamic";
import Link from "next/link";
import { trackEvent } from "@/lib/analytics";
import { useEffect, useMemo, useState } from "react";
import { SeguirProyectoForm } from "@/components/seguir-proyecto/SeguirProyecto";
import { FichaEtapas } from "@/components/project-detail/FichaEtapas";
import { FichaLateral } from "@/components/project-detail/FichaLateral";
import { RadarPromo } from "@/components/project-detail/RadarPromo";
import type { FichaEtapa } from "@/lib/load-ficha-etapa";
import { FichaResumenAcceso, useFichaAcceso, useFichaInfo } from "@/components/ficha-acceso/FichaAcceso";
import { DetailBreadcrumbLink } from "@/components/detail/DetailPageShell";
import { SigmaMetricsPanel } from "@/components/detail/SigmaMetricsCards";
import { ResearchProjectHero } from "@/components/project-detail/ResearchProjectHero";
import { NtiDocumentList } from "@/components/project-detail/NtiDocumentList";
import {
  ProyectoInfoTabPanel,
  useFichaBloqueos,
  proyectoInfoTabs,
  type ProyectoInfoTabId,
} from "@/components/project-detail/ProyectoInfoExtraPanel";
import { TramitacionTimeline } from "@/components/project-detail/TramitacionTimeline";
import { SigmaProgramaPanel } from "@/components/sigma/SigmaProgramaPanel";
import { SigmaProjectHero } from "@/components/sigma/SigmaProjectHero";
import { SigmaAtAGlance } from "@/components/sigma/SigmaAtAGlance";
import { SigmaClassificationSummary } from "@/components/sigma/SigmaClassificationSummary";
import { SigmaVisorFichaPanel } from "@/components/sigma/SigmaVisorFichaPanel";
import {
  SigmaInfoPublicaBanner,
  SigmaTechnicalDetails,
  type SigmaResumenFields,
} from "@/components/sigma/SigmaUserResumen";
import { projectPath } from "@/lib/project-display";
import type { SigmaPresentationInput } from "@/lib/sigma-presentation";
import { sigmaPickDisplayHeadline } from "@/lib/sigma-presentation";
import { fetchProyectoMapaFeature, fetchSigmaGeoForExpediente } from "@/lib/load-sigma-geo";
import { sigmaFichaPath, sigmaFichaSlug } from "@/lib/sigma-ficha-path";
import {
  bocmAnunciosTabLabel,
  SIGMA_BOCM_SECTION_INTRO,
  SIGMA_DOCUMENTOS_INTRO,
  SIGMA_DOCUMENTOS_TAB_LABEL,
  SIGMA_TRAMITACION_INTRO,
} from "@/lib/sigma-user-labels";
import type { SigmaClassification } from "@/lib/sigma-classification";
import type { SigmaPrograma, SigmaProgramaExpedienteRef } from "@/lib/sigma-programa";
import { proyectoTituloPublico, type ProyectoInfoExtra } from "@/lib/proyecto-info-extra";
import type { SigmaExpedienteMetric } from "@/lib/sigma-metrics";
import {
  loadSigmaNtiLinkedBundle,
  lookupSigmaNtiGrupo,
  type SigmaNtiLinkedBundle,
} from "@/lib/sigma-nti-linked";
import type { SigmaFicha } from "@/lib/types";
import type { SectorFeatureCollection } from "@/lib/sector-geo";

import { WhenIdle } from "./WhenIdle";

const ResearchTerritoryMap = dynamic(
  () => import("./project-detail/ResearchTerritoryMap").then(m => m.ResearchTerritoryMap),
  { ssr: false, loading: () => <div className="research-map-loading">Cargando mapa del territorio…</div> },
);

const ProjectsMap = dynamic(
  () => import("./ProjectsMap").then((m) => ({ default: m.ProjectsMap })),
  {
    ssr: false,
    loading: () => (
      <div className="flex h-[min(36vh,380px)] items-center justify-center rounded-xl border border-dashed border-slate-200 bg-slate-50 text-sm text-slate-500">
        Cargando mapa…
      </div>
    ),
  },
);

type TabId = "resumen" | ProyectoInfoTabId | "tramitacion" | "documentos" | "bocm";

export function SigmaExpedienteDetailView({
  ficha,
  metric: metricProp,
  programa = null,
  programaRef = null,
  clasificacionByExpediente = {},
  infoExtra: infoExtraProp = null,
  etapa = null,
  hasTerritoryNavigation = false,
}: {
  ficha: SigmaFicha;
  metric?: SigmaExpedienteMetric | null;
  programa?: SigmaPrograma | null;
  programaRef?: SigmaProgramaExpedienteRef | null;
  clasificacionByExpediente?: Record<string, SigmaClassification | null>;
  infoExtra?: ProyectoInfoExtra | null;
  /** Etapa «del plan a la obra» (solo fichas con investigación). */
  etapa?: FichaEtapa | null;
  hasTerritoryNavigation?: boolean;
}) {
  const [ntiBundle, setNtiBundle] = useState<SigmaNtiLinkedBundle | null>(null);
  const infoExtra = useFichaInfo(infoExtraProp);
  const fichaBloqueos = useFichaBloqueos();
  const fichaAcceso = useFichaAcceso();
  // Métricas: las de la página o, con la ficha completa, las que devuelve el servidor.
  const metricVista = fichaAcceso?.metric ?? metricProp ?? null;
  // Documentos oficiales: se listan siempre; se abren con la ficha completa.
  const docsAbiertos = !fichaAcceso || fichaAcceso.nivel === "completa";
  const [tab, setTab] = useState<TabId>(infoExtra ? "datos" : "resumen");
  const [sigmaGeo, setSigmaGeo] = useState<SectorFeatureCollection | null>(null);

  const c = ficha.catalog;
  const tramCount = ficha.tramitacion.length;
  const popular = infoExtra ? proyectoTituloPublico(infoExtra) : null;
  const presentation: SigmaPresentationInput = {
    publicTitle: popular,
    expedienteGrupo: ficha.expedienteGrupo,
    source: c?.source,
    denominacion: popular || c?.EXP_TX_DENOM,
    visorH1: popular || ficha.visorCabecera?.h1,
    visorH2: popular ? null : ficha.visorCabecera?.h2,
    fase: c?.FAS_TX_DENOM,
    figEtiq: c?.FIG_TX_ETIQ,
    tfigAbrev: c?.TFIG_TX_ABREV,
    organo: c?.ORG_TX_DESC,
    metric: metricVista,
    tramitacion: ficha.tramitacion,
    bocmCount: ficha.bocmProyectos.length,
    tieneDocumentos:
      Boolean(ficha.ntiListadoUrl) ||
      (ficha.ntiDocumentosTotal ?? 0) > 0 ||
      (ficha.documentacionUrls?.length ?? 0) > 0,
    visorFicha: ficha.visorFicha,
    resumenContenido: ficha.resumenContenido,
  };
  const { title: breadcrumbTitle } = sigmaPickDisplayHeadline(presentation);
  const ntiLinked = useMemo(
    () => lookupSigmaNtiGrupo(ntiBundle, ficha.expedienteGrupo),
    [ntiBundle, ficha.expedienteGrupo],
  );
  const docTotal = ntiLinked?.stats.total ?? ficha.ntiDocumentosTotal ?? 0;
  const hasBocm = ficha.bocmProyectos.length > 0;
  const lastTram = ficha.tramitacion[ficha.tramitacion.length - 1];
  const visorUrl = ficha.visorUrl || c?.Enlace || null;

  useEffect(() => {
    let cancelled = false;
    loadSigmaNtiLinkedBundle().then((b) => {
      if (!cancelled) setNtiBundle(b);
    });
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    const ac = new AbortController();
    let cancelled = false;
    (async () => {
      const geo =
        (await fetchProyectoMapaFeature(ficha.expedienteGrupo, ac.signal)) ??
        (await fetchSigmaGeoForExpediente(ficha.expedienteGrupo, {
          layerKind: c?.sigma_layer_kind,
          source: c?.source,
          signal: ac.signal,
        }));
      if (!cancelled) setSigmaGeo(geo);
    })();
    return () => {
      cancelled = true;
      ac.abort();
    };
  }, [c?.sigma_layer_kind, c?.source, ficha.expedienteGrupo]);

  const infoTabs = infoExtra ? proyectoInfoTabs(infoExtra, fichaBloqueos) : [];
  const hasInfoCronologia = infoTabs.some((item) => item.id === "cronologia");
  const tabs: { id: TabId; label: string }[] = [
    ...infoTabs,
    ...(!infoExtra ? [{ id: "resumen" as const, label: "Resumen" }] : []),
    ...(tramCount > 0 && !hasInfoCronologia
      ? [{ id: "tramitacion" as const, label: "Cronología" }]
      : []),
    ...(docTotal > 0 || (ficha.documentacionUrls?.length ?? 0) > 0
      ? [{ id: "documentos" as const, label: SIGMA_DOCUMENTOS_TAB_LABEL }]
      : []),
    ...(hasBocm ? [{ id: "bocm" as const, label: bocmAnunciosTabLabel(ficha.bocmProyectos.length) }] : []),
  ];
  const activeTab = tabs.some((t) => t.id === tab) ? tab : tabs[0]?.id ?? "resumen";

  const resumenFields: SigmaResumenFields = {
    expedienteGrupo: ficha.expedienteGrupo,
    denominacion: c?.EXP_TX_DENOM,
    fase: c?.FAS_TX_DENOM,
    figEtiq: c?.FIG_TX_ETIQ,
    tfigAbrev: c?.TFIG_TX_ABREV,
    organo: c?.ORG_TX_DESC,
    aprobacionMs: c?.FEX_DT_APROB,
    infopubIniMs: c?.FEX_DT_INFOPUB_INI,
    infopubFinMs: c?.FEX_DT_INFOPUB_FIN,
    source: c?.source,
    layerKind: c?.sigma_layer_kind,
  };

  return (
    <main className={`mx-auto w-full max-w-6xl flex-1 px-4 py-6 sm:px-6 sm:py-8 ${infoExtra ? "project-research" : "overflow-x-hidden"}`}>
      {!hasTerritoryNavigation ? <nav className="mb-3 flex flex-wrap items-center gap-2 text-sm text-slate-500 sm:mb-6">
        <DetailBreadcrumbLink href="/explore">Mapa</DetailBreadcrumbLink>
        <span className="text-slate-300">/</span>
        <span className="truncate text-slate-700">{breadcrumbTitle}</span>
      </nav> : null}

      {infoExtra ? (
        <ResearchProjectHero
          title={popular || breadcrumbTitle}
          location="Proyecto urbanístico"
          subtitle={c?.FAS_TX_DENOM}
          info={infoExtra}
          map={<WhenIdle delayMs={4000} fallback={<div className="research-map-loading">Cargando mapa del territorio…</div>}><ResearchTerritoryMap geo={sigmaGeo} location="Ámbito del proyecto" /></WhenIdle>}
          actions={visorUrl ? <a href={visorUrl} target="_blank" rel="noopener noreferrer">Consultar Ayuntamiento ↗</a> : null}
        />
      ) : (
      <SigmaProjectHero
        presentation={presentation}
        clasificacion={ficha.clasificacion}
        visorUrl={visorUrl}
        bocmFirstId={hasBocm ? ficha.bocmProyectos[0].id : null}
        bocmCount={ficha.bocmProyectos.length}
      />
      )}

      {popular && ficha.catalog?.EXP_TX_DENOM ? (
        <p className="mt-2 text-xs text-slate-500">Referencia de origen: {ficha.catalog.EXP_TX_DENOM}</p>
      ) : null}

      {!infoExtra && programa ? (
        <div className="mt-6">
          <SigmaProgramaPanel
            programa={programa}
            expedienteActual={ficha.expedienteGrupo}
            refActual={programaRef}
            clasificacionByExpediente={clasificacionByExpediente}
            tramitacionByExpediente={{ [ficha.expedienteGrupo]: ficha.tramitacion }}
            expedientesByGrupo={{
              [ficha.expedienteGrupo]: {
                expediente_grupo: ficha.expedienteGrupo,
                exp_numero_original: ficha.catalog?.EXP_TX_NUMERO ?? null,
                fecha_aprob: ficha.catalog?.FEX_DT_APROB ?? null,
                denominacion: ficha.catalog?.EXP_TX_DENOM ?? null,
              },
            }}
          />
        </div>
      ) : null}

      {infoExtra ? <FichaEtapas etapa={etapa} /> : <>
        <div className="mt-7"><FichaResumenAcceso /></div>
        <div className="my-7"><SeguirProyectoForm position="cabecera" /></div>
      </>}

      <div className={infoExtra ? "ficha-layout" : "mt-8 grid w-full min-w-0 gap-8 lg:grid-cols-[minmax(0,1fr)_minmax(0,2fr)]"}>
        {infoExtra ? <FichaLateral etapa={etapa} municipio="Madrid" /> : (
        <aside className="min-w-0 space-y-5 lg:sticky lg:top-6 lg:self-start">
          {sigmaGeo ? (
            <div className="overflow-hidden rounded-xl border border-[var(--portal-paper-deep)] bg-[var(--portal-paper)] shadow-sm">
              <p className="border-b border-[var(--portal-paper-deep)] bg-[var(--portal-accent-soft)]/70 px-3 py-2 text-xs font-semibold text-[var(--portal-accent)]">
                Ámbito del proyecto
              </p>
              <WhenIdle
                delayMs={4000}
                fallback={<div className="flex min-h-[220px] h-[min(32vh,320px)] items-center justify-center text-sm text-slate-500">Cargando mapa…</div>}
              >
                <ProjectsMap
                  points={[]}
                  sectorGeoJson={sigmaGeo}
                  variant="detail"
                  heightClassName="min-h-[220px] h-[min(32vh,320px)]"
                  sectorCountLabel="ámbito"
                  hoverPopup={false}
                />
              </WhenIdle>
              <p className="border-t border-slate-100 px-3 py-2 text-[11px] text-slate-500">
                Polígono aproximado del planeamiento urbanístico.
              </p>
            </div>
          ) : (
            <div className="flex min-h-[220px] items-center justify-center rounded-xl border border-dashed border-slate-200 bg-slate-50 text-sm text-slate-500">
              Sin geometría en mapa
            </div>
          )}

          {ficha.clasificacion ? (
            <div className="rounded-xl border border-[var(--portal-paper-deep)] bg-[var(--portal-paper)] p-4 shadow-sm">
              <SigmaClassificationSummary value={ficha.clasificacion} compact />
            </div>
          ) : null}

          <SigmaMetricsPanel metric={metricVista} compact />

          <Link
            href={`/explore?sigma=${encodeURIComponent(sigmaFichaSlug(ficha.expedienteGrupo))}`}
            className="block rounded-xl border border-slate-200 bg-slate-50 px-4 py-3 text-center text-sm font-semibold text-[var(--portal-accent)] hover:bg-slate-100"
          >
            Ver en el mapa
          </Link>
        </aside>
        )}

        <div className="min-w-0">
          {infoExtra ? (
            <nav className="research-section-nav" aria-label="Secciones de la investigación" id="investigacion">
              {tabs.map((item) => <a key={item.id} href={`#seccion-${item.id}`}>{item.label}</a>)}
            </nav>
          ) : (
          <div
            className="mb-4 flex gap-1 overflow-x-auto rounded-xl border border-slate-200 bg-slate-100/80 p-1"
            role="tablist"
          >
            {tabs.map((t) => (
              <button
                key={t.id}
                type="button"
                role="tab"
                aria-selected={activeTab === t.id}
                onClick={() => { setTab(t.id); trackEvent("ficha_pestana", { tab: t.id }); }}
                className={`shrink-0 rounded-lg px-4 py-2 text-sm font-medium transition ${
                  activeTab === t.id
                    ? "bg-[var(--portal-paper)] text-[var(--portal-ink)] shadow-sm"
                    : "text-slate-600 hover:text-slate-900"
                }`}
              >
                {t.label}
              </button>
            ))}
          </div>
          )}

          {(infoExtra ? tabs : [{ id: activeTab, label: "" }]).map((section, sectionIndex) => {
            const activeTab = section.id;
            return (
              <section key={section.id} id={infoExtra ? `seccion-${section.id}` : undefined} aria-label={infoExtra ? section.label : undefined} className={infoExtra ? "research-section" : "rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-6"}>
                {infoExtra ? <p className="research-section-kicker">{String(sectionIndex + 1).padStart(2, "0")} / {section.label}</p> : null}

            {infoExtra && (activeTab === "relato" || activeTab === "datos" || activeTab === "cronologia" || activeTab === "prensa") ? (
              <div className="space-y-8">
                <ProyectoInfoTabPanel
                  info={infoExtra}
                  tab={activeTab}
                  tramitacion={activeTab === "cronologia" ? ficha.tramitacion : null}
                />
                {activeTab === "datos" && programa && docsAbiertos ? (
                  <SigmaProgramaPanel
                    programa={programa}
                    expedienteActual={ficha.expedienteGrupo}
                    refActual={programaRef}
                    clasificacionByExpediente={clasificacionByExpediente}
                    tramitacionByExpediente={{ [ficha.expedienteGrupo]: ficha.tramitacion }}
                    expedientesByGrupo={{
                      [ficha.expedienteGrupo]: {
                        expediente_grupo: ficha.expedienteGrupo,
                        exp_numero_original: ficha.catalog?.EXP_TX_NUMERO ?? null,
                        fecha_aprob: ficha.catalog?.FEX_DT_APROB ?? null,
                        denominacion: ficha.catalog?.EXP_TX_DENOM ?? null,
                      },
                    }}
                  />
                ) : null}
                {activeTab === "datos" ? (
                  <details className="rounded-xl border border-slate-200 bg-slate-50 px-4 py-3">
                    <summary className="cursor-pointer text-sm font-semibold text-slate-800">
                      Ficha del ayuntamiento
                    </summary>
                    <div className="mt-4 space-y-6">
                      <SigmaAtAGlance
                        presentation={presentation}
                        resumenContenido={ficha.resumenContenido}
                        visorFicha={ficha.visorFicha}
                        metric={metricVista}
                        lastTramDate={lastTram?.fecha}
                      />
                      {ficha.visorFicha ? (
                        <SigmaVisorFichaPanel ficha={ficha.visorFicha} compact hideResumen />
                      ) : null}
                      <SigmaInfoPublicaBanner fields={resumenFields} />
                      <SigmaTechnicalDetails
                        fields={resumenFields}
                        visorFicha={ficha.visorFicha}
                        clasificacion={ficha.clasificacion}
                      />
                    </div>
                  </details>
                ) : null}
              </div>
            ) : null}

            {activeTab === "resumen" && (
              <div className="space-y-6">
                <SigmaAtAGlance
                  presentation={presentation}
                  resumenContenido={ficha.resumenContenido}
                  visorFicha={ficha.visorFicha}
                  metric={metricVista}
                  lastTramDate={lastTram?.fecha}
                />
                {ficha.visorFicha ? (
                  <SigmaVisorFichaPanel ficha={ficha.visorFicha} compact hideResumen />
                ) : null}
                <SigmaInfoPublicaBanner fields={resumenFields} />
                <SigmaTechnicalDetails
                  fields={resumenFields}
                  visorFicha={ficha.visorFicha}
                  clasificacion={ficha.clasificacion}
                />
              </div>
            )}

            {activeTab === "tramitacion" && tramCount > 0 && (
              <div>
                <h2 className="text-lg font-semibold text-slate-900">Cronología de tramitación</h2>
                <p className="mt-1 mb-4 text-sm text-slate-600">{SIGMA_TRAMITACION_INTRO}</p>
                <TramitacionTimeline rows={ficha.tramitacion} />
              </div>
            )}

            {activeTab === "documentos" && (
              <div>
                <h2 className="text-lg font-semibold text-slate-900">Documentos oficiales</h2>
                <p className="mt-1 mb-4 text-sm text-slate-600">{SIGMA_DOCUMENTOS_INTRO}</p>
                {/* En la ficha con investigación, seguir ya está en la columna lateral. */}
                {infoExtra ? null : <div className="mb-4"><SeguirProyectoForm position="documentos" /></div>}
                <NtiDocumentList
                  linked={ntiLinked}
                  muestra={ficha.ntiDocumentosMuestra}
                  totalVisor={ficha.ntiDocumentosTotal}
                  listadoUrl={ficha.ntiListadoUrl}
                  abierto={docsAbiertos}
                />
              </div>
            )}

            {activeTab === "bocm" && hasBocm && (
              <div>
                <h2 className="text-lg font-semibold text-slate-900">Anuncios en el Boletín</h2>
                <p className="mt-1 mb-4 text-sm text-slate-600">{SIGMA_BOCM_SECTION_INTRO}</p>
                <ul className="grid gap-3 sm:grid-cols-2">
                  {ficha.bocmProyectos.map((b) => (
                    <li key={b.id} className="rounded-xl border border-slate-100 bg-slate-50/50 p-4">
                      <Link
                        href={projectPath(b.id)}
                        className="font-semibold text-[var(--portal-accent)] hover:underline"
                      >
                        {b.title?.slice(0, 100) || b.id}
                      </Link>
                      <p className="mt-1 text-xs text-slate-500">
                        Boletín {b.bocmDate}
                        {b.artNum ? ` · art. ${b.artNum}` : ""}
                      </p>
                    </li>
                  ))}
                </ul>
              </div>
            )}
              </section>
            );
          })}
        </div>
      </div>
      {infoExtra ? <RadarPromo variante="final" municipio="Madrid" /> : null}

      <p className="mt-8 text-center text-xs text-slate-400">
        Fuente: registro municipal ·{" "}
        <Link href={sigmaFichaPath(ficha.expedienteGrupo)} className="hover:text-slate-600">
          enlace permanente
        </Link>
      </p>
    </main>
  );
}
