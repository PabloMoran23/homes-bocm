"use client";

import { useMemo, useState } from "react";
import type { SigmaNtiLinkedGrupo } from "@/lib/sigma-nti-linked";
import { formatBytes } from "@/lib/sigma-nti-linked";
import type { SigmaVisorNtiDoc } from "@/lib/types";
import { hasValue } from "@/lib/project-display";
import { sigmaDocumentosLabel } from "@/lib/sigma-user-labels";
import { FichaNota } from "@/components/ficha-acceso/FichaAcceso";

type DocRow = {
  key: string;
  titulo: string;
  url: string;
  rutaCarpetas: string | null;
  tipodocNti: string | null;
  localPath: string | null;
  fileBytes: number | null;
  downloadError: string | null;
};

function ntiAssetHref(localPath: string): string {
  return `/api/nti-asset?path=${encodeURIComponent(localPath)}`;
}

function mergeDocs(
  linked: SigmaNtiLinkedGrupo | null,
  muestra: SigmaVisorNtiDoc[] | undefined,
): DocRow[] {
  if (linked?.documentos?.length) {
    return linked.documentos.map((d, i) => ({
      key: `${d.url}-${i}`,
      titulo: d.titulo || d.tooltip || "Documento",
      url: d.url,
      rutaCarpetas: d.rutaCarpetas,
      tipodocNti: d.tipodocNti,
      localPath: d.localPath,
      fileBytes: d.fileBytes,
      downloadError: d.downloadError,
    }));
  }
  return (muestra ?? []).map((d, i) => ({
    key: `${d.url}-${i}`,
    titulo: d.titulo || d.tooltip || "Documento",
    url: d.url,
    rutaCarpetas: d.rutaCarpetas || null,
    tipodocNti: d.tipodocNti,
    localPath: null,
    fileBytes: null,
    downloadError: null,
  }));
}

export function NtiDocumentList({
  linked,
  muestra,
  totalVisor,
  listadoUrl,
  abierto = true,
}: {
  linked: SigmaNtiLinkedGrupo | null;
  muestra?: SigmaVisorNtiDoc[];
  totalVisor?: number | null;
  listadoUrl?: string | null;
  /**
   * Con la ficha completa (plan de pago o desbloqueo) cada documento se abre.
   * Sin ella se ve la lista (título, tipo, tamaño) pero no hay enlaces.
   */
  abierto?: boolean;
}) {
  const [q, setQ] = useState("");
  const docs = useMemo(() => mergeDocs(linked, muestra), [linked, muestra]);
  const stats = linked?.stats;
  const visibleTotal = stats?.total ?? totalVisor ?? docs.length;

  const filtered = useMemo(() => {
    const needle = q.trim().toLowerCase();
    if (!needle) return docs;
    return docs.filter(
      (d) =>
        d.titulo.toLowerCase().includes(needle) ||
        (d.rutaCarpetas || "").toLowerCase().includes(needle) ||
        (d.tipodocNti || "").toLowerCase().includes(needle),
    );
  }, [docs, q]);

  if (!docs.length && !totalVisor) return null;

  return (
    <div className="space-y-4">
      <div className="rounded-xl border border-slate-200 bg-white px-4 py-3">
        <p className="text-sm font-semibold text-slate-900">
          {sigmaDocumentosLabel(visibleTotal, stats?.downloaded)}
        </p>
        <p className="mt-1 text-xs leading-relaxed text-slate-500">
          Memorias, informes y anexos publicados por el Ayuntamiento.
        </p>
      </div>

      {!abierto ? (
        <FichaNota tipo="pago" lugar="documentos"
          texto={visibleTotal === 1 ? "El documento se abre desde la ficha completa." : `Los ${visibleTotal.toLocaleString("es-ES")} documentos se abren desde la ficha completa.`} />
      ) : null}

      {docs.length > 8 ? (
        <label className="block">
          <span className="sr-only">Buscar documento</span>
          <input
            type="search"
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder="Buscar por título, carpeta o tipo…"
            className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm shadow-sm focus:border-[var(--portal-accent)] focus:outline-none focus:ring-2 focus:ring-[var(--portal-accent)]/20"
          />
        </label>
      ) : null}

      <ul className="max-h-[min(52vh,520px)] divide-y divide-slate-100 overflow-y-auto rounded-xl border border-slate-200 bg-slate-50/50">
        {filtered.length === 0 ? (
          <li className="px-4 py-8 text-center text-sm text-slate-500">Sin coincidencias</li>
        ) : (
          filtered.map((d) => <NtiRow key={d.key} doc={d} abierto={abierto} />)
        )}
      </ul>

      {totalVisor && docs.length < totalVisor && !linked ? (
        <p className="text-xs text-slate-500">
          Mostrando {docs.length} de {totalVisor} documentos del expediente.
          {abierto && hasValue(listadoUrl) ? (
            <>
              {" "}
              <a
                href={listadoUrl!}
                target="_blank"
                rel="noopener noreferrer"
                className="font-medium text-[var(--portal-accent)] underline"
              >
                Ver listado completo en el Ayuntamiento
              </a>
            </>
          ) : null}
        </p>
      ) : null}

      {stats ? (
        <details className="rounded-xl border border-slate-200 bg-slate-50/60">
          <summary className="cursor-pointer px-4 py-3 text-sm font-medium text-slate-600 hover:text-slate-900">
            Estado de la descarga
          </summary>
          <div className="flex flex-wrap gap-3 border-t border-slate-200 px-4 py-3">
            <StatPill label="Documentos detectados" value={String(stats.total)} />
            <StatPill label="Descargados" value={String(stats.downloaded)} accent />
            {stats.errors > 0 ? <StatPill label="Errores" value={String(stats.errors)} warn /> : null}
            {stats.bytesTotal > 0 ? <StatPill label="Volumen" value={formatBytes(stats.bytesTotal)} /> : null}
          </div>
        </details>
      ) : null}
    </div>
  );
}

function StatPill({
  label,
  value,
  accent,
  warn,
}: {
  label: string;
  value: string;
  accent?: boolean;
  warn?: boolean;
}) {
  const cls = warn
    ? "bg-red-50 text-red-900 ring-red-200"
    : accent
      ? "bg-[var(--portal-accent-soft)] text-[var(--portal-accent)] ring-[var(--portal-accent)]/25"
      : "bg-white text-slate-800 ring-slate-200";
  return (
    <div className={`rounded-lg px-3 py-2 ring-1 ${cls}`}>
      <div className="text-[10px] font-semibold uppercase tracking-wide opacity-70">{label}</div>
      <div className="text-sm font-bold tabular-nums">{value}</div>
    </div>
  );
}

function NtiRow({ doc, abierto }: { doc: DocRow; abierto: boolean }) {
  const local = doc.localPath?.trim();
  const href = local ? ntiAssetHref(local) : doc.url;
  const isLocal = Boolean(local);

  return (
    <li className="group bg-[var(--portal-paper)] px-4 py-3 transition hover:bg-[var(--portal-accent-soft)]/40">
      <div className="flex flex-wrap items-start justify-between gap-2">
        {abierto ? (
          <a
            href={href}
            target="_blank"
            rel="noopener noreferrer"
            className="text-sm font-medium text-[var(--portal-ink)] hover:underline"
          >
            {doc.titulo}
          </a>
        ) : (
          <span className="inline-flex items-start gap-1.5 text-sm font-medium text-[var(--portal-ink)]/80">
            <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" className="mt-1 shrink-0 text-slate-400"><rect x="4" y="11" width="16" height="10" rx="2" /><path d="M8 11V7a4 4 0 0 1 8 0v4" /></svg>
            {doc.titulo}
          </span>
        )}
        <div className="flex shrink-0 flex-wrap gap-1.5">
          {isLocal && abierto ? (
            <span className="rounded bg-emerald-100 px-1.5 py-0.5 text-[10px] font-semibold uppercase text-emerald-900">
              Disponible
            </span>
          ) : null}
          {doc.tipodocNti ? (
            <span className="rounded bg-slate-100 px-1.5 py-0.5 text-[10px] font-medium text-slate-600">
              {doc.tipodocNti}
            </span>
          ) : null}
          {doc.fileBytes ? (
            <span className="text-[10px] tabular-nums text-slate-400">
              {formatBytes(doc.fileBytes)}
            </span>
          ) : null}
        </div>
      </div>
      {doc.rutaCarpetas ? (
        <p className="mt-1 truncate text-[11px] text-slate-500" title={doc.rutaCarpetas}>
          {doc.rutaCarpetas}
        </p>
      ) : null}
      {doc.downloadError ? (
        <p className="mt-1 text-[11px] text-red-700">{doc.downloadError}</p>
      ) : null}
    </li>
  );
}
