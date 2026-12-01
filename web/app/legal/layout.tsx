import Link from 'next/link';
import {LEGAL_PAGES, LEGAL_UPDATED} from '@/lib/legal';

/** Marco común de los textos legales: aviso de borrador, índice y estilo de lectura. */
export default function LegalLayout({children}: {children: React.ReactNode}) {
  return (
    <div className="mx-auto w-full max-w-3xl px-4 py-10 sm:px-6 sm:py-14">
      <nav aria-label="Textos legales" className="mb-8 flex flex-wrap gap-x-4 gap-y-2 text-sm">
        {LEGAL_PAGES.map(page => (
          <Link key={page.href} href={page.href} className="text-[var(--portal-accent)] hover:underline">
            {page.label}
          </Link>
        ))}
      </nav>
      <p role="note" className="mb-8 rounded-xl border border-amber-300 bg-amber-50 px-4 py-3 text-sm leading-relaxed text-amber-900">
        <strong>Borrador pendiente de revisión jurídica.</strong> Este texto está preparado para que lo revise un abogado
        antes de empezar a cobrar; puede cambiar. Última actualización: {LEGAL_UPDATED}.
      </p>
      <article className="legal-text space-y-4 text-[15px] leading-relaxed text-slate-700 [&_a]:text-[var(--portal-accent)] [&_a]:underline [&_h1]:text-3xl [&_h1]:font-semibold [&_h1]:tracking-tight [&_h1]:text-slate-900 [&_h2]:mt-10 [&_h2]:text-lg [&_h2]:font-semibold [&_h2]:text-slate-900 [&_li]:ml-5 [&_li]:list-disc [&_li]:pl-1 [&_strong]:text-slate-900 [&_table]:w-full [&_table]:text-sm max-sm:[&_table]:block max-sm:[&_table]:overflow-x-auto max-sm:[&_table]:text-[13px] [&_td]:border-t [&_td]:border-slate-200 [&_td]:py-2 [&_td]:pr-3 [&_td]:align-top [&_th]:pb-2 [&_th]:pr-3 [&_th]:text-left [&_th]:font-semibold">
        {children}
      </article>
    </div>
  );
}
