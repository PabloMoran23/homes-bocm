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
import { FichaCandado, FichaResumenAcceso, useFichaAcceso, useFichaInfo, ValorOculto } from "@/components/ficha-acceso/FichaAcceso";
import { ResearchProjectHero } from "@/components/project-detail/ResearchProjectHero";
import { NtiDocumentList } from "@/components/project-detail/NtiDocumentList";
import {
  ProyectoInfoTabPanel,
  useFichaBloqueos,
  proyectoInfoTabs,
  type ProyectoInfoTabId,
} from "@/components/project-detail/ProyectoInfoExtraPanel";
import { RelatedBoletines } from "@/components/project-detail/RelatedBoletines";
import { TramitacionTimeline } from "@/components/project-detail/TramitacionTimeline";
import { SigmaProgramaPanel } from "@/components/sigma/SigmaProgramaPanel";
import { SigmaUserResumen } from "@/components/sigma/SigmaUserResumen";
import { fetchProyectoMapaFeature } from "@/lib/load-sigma-geo";
import { filterSectorGeoJsonForProjects } from "@/lib/filter-sector-geo";
import {
  hasValue,
  projectHeadline,
  relevanciaBadgeClass,
  relevanciaLabel,
} from "@/lib/project-display";
import {
  SIGMA_AYTO_INTRO,
  SIGMA_AYTO_TAB_LABEL,
  SIGMA_DOCUMENTOS_INTRO,
  SIGMA_DOCUMENTOS_TAB_LABEL,
  SIGMA_TRAMITACION_EMPTY,
  SIGMA_TRAMITACION_INTRO,
} from "@/lib/sigma-user-labels";
import { sigmaFichaPath } from "@/lib/sigma-ficha-path";
import type { SigmaClassification } from "@/lib/sigma-classification";
import type { SigmaPrograma, SigmaProgramaExpedienteRef } from "@/lib/sigma-programa";
import {
  loadSigmaNtiLinkedBundle,
  lookupSigmaNtiGrupo,
  type SigmaNtiLinkedBundle,
} from "@/lib/sigma-nti-linked";
import { proyectoTituloPublico, type ProyectoInfoExtra } from "@/lib/proyecto-info-extra";
import type { SectorFeatureCollection } from "@/lib/sector-geo";
import type { Project } from "@/lib/types";
import type { MapPoint } from "./ProjectsMap";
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

type TabId = "resumen" | ProyectoInfoTabId | "ayto" | "documentos" | "boletin" | "relacionados";

const TABS: { id: TabId; label: string; show: (p: Project) => boolean }[] = [
  { id: "resumen", label: "Resumen", show: () => true },
  { id: "ayto", label: SIGMA_AYTO_TAB_LABEL, show: (p) => Boolean(p.sigmaExpediente) },
  {
    id: "documentos",
    label: SIGMA_DOCUMENTOS_TAB_LABEL,
    show: (p) =>
      Boolean(
        p.sigmaVisorNtiDocumentosTotal ||
          (p.sigmaVisorNtiDocumentosMuestra?.length ?? 0) > 0 ||
          (p.sigmaVisorDocumentacionUrls?.length ?? 0) > 0,
      ),
  },
  { id: "boletin", label: "Datos BOCM", show: (p) => Boolean(p.bocmDate || p.pdfUrl) },
  {
    id: "relacionados",
    label: "Relacionados",
    show: (p) => (p.sigmaBoletinMismaExpediente?.length ?? 0) > 0,
  },
];

function DetailRow({
  label,
  value,
  mono,
}: {
  label: string;
  value: React.ReactNode;
  mono?: boolean;
}) {
  if (value == null || value === "" || value === "—") return null;
  return (
    <div className="grid gap-0.5 border-b border-slate-100 py-3 last:border-0 sm:grid-cols-[minmax(0,10rem)_1fr] sm:gap-4">
      <dt className="text-xs font-medium uppercase tracking-wide text-slate-500">{label}</dt>
      <dd className={`text-sm text-slate-900 ${mono ? "break-all font-mono text-xs" : ""}`}>
        {value}
      </dd>
    </div>
  );
}

function KpiCard({
  label,
  value,
  sub,
  tone = "neutral",
}: {
  label: string;
  value: string;
  sub?: string;
  tone?: "neutral" | "teal" | "sky" | "amber";
}) {
  const tones = {
    neutral: "bg-white ring-slate-200",
    teal: "bg-[var(--portal-accent-soft)]/80 ring-[var(--portal-accent)]/25",
    sky: "bg-[#e4ecec]/80 ring-[#1f4f53]/20",
    amber: "bg-[#f4e8d2]/80 ring-[#d4923a]/35",
  };
  return (
    <div className={`rounded-xl p-4 ring-1 ${tones[tone]}`}>
      <p className="text-[10px] font-semibold uppercase tracking-wide text-slate-500">{label}</p>
      <p className="mt-1 text-lg font-bold leading-tight text-slate-900">{value}</p>
      {sub ? <p className="mt-0.5 text-xs text-slate-500">{sub}</p> : null}
    </div>
  );
}

export function ProjectDetailView({
  project: p,
  programa = null,
  programaRef = null,
  clasificacionByExpediente = {},
  infoExtra: infoExtraProp = null,
  etapa = null,
  hasTerritoryNavigation = false,
}: {
  project: Project;
  programa?: SigmaPrograma | null;
  programaRef?: SigmaProgramaExpedienteRef | null;
  clasificacionByExpediente?: Record<string, SigmaClassification | null>;
  infoExtra?: ProyectoInfoExtra | null;
  /** Etapa «del plan a la obra» (solo fichas con investigación). */
  etapa?: FichaEtapa | null;
  hasTerritoryNavigation?: boolean;
}) {
  const [sectorGeoJson, setSectorGeoJson] = useState<SectorFeatureCollection | null>(null);
  const [proyectoGeo, setProyectoGeo] = useState<SectorFeatureCollection | null>(null);
  const [ntiBundle, setNtiBundle] = useState<SigmaNtiLinkedBundle | null>(null);
  const infoExtra = useFichaInfo(infoExtraProp);
  const fichaBloqueos = useFichaBloqueos();
  const fichaAcceso = useFichaAcceso();
  // Sin proveedor (vistas internas), la ficha se ve con los campos que trae.
  const camposPago = fichaAcceso ? fichaAcceso.campos ?? { promotor: null, numViviendas: null, supTotalM2: null }
    : { promotor: p.promotor, numViviendas: p.numViviendas, supTotalM2: p.supTotalM2 };
  const camposOcultos = fichaAcceso?.camposBloqueados ?? [];
  // Documentos oficiales: se listan siempre; se abren con la ficha completa.
  const docsAbiertos = !fichaAcceso || fichaAcceso.nivel === "completa";
  const [tab, setTab] = useState<TabId>(infoExtra ? "datos" : "resumen");

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const res = await fetch("/data/sector-geometries.geojson");
        if (!res.ok) return;
        const fc = (await res.json()) as SectorFeatureCollection;
        if (!cancelled) setSectorGeoJson(fc);
      } catch {
        /* ignore */
      }
    })();
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    const id = p.sigmaExpediente || p.id;
    if (!id) return;
    const ac = new AbortController();
    fetchProyectoMapaFeature(String(id), ac.signal)
      .then((geo) => {
        if (!ac.signal.aborted && geo) setProyectoGeo(geo);
      })
      .catch(() => {});
    return () => ac.abort();
  }, [p.id, p.sigmaExpediente]);

  useEffect(() => {
    if (!p.sigmaExpediente) return;
    let cancelled = false;
    loadSigmaNtiLinkedBundle().then((b) => {
      if (!cancelled) setNtiBundle(b);
    });
    return () => {
      cancelled = true;
    };
  }, [p.sigmaExpediente]);

  const ntiLinked = useMemo(
    () => lookupSigmaNtiGrupo(ntiBundle, p.sigmaExpediente),
    [ntiBundle, p.sigmaExpediente],
  );

  const sectorGeo = useMemo(() => {
    if (proyectoGeo?.features?.length) return proyectoGeo;
    return filterSectorGeoJsonForProjects(sectorGeoJson, [p]);
  }, [proyectoGeo, sectorGeoJson, p]);

  const mapPoints: MapPoint[] = useMemo(() => {
    if (sectorGeo?.features?.length) return [];
    if (p.lat == null || p.lng == null) return [];
    return [
      {
        municipio: p.municipio || p.territorioLabel,
        count: 1,
        lat: p.lat,
        lng: p.lng,
      },
    ];
  }, [p, sectorGeo]);

  const categorias = useMemo(() => {
    if (!hasValue(p.categoriasTematicas)) return [];
    return p.categoriasTematicas.split(";").map((c) => c.trim()).filter(Boolean);
  }, [p.categoriasTematicas]);

  const headline = projectHeadline(p);
  const researchedTitle = proyectoTituloPublico(infoExtra);
  const visorH1 = p.sigmaVisorCabecera?.h1;
  const visorH2 = p.sigmaVisorCabecera?.h2;
  const tramCount = p.sigmaVisorTramitacion?.length ?? 0;
  const docTotal = ntiLinked?.stats.total ?? p.sigmaVisorNtiDocumentosTotal ?? 0;
  const docLocal = ntiLinked?.stats.downloaded ?? 0;

  const infoTabs = infoExtra ? proyectoInfoTabs(infoExtra, fichaBloqueos) : [];
  const hasInfoCronologia = infoTabs.some((item) => item.id === "cronologia");
  const visibleTabs = [
    ...infoTabs,
    ...TABS.filter((item) => item.show(p)).filter((item) => {
      if (!infoExtra) return true;
      if (item.id === "resumen") return false;
      if (item.id === "ayto" && hasInfoCronologia) return false;
      return true;
    }),
  ];
  const activeTab = visibleTabs.some((t) => t.id === tab) ? tab : visibleTabs[0]?.id ?? "resumen";

  const bocmVsSigma =
    hasValue(p.estadoTramitacion) && hasValue(p.sigmaFase)
      ? { bocm: p.estadoTramitacion, sigma: p.sigmaFase }
      : null;

  return (
    <main className={`mx-auto w-full max-w-6xl flex-1 px-4 py-6 sm:px-6 sm:py-8 ${infoExtra ? "project-research" : "overflow-x-hidden"}`}>
      {!hasTerritoryNavigation ? <nav className="mb-3 flex flex-wrap items-center gap-2 text-sm text-slate-500 sm:mb-6">
        <Link href="/explore" className="font-medium text-[var(--portal-accent)] hover:underline">
          ← Mapa
        </Link>
        {p.sigmaExpediente ? (
          <>
            <span className="text-slate-300">/</span>
            <Link
              href={sigmaFichaPath(String(p.sigmaExpediente))}
              className="hover:text-slate-800 hover:underline"
            >
              Proyecto urbanístico
            </Link>
          </>
        ) : null}
      </nav> : null}

      {infoExtra ? (
        <ResearchProjectHero
          title={researchedTitle || visorH1 || headline}
          location={p.municipio || p.territorioLabel}
          subtitle={headline.split(/\s[—–]\s/)[1] || Array.from(new Set([hasValue(p.sigmaFase) ? p.sigmaFase : null, hasValue(p.tipoInstrumento) ? p.tipoInstrumento : null].filter(Boolean))).join(" · ")}
          info={infoExtra}
          map={<WhenIdle delayMs={4000} fallback={<div className="research-map-loading">Cargando mapa del territorio…</div>}><ResearchTerritoryMap geo={sectorGeo} points={mapPoints} location={p.municipio || p.territorioLabel} /></WhenIdle>}
          actions={<>
            {p.pdfUrl ? <a href={p.pdfUrl} target="_blank" rel="noopener noreferrer">Documento BOCM ↗</a> : null}
            {p.sigmaVisorUrl ? <a href={p.sigmaVisorUrl} target="_blank" rel="noopener noreferrer">Consultar Ayuntamiento ↗</a> : null}
          </>}
        />
      ) : (
      <header className="portal-hero-bg mb-8 overflow-hidden rounded-2xl border border-slate-200/80 shadow-sm">
        <div className="p-6 sm:p-8">
          <div className="flex flex-wrap gap-2">
            <span className="rounded-full bg-[var(--portal-paper)]/90 px-3 py-0.5 text-xs font-semibold text-[var(--portal-accent)] ring-1 ring-[var(--portal-accent)]/20">
              {hasValue(p.municipio) ? p.municipio : p.territorioLabel}
            </span>
            <span
              className={`rounded-full px-3 py-0.5 text-xs font-semibold ring-1 ${relevanciaBadgeClass(p.esRelevante)}`}
            >
              {relevanciaLabel(p.esRelevante)}
            </span>
            {p.sigmaEnIp ? (
              <span className="rounded-full bg-sky-100 px-3 py-0.5 text-xs font-semibold text-sky-900 ring-1 ring-sky-200">
                Información pública
              </span>
            ) : null}
            {hasValue(p.estadoTramitacion) ? (
              <span className="rounded-full bg-[#f4e8d2] px-3 py-0.5 text-xs font-semibold text-slate-900 ring-1 ring-[#d4923a]/35">
                {p.estadoTramitacion}
              </span>
            ) : hasValue(p.sigmaFase) ? (
              <span className="rounded-full bg-[#e4ecec] px-3 py-0.5 text-xs font-semibold text-slate-900 ring-1 ring-[#1f4f53]/20">
                {p.sigmaFase}
              </span>
            ) : null}
            {hasValue(p.tipoInstrumento) ? (
              <span className="rounded-full bg-white/80 px-3 py-0.5 text-xs font-medium text-slate-700 ring-1 ring-slate-200">
                {p.tipoInstrumento}
              </span>
            ) : null}
          </div>

          <div className="mt-4 flex flex-col gap-4 lg:flex-row lg:items-start">
            <div className="min-w-0 flex-1">
          <h1 className="text-2xl font-bold tracking-tight text-slate-900 sm:text-3xl">
            {researchedTitle || visorH1 || headline}
          </h1>
          {infoExtra ? (
            <p className="mt-2 text-sm text-slate-600">
              {[hasValue(p.sigmaFase) ? p.sigmaFase : null, p.sigmaExpediente ? `Expediente ${p.sigmaExpediente}` : null]
                .filter(Boolean)
                .join(" · ")}
            </p>
          ) : visorH2 ? (
            <p className="mt-1 text-base text-slate-600">{visorH2}</p>
          ) : hasValue(p.municipio) || hasValue(p.nombreSector) ? (
            <p className="mt-2 text-base text-slate-600">
              {[p.municipio, p.nombreSector].filter(hasValue).join(" · ")}
            </p>
          ) : null}

          {researchedTitle && researchedTitle !== headline ? (
            <p className="mt-2 text-xs text-slate-500">Referencia de origen: {headline}</p>
          ) : null}
            </div>
          </div>
          {!infoExtra && p.sigmaExpediente ? (
            <p className="mt-3 font-mono text-sm font-medium text-[var(--portal-accent)]">
              Expediente {p.sigmaExpediente}
            </p>
          ) : null}

          <div className="mt-5 flex flex-wrap gap-2">
            {p.pdfUrl ? (
              <a
                href={p.pdfUrl}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center rounded-lg bg-[var(--portal-accent)] px-4 py-2.5 text-sm font-semibold text-white shadow-sm hover:bg-[var(--portal-accent-hover)]"
              >
                PDF BOCM
              </a>
            ) : null}
            {p.sigmaExpediente && !infoExtra ? (
              <Link
                href={sigmaFichaPath(p.sigmaExpediente)}
                className="inline-flex items-center rounded-lg border border-sky-300 bg-white/90 px-4 py-2.5 text-sm font-semibold text-sky-950 hover:bg-sky-50"
              >
                Ficha del proyecto
              </Link>
            ) : null}
            {hasValue(p.sigmaVisorUrl) ? (
              <a
                href={p.sigmaVisorUrl!}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center rounded-lg border border-[var(--portal-paper-deep)] bg-[var(--portal-paper)]/90 px-4 py-2.5 text-sm font-semibold text-[var(--portal-ink)] hover:bg-[var(--portal-paper-deep)]"
              >
                Ayuntamiento
              </a>
            ) : null}
            {p.sigmaEnlace && p.sigmaEnlace !== p.sigmaVisorUrl && !infoExtra ? (
              <a
                href={p.sigmaEnlace}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center rounded-lg border border-sky-200 bg-white/90 px-4 py-2.5 text-sm font-semibold text-sky-900 hover:bg-sky-50"
              >
                Mapa del Ayuntamiento (GIS)
              </a>
            ) : null}
          </div>
        </div>

        {!infoExtra && programa && p.sigmaExpediente ? (
          <div className="mt-6 border-t border-slate-200/80 pt-6">
            <SigmaProgramaPanel
              programa={programa}
              expedienteActual={p.sigmaExpediente}
              refActual={programaRef}
              clasificacionByExpediente={clasificacionByExpediente}
              tramitacionByExpediente={
                p.sigmaVisorTramitacion?.length
                  ? { [p.sigmaExpediente]: p.sigmaVisorTramitacion }
                  : undefined
              }
              expedientesByGrupo={{
                [p.sigmaExpediente]: {
                  expediente_grupo: p.sigmaExpediente,
                  exp_numero_original: p.sigmaExpediente,
                  fecha_aprob: p.sigmaFechaAprobacion ?? null,
                  denominacion: p.sigmaDenominacion ?? null,
                },
              }}
            />
          </div>
        ) : null}

        {!infoExtra ? (
        <div className="grid gap-px border-t border-slate-200/80 bg-slate-200/50 sm:grid-cols-2 lg:grid-cols-4">
          <KpiCard label="Boletín" value={p.bocmDate || "—"} sub={p.artNum ? `Art. ${p.artNum}` : undefined} />
          {hasValue(p.estadoTramitacion) ? (
            <KpiCard label="Estado (BOCM)" value={p.estadoTramitacion} tone="amber" />
          ) : null}
          {hasValue(p.sigmaFase) ? (
            <KpiCard label="Estado (Ayuntamiento)" value={p.sigmaFase!} tone="sky" />
          ) : null}
          {tramCount > 0 ? (
            <KpiCard
              label="Hitos de tramitación"
              value={String(tramCount)}
              sub="Ayuntamiento"
              tone="teal"
            />
          ) : docTotal > 0 ? (
            <KpiCard
              label="Documentos oficiales"
              value={String(docTotal)}
              sub={docLocal > 0 ? `${docLocal} descargados` : undefined}
              tone="teal"
            />
          ) : null}
        </div>
        ) : null}
      </header>
      )}

      {infoExtra ? <FichaEtapas etapa={etapa} /> : <>
        <div className="mt-7"><FichaResumenAcceso /></div>
        <div className="my-7"><SeguirProyectoForm position="cabecera" /></div>
      </>}

      <div className={infoExtra ? "ficha-layout" : "grid gap-8 lg:grid-cols-[minmax(0,1fr)_minmax(0,2fr)]"}>
        {/* Sidebar */}
        {infoExtra ? <FichaLateral etapa={etapa} municipio={p.municipio || p.territorioLabel} /> : (
        <aside className="space-y-5 lg:sticky lg:top-6 lg:self-start">
          <div className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
            <WhenIdle
              delayMs={4000}
              fallback={<div className="flex h-[min(32vh,320px)] items-center justify-center text-sm text-slate-500">Cargando mapa…</div>}
            >
              <ProjectsMap
                points={mapPoints}
                sectorGeoJson={sectorGeo}
                dataScope="full"
                variant="detail"
                heightClassName="min-h-[220px] h-[min(32vh,320px)]"
                hoverPopup={false}
              />
            </WhenIdle>
          </div>

          {bocmVsSigma ? (
            <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
              <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                BOCM y planeamiento
              </h3>
              <div className="mt-3 space-y-3 text-sm">
                <div>
                  <p className="text-[10px] font-semibold uppercase text-amber-800">Boletín</p>
                  <p className="font-medium text-slate-900">{bocmVsSigma.bocm}</p>
                </div>
                <div>
                  <p className="text-[10px] font-semibold uppercase text-sky-800">Ayuntamiento</p>
                  <p className="font-medium text-slate-900">{bocmVsSigma.sigma}</p>
                </div>
              </div>
            </div>
          ) : null}

        </aside>
        )}

        {/* Main panel */}
        <div className="min-w-0">
          {infoExtra ? (
            <nav className="research-section-nav" aria-label="Secciones de la investigación" id="investigacion">
              {visibleTabs.map((item) => <a key={item.id} href={`#seccion-${item.id}`}>{item.label}</a>)}
            </nav>
          ) : (
          <div
            className="mb-4 flex gap-1 overflow-x-auto rounded-xl border border-slate-200 bg-slate-100/80 p-1"
            role="tablist"
          >
            {visibleTabs.map((t) => (
              <button
                key={t.id}
                type="button"
                role="tab"
                aria-selected={activeTab === t.id}
                onClick={() => { setTab(t.id); trackEvent("ficha_pestana", { tab: t.id }); }}
                className={`shrink-0 rounded-lg px-4 py-2 text-sm font-medium transition ${
                  activeTab === t.id
                    ? "bg-[var(--portal-paper)] text-[var(--portal-accent)] shadow-sm"
                    : "text-slate-600 hover:text-slate-900"
                }`}
              >
                {t.label}
              </button>
            ))}
          </div>
          )}

          {(infoExtra ? visibleTabs : [{ id: activeTab, label: "" }]).map((section, sectionIndex) => {
            const activeTab = section.id;
            return (
              <section key={section.id} id={infoExtra ? `seccion-${section.id}` : undefined} aria-label={infoExtra ? section.label : undefined} className={infoExtra ? "research-section" : "rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-6"}>
                {infoExtra ? <p className="research-section-kicker">{String(sectionIndex + 1).padStart(2, "0")} / {section.label}</p> : null}

            {infoExtra && (activeTab === "relato" || activeTab === "datos" || activeTab === "cronologia" || activeTab === "prensa") ? (
              <div className="space-y-8">
                <ProyectoInfoTabPanel
                  info={infoExtra}
                  tab={activeTab}
                  tramitacion={activeTab === "cronologia" ? p.sigmaVisorTramitacion : null}
                />
                {activeTab === "datos" && programa && p.sigmaExpediente && docsAbiertos ? (
                  <SigmaProgramaPanel
                    programa={programa}
                    expedienteActual={p.sigmaExpediente}
                    refActual={programaRef}
                    clasificacionByExpediente={clasificacionByExpediente}
                    tramitacionByExpediente={
                      p.sigmaVisorTramitacion?.length
                        ? { [p.sigmaExpediente]: p.sigmaVisorTramitacion }
                        : undefined
                    }
                    expedientesByGrupo={{
                      [p.sigmaExpediente]: {
                        expediente_grupo: p.sigmaExpediente,
                        exp_numero_original: p.sigmaExpediente,
                        fecha_aprob: p.sigmaFechaAprobacion ?? null,
                        denominacion: p.sigmaDenominacion ?? null,
                      },
                    }}
                  />
                ) : null}
                {activeTab === "datos" && p.sigmaExpediente ? (
                  <details className="rounded-xl border border-slate-200 bg-slate-50 px-4 py-3">
                    <summary className="cursor-pointer text-sm font-semibold text-slate-800">
                      Ficha del ayuntamiento
                    </summary>
                    <div className="mt-4">
                      <SigmaUserResumen
                        fields={{
                          expedienteGrupo: p.sigmaExpediente,
                          denominacion: p.sigmaDenominacion,
                          fase: p.sigmaFase,
                          figEtiq: p.sigmaTipoFigura,
                          tfigAbrev: p.sigmaFiguraCodigo,
                          organo: p.sigmaOrganoTramitador,
                          infopubIniYmd: p.sigmaInfopublicaInicio,
                          infopubFinYmd: p.sigmaInfopublicaFin,
                          source: p.sigmaCatalogSource,
                          layerKind: p.sigmaSigmaLayerKind,
                        }}
                      />
                    </div>
                  </details>
                ) : null}
              </div>
            ) : null}

            {activeTab === "resumen" && (
              <div className="space-y-6">
                {hasValue(p.resumen) ? (
                  <div>
                    <h2 className="text-lg font-semibold text-slate-900">Resumen del anuncio</h2>
                    <p className="mt-3 whitespace-pre-wrap text-sm leading-relaxed text-slate-700">
                      {p.resumen}
                    </p>
                  </div>
                ) : infoExtra ? null : (
                  <p className="text-sm text-slate-500">Sin resumen generado.</p>
                )}
                {p.sigmaDenominacion && p.sigmaDenominacion !== visorH1 ? (
                  <div className="rounded-lg bg-slate-50 px-4 py-3 text-sm">
                    <span className="font-medium text-slate-500">Denominación · </span>
                    {p.sigmaDenominacion}
                  </div>
                ) : null}
              </div>
            )}

            {activeTab === "ayto" && p.sigmaExpediente && (
              <div className="space-y-8">
                <div>
                  <h2 className="text-lg font-semibold text-slate-900">Proyecto en el Ayuntamiento</h2>
                  <p className="mt-1 text-sm text-slate-600">{SIGMA_AYTO_INTRO}</p>
                  <div className="mt-6">
                    <SigmaUserResumen
                      fields={{
                        expedienteGrupo: p.sigmaExpediente,
                        denominacion: p.sigmaDenominacion,
                        fase: p.sigmaFase,
                        figEtiq: p.sigmaTipoFigura,
                        tfigAbrev: p.sigmaFiguraCodigo,
                        organo: p.sigmaOrganoTramitador,
                        infopubIniYmd: p.sigmaInfopublicaInicio,
                        infopubFinYmd: p.sigmaInfopublicaFin,
                        source: p.sigmaCatalogSource,
                        layerKind: p.sigmaSigmaLayerKind,
                      }}
                    />
                  </div>
                </div>

                {tramCount > 0 ? (
                  <div>
                    <h2 className="text-lg font-semibold text-slate-900">Cronología completa</h2>
                    <p className="mt-1 text-sm text-slate-600">{SIGMA_TRAMITACION_INTRO}</p>
                    <div className="mt-6">
                      <TramitacionTimeline rows={p.sigmaVisorTramitacion!} />
                    </div>
                  </div>
                ) : (
                  <p className="rounded-lg border border-dashed border-slate-200 bg-slate-50 px-4 py-6 text-sm text-slate-600">
                    {SIGMA_TRAMITACION_EMPTY}
                  </p>
                )}
              </div>
            )}

            {activeTab === "documentos" && (
              <div className="space-y-6">
                <div>
                  <h2 className="text-lg font-semibold text-slate-900">Documentos oficiales</h2>
                  <p className="mt-1 text-sm text-slate-600">{SIGMA_DOCUMENTOS_INTRO}</p>
                </div>
                {/* En la ficha con investigación, seguir ya está en la columna lateral. */}
                {infoExtra ? null : <SeguirProyectoForm position="documentos" />}

                {docsAbiertos && (p.sigmaVisorDocumentacionUrls?.length ?? 0) > 0 ? (
                  <ul className="flex flex-wrap gap-2">
                    {p.sigmaVisorDocumentacionUrls!.map((u) => (
                      <li key={u}>
                        <a
                          href={u}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="inline-flex rounded-lg border border-[var(--portal-accent)]/20 bg-[var(--portal-accent-soft)] px-3 py-1.5 text-xs font-semibold text-[var(--portal-accent)] hover:bg-[var(--portal-accent-soft)]"
                        >
                          {u.includes("listado.htm") ? "Listado NTI" : "Portal documentación"}
                        </a>
                      </li>
                    ))}
                  </ul>
                ) : null}

                <NtiDocumentList
                  linked={ntiLinked}
                  muestra={p.sigmaVisorNtiDocumentosMuestra}
                  totalVisor={p.sigmaVisorNtiDocumentosTotal}
                  listadoUrl={p.sigmaVisorNtiListadoUrl}
                  abierto={docsAbiertos}
                />

                {!ntiLinked &&
                !(p.sigmaVisorNtiDocumentosMuestra?.length) &&
                !p.sigmaVisorNtiDocumentosTotal ? (
                  <p className="text-sm text-slate-500">
                    No hay documentos descargados para este expediente en Homes. Puedes consultarlos en
                    la web del Ayuntamiento si los publica.
                  </p>
                ) : null}
              </div>
            )}

            {activeTab === "boletin" && (
              <dl className="divide-y divide-slate-100">
                <DetailRow label="Fecha boletín" value={p.bocmDate} />
                <DetailRow label="Artículo" value={p.artNum} mono />
                <DetailRow label="Fuente" value={`${p.sourceLabel} (${p.sourceId})`} />
                <DetailRow label="Municipio" value={p.municipio} />
                <DetailRow label="Sector" value={p.nombreSector} />
                <DetailRow label="Estado trámite" value={p.estadoTramitacion} />
                <DetailRow label="Fecha acuerdo" value={p.fechaAcuerdo} />
                <DetailRow label="Órgano" value={p.organo} />
                <DetailRow label="Promotor" value={camposPago.promotor ?? (camposOcultos.includes("Promotor") ? <ValorOculto ancho={12} /> : null)} />
                <DetailRow
                  label="Viviendas"
                  value={camposPago.numViviendas != null ? String(camposPago.numViviendas) : camposOcultos.includes("Viviendas") ? <ValorOculto ancho={4} /> : null}
                />
                <DetailRow
                  label="Superficie total"
                  value={
                    camposPago.supTotalM2 != null ? `${camposPago.supTotalM2.toLocaleString("es-ES")} m²` : camposOcultos.includes("Superficie total") ? <ValorOculto ancho={7} /> : null
                  }
                />
                <DetailRow label="ID" value={p.id} mono />
                {categorias.length > 0 ? (
                  <div className="py-3">
                    <dt className="text-xs font-medium uppercase text-slate-500">Categorías</dt>
                    <dd className="mt-2 flex flex-wrap gap-1">
                      {categorias.map((c) => (
                        <span
                          key={c}
                          className="rounded-md bg-slate-100 px-2 py-0.5 text-xs text-slate-700"
                        >
                          {c}
                        </span>
                      ))}
                    </dd>
                  </div>
                ) : null}
              </dl>
            )}
            {activeTab === "boletin" && camposOcultos.length > 0 ? (
              <div className="mt-4">
                <FichaCandado tipo="pago" compacto lugar="datos-boletin" titulo="Promotor y cifras del anuncio"
                  texto={`${camposOcultos.join(", ")}: lo que recoge el boletín oficial, en la ficha completa.`} />
              </div>
            ) : null}

            {activeTab === "relacionados" && (p.sigmaBoletinMismaExpediente?.length ?? 0) > 0 && (
              <div>
                <h2 className="text-lg font-semibold text-slate-900">Mismo expediente en el BOCM</h2>
                <p className="mt-1 mb-4 text-sm text-slate-500">
                  Otros anuncios donde aparece el mismo número de expediente.
                </p>
                <RelatedBoletines rows={p.sigmaBoletinMismaExpediente!} />
              </div>
            )}
              </section>
            );
          })}
        </div>
      </div>
      {infoExtra ? <RadarPromo variante="final" municipio={p.municipio || p.territorioLabel} /> : null}
    </main>
  );
}
