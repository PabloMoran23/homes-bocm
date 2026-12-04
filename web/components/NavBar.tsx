"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useCallback, useEffect, useId, useRef, useState } from "react";
import { SiteLogo } from "@/components/SiteLogo";
import { editionLabel, isPublicEdition } from "@/lib/edition";
import { DASHBOARD } from "@/lib/ui-labels";
import { useTier } from "@/components/TierProvider";
import { signOut } from "@/lib/auth/browser";
import { TIER_LABEL } from "@/lib/tiers";
import { AuthModalHost, openAuth } from "@/components/auth/AuthModal";
import { RADAR_ALERTS_HREF, openRadarView } from "@/lib/radar-links";

const navLinks = [
  { href: "/explore", label: "Explorar" },
  { href: "/proyectos", label: "Proyectos" },
  { href: "/radar", label: "Radar" },
  { href: "/madrid/estadisticas", label: DASHBOARD },
  { href: "/boletin", label: "Tu zona" },
  { href: "/planes", label: "Planes" },
] as const;

function isNavActive(pathname: string, href: string) {
  if (pathname === href) return true;
  if (href === "/proyectos" && (pathname.startsWith("/proyectos/") || pathname.startsWith("/proyecto/"))) return true;
  if (href === "/boletin" && pathname.startsWith("/boletin")) return true;
  if (
    href === "/explore" &&
    (pathname.startsWith("/explore") ||
      pathname.startsWith("/ubicacion"))
  ) {
    return true;
  }
  if (
    href === "/madrid/estadisticas" &&
    (pathname.startsWith("/madrid/estadisticas") || pathname === "/estadisticas")
  ) {
    return true;
  }
  return false;
}

function linkClass(active: boolean, mobile = false) {
  const base = mobile
    ? "block rounded-lg px-4 py-3 text-base font-medium transition"
    : "rounded-md px-3 py-2 text-sm font-medium transition";
  return active
    ? `${base} bg-[var(--portal-accent-soft)] font-semibold text-[var(--portal-accent)]`
    : `${base} text-[var(--portal-ink)]/75 hover:bg-[var(--portal-paper-deep)] hover:text-[var(--portal-ink)]`;
}

function MenuIcon({ open }: { open: boolean }) {
  return (
    <svg
      width="22"
      height="22"
      viewBox="0 0 22 22"
      fill="none"
      className="text-[var(--portal-ink)]"
      aria-hidden
    >
      {open ? (
        <path
          d="M5 5l12 12M17 5L5 17"
          stroke="currentColor"
          strokeWidth="1.75"
          strokeLinecap="round"
        />
      ) : (
        <>
          <path d="M3 6h16M3 11h16M3 16h16" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" />
        </>
      )}
    </svg>
  );
}

function unreadLabel(count: number) {
  return count === 1 ? "1 aviso sin leer" : `${count} avisos sin leer`;
}

/** Bola con el número de avisos sin leer (más de 99 se resume). */
function UnreadBadge({ count, className = "" }: { count: number; className?: string }) {
  return (
    <span className={`inline-flex h-[18px] min-w-[18px] items-center justify-center rounded-full bg-[#c2410c] px-1 text-[10px] font-bold leading-none text-white tabular-nums ${className}`}>
      {count > 99 ? "99+" : count}
    </span>
  );
}

/**
 * Enlace a la vista Avisos del radar. Ya en /radar no navega: pide la vista al
 * radar (Next no remonta la página por cambiar `?vista=`).
 */
function AlertsLink({ className, onNavigate, children, label }: { className: string; onNavigate?: () => void; children: React.ReactNode; label?: string }) {
  const pathname = usePathname();
  return (
    <Link
      href={RADAR_ALERTS_HREF}
      aria-label={label}
      title={label}
      className={className}
      onClick={(event) => {
        // Abrir en otra pestaña (cmd/ctrl/mayús o rueda) sigue siendo un enlace normal.
        if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey || event.button !== 0) return;
        onNavigate?.();
        if (pathname === "/radar") {
          event.preventDefault();
          openRadarView("avisos");
        }
      }}
    >
      {children}
    </Link>
  );
}

/** Entrar/crear cuenta o menú de la cuenta (plan, cuenta, avisos, planes, salir). */
function AccountMenu({ mobile = false, onNavigate }: { mobile?: boolean; onNavigate?: () => void }) {
  const { user, ready, tier, paid, unreadAlerts } = useTier();
  const [open, setOpen] = useState(false);
  const menuRef = useRef<HTMLDivElement>(null);

  // Se cierra con Escape o al pulsar fuera (una capa fija no cubriría toda la página:
  // la cabecera usa backdrop-filter y recorta a sus hijos «fixed»).
  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && setOpen(false);
    const onPointer = (e: PointerEvent) => {
      if (menuRef.current && !menuRef.current.contains(e.target as Node)) setOpen(false);
    };
    document.addEventListener("keydown", onKey);
    document.addEventListener("pointerdown", onPointer);
    return () => {
      document.removeEventListener("keydown", onKey);
      document.removeEventListener("pointerdown", onPointer);
    };
  }, [open]);

  if (!ready) return <span className={mobile ? "block h-11" : "inline-block h-9 w-24"} aria-hidden />;

  if (!user) {
    return mobile ? (
      <div className="pt-2">
        <button type="button" onClick={() => { onNavigate?.(); openAuth(); }} className="w-full rounded-full bg-[var(--portal-accent)] px-4 py-2.5 text-center text-sm font-semibold text-white">Iniciar sesión o registrarse</button>
      </div>
    ) : (
      <button type="button" onClick={() => openAuth()} className="rounded-full bg-[var(--portal-accent)] px-3.5 py-1.5 text-sm font-semibold text-white transition hover:bg-[var(--portal-accent-hover)]">Iniciar sesión</button>
    );
  }

  const email = user.email || "Tu cuenta";
  const initial = email.charAt(0).toUpperCase();
  const items = (
    <>
      <AlertsLink onNavigate={() => { setOpen(false); onNavigate?.(); }} className="flex items-center justify-between gap-2 rounded-lg px-3 py-2 text-sm text-[var(--portal-ink)] hover:bg-[var(--portal-paper-deep)]">
        <span>Avisos</span>
        {unreadAlerts > 0 ? <UnreadBadge count={unreadAlerts} /> : null}
      </AlertsLink>
      <Link href="/cuenta" onClick={() => { setOpen(false); onNavigate?.(); }} className="block rounded-lg px-3 py-2 text-sm text-[var(--portal-ink)] hover:bg-[var(--portal-paper-deep)]">Mi cuenta</Link>
      <Link href="/planes" onClick={() => { setOpen(false); onNavigate?.(); }} className="block rounded-lg px-3 py-2 text-sm text-[var(--portal-ink)] hover:bg-[var(--portal-paper-deep)]">{paid ? "Planes" : "Mejorar plan"}</Link>
      <button type="button" onClick={() => void signOut("/")} className="block w-full rounded-lg px-3 py-2 text-left text-sm text-[var(--portal-ink)]/75 hover:bg-[var(--portal-paper-deep)]">Cerrar sesión</button>
    </>
  );

  if (mobile) {
    return (
      <div className="border-t border-[var(--portal-paper-deep)] pt-3">
        <p className="px-3 pb-1 text-xs text-slate-500">{email} · Plan {TIER_LABEL[tier]}</p>
        {items}
      </div>
    );
  }

  return (
    <div className="relative" ref={menuRef}>
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        aria-expanded={open}
        aria-haspopup="menu"
        aria-label={`Tu cuenta, plan ${TIER_LABEL[tier]}${unreadAlerts > 0 ? `, ${unreadLabel(unreadAlerts)}` : ""}`}
        className="flex items-center gap-2 rounded-full border border-[var(--portal-paper-deep)] bg-white/70 py-1 pl-1 pr-3 text-sm text-[var(--portal-ink)] transition hover:border-[var(--portal-accent)]/40"
      >
        <span className="flex h-7 w-7 items-center justify-center rounded-full bg-[var(--portal-accent)] text-xs font-bold text-white">{initial}</span>
        <span className={`text-xs font-semibold ${paid ? "text-[var(--portal-accent)]" : "text-slate-500"}`}>{TIER_LABEL[tier]}</span>
      </button>
      {unreadAlerts > 0 ? (
        // Fuera del botón (un enlace no puede ir dentro): la bola lleva directa a los avisos.
        <AlertsLink label={unreadLabel(unreadAlerts)} onNavigate={() => setOpen(false)} className="absolute -left-1.5 -top-1.5 rounded-full ring-2 ring-[var(--portal-paper)] transition hover:scale-110">
          <UnreadBadge count={unreadAlerts} />
        </AlertsLink>
      ) : null}
      {open ? (
        <>
          <div role="menu" className="absolute right-0 z-50 mt-2 w-60 rounded-2xl border border-[var(--portal-paper-deep)] bg-[var(--portal-paper)] p-2 shadow-xl">
            <p className="truncate px-3 pb-2 pt-1 text-xs text-slate-500" title={email}>{email}</p>
            {items}
          </div>
        </>
      ) : null}
    </div>
  );
}

export function NavBar() {
  const pathname = usePathname();
  const { unreadAlerts } = useTier();
  const isPublic = isPublicEdition();
  const menuId = useId();
  const [open, setOpen] = useState(false);

  const close = useCallback(() => setOpen(false), []);


  useEffect(() => {
    close();
  }, [pathname, close]);

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") close();
    };
    document.addEventListener("keydown", onKey);
    const prev = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => {
      document.removeEventListener("keydown", onKey);
      document.body.style.overflow = prev;
    };
  }, [open, close]);

  return (
    <>
    <AuthModalHost />
    <header className="sticky top-0 z-50 border-b border-[var(--portal-paper-deep)] bg-[var(--portal-paper)]/90 backdrop-blur-md">
      <div className="mx-auto flex h-14 max-w-6xl items-center justify-between gap-3 px-4 sm:px-6">
        <Link
          href="/"
          onClick={close}
          className={`flex min-w-0 shrink-0 items-center gap-2 rounded-md px-2 py-1.5 text-sm font-semibold tracking-tight transition sm:text-base ${
            pathname === "/"
              ? "bg-[var(--portal-accent-soft)] text-[var(--portal-accent)]"
              : "text-[var(--portal-ink)] hover:bg-[var(--portal-paper-deep)]"
          }`}
        >
          <SiteLogo height={22} className="opacity-90" />
          <span className="min-w-0 truncate">
            <span className="text-[var(--portal-accent)]">Homes</span>
            <span className="text-[var(--portal-ink)]/35"> · </span>
            <span className="hidden sm:inline">Urbanismo</span>
            <span className="sm:hidden">Urbanismo</span>
          </span>
        </Link>

        <div className="flex items-center gap-2 md:gap-3">
          {!isPublic ? (
            <span className="hidden shrink-0 rounded-md bg-slate-100 px-2 py-1 text-[10px] font-semibold uppercase tracking-wide text-slate-500 lg:inline">
              {editionLabel("full")}
            </span>
          ) : null}

          <nav
            className="hidden items-center justify-center gap-1 md:flex"
            aria-label="Principal"
          >
            {navLinks.map(({ href, label }) => (
              <Link
                key={href}
                href={href}
                className={linkClass(isNavActive(pathname, href))}
              >
                {label}
              </Link>
            ))}
          </nav>

          <div className="hidden md:block">
            <AccountMenu />
          </div>

          <div className="relative md:hidden">
          <button
            type="button"
            className="inline-flex h-10 w-10 items-center justify-center rounded-lg border border-[var(--portal-paper-deep)] bg-[var(--portal-paper)] text-[var(--portal-ink)] shadow-sm transition hover:bg-[var(--portal-paper-deep)]"
            aria-expanded={open}
            aria-controls={menuId}
            aria-label={open ? "Cerrar menú" : unreadAlerts > 0 ? `Abrir menú, ${unreadLabel(unreadAlerts)}` : "Abrir menú"}
            onClick={() => setOpen((v) => !v)}
          >
            <MenuIcon open={open} />
          </button>
          {unreadAlerts > 0 && !open ? (
            <AlertsLink label={unreadLabel(unreadAlerts)} className="absolute -right-1.5 -top-1.5 rounded-full ring-2 ring-[var(--portal-paper)]">
              <UnreadBadge count={unreadAlerts} />
            </AlertsLink>
          ) : null}
          </div>
        </div>
      </div>

      {open ? (
        <>
          <button
            type="button"
            aria-label="Cerrar menú"
            className="fixed inset-0 top-14 z-40 bg-slate-900/30 md:hidden"
            onClick={close}
          />
          <nav
            id={menuId}
            className="relative z-50 border-t border-[var(--portal-paper-deep)] bg-[var(--portal-paper)] px-4 py-3 shadow-lg md:hidden"
            aria-label="Principal móvil"
          >
            <ul className="space-y-1">
              {navLinks.map(({ href, label }) => {
                const active = isNavActive(pathname, href);
                return (
                  <li key={href}>
                    <Link
                      href={href}
                      onClick={close}
                      className={linkClass(active, true)}
                      aria-current={active ? "page" : undefined}
                    >
                      {label}
                    </Link>
                  </li>
                );
              })}
            </ul>
            <AccountMenu mobile onNavigate={close} />
          </nav>
        </>
      ) : null}
    </header>
    </>
  );
}
