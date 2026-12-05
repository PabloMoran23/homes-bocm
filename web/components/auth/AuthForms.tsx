'use client';

import Link from 'next/link';
import {useEffect, useState, type FormEvent, type ReactNode} from 'react';
import type {EmailOtpType} from '@supabase/supabase-js';
import {authClient} from '@/lib/auth/browser';
import {GOOGLE_ENABLED, safeNext} from '@/lib/auth/routes';

const field = 'mt-1.5 block w-full rounded-xl border border-[var(--portal-paper-deep)] bg-white px-3.5 py-2.5 text-[15px] text-[var(--portal-ink)] outline-none transition focus:border-[var(--portal-accent)] focus:ring-2 focus:ring-[var(--portal-accent)]/15';
const label = 'block text-sm font-medium text-[var(--portal-ink)]';
const primary = 'inline-flex w-full items-center justify-center rounded-full bg-[var(--portal-accent)] px-5 py-3 text-[15px] font-semibold text-white transition hover:bg-[var(--portal-accent-hover)] disabled:cursor-not-allowed disabled:opacity-60';
const secondary = 'inline-flex w-full items-center justify-center gap-2 rounded-full border border-[var(--portal-paper-deep)] bg-white px-5 py-3 text-[15px] font-medium text-[var(--portal-ink)] transition hover:border-[var(--portal-accent)]/40 disabled:opacity-60';
const link = 'font-medium text-[var(--portal-accent)] underline-offset-4 hover:underline';

export function AuthCard({kicker, title, intro, children, footer}: {kicker?: string; title: string; intro?: ReactNode; children: ReactNode; footer?: ReactNode}) {
  return (
    <div className="flex min-h-[calc(100dvh-3.5rem)] items-start justify-center bg-[var(--surface)] px-4 py-10 sm:items-center sm:py-16">
      <div className="w-full max-w-[420px]">
        <div className="rounded-3xl border border-[var(--portal-paper-deep)] bg-[var(--portal-paper)] p-6 shadow-[0_30px_60px_-40px_rgba(31,79,83,.45)] sm:p-8">
          {kicker && <p className="text-[11px] font-bold uppercase tracking-[0.16em] text-[var(--portal-accent)]">● {kicker}</p>}
          <h1 className="mt-2 text-[26px] font-semibold leading-tight tracking-tight text-[var(--portal-ink)]">{title}</h1>
          {intro && <div className="mt-2 text-[15px] leading-relaxed text-slate-600">{intro}</div>}
          <div className="mt-6">{children}</div>
        </div>
        {footer && <div className="mt-5 text-center text-sm text-slate-600">{footer}</div>}
      </div>
    </div>
  );
}

function Notice({tone, children}: {tone: 'error' | 'ok'; children: ReactNode}) {
  return (
    <p role={tone === 'error' ? 'alert' : 'status'} className={`mb-4 rounded-xl px-3.5 py-2.5 text-sm leading-relaxed ${tone === 'error'
      ? 'bg-[#fbeee8] text-[#8a3b22]' : 'bg-[var(--portal-accent-soft)] text-[var(--portal-accent)]'}`}>{children}</p>
  );
}

async function postAuth(payload: Record<string, unknown>) {
  const response = await fetch('/api/auth', {method: 'POST', headers: {'content-type': 'application/json'}, body: JSON.stringify(payload)})
    .catch(() => {throw new Error('No hay conexión. Comprueba tu red e inténtalo de nuevo.');});
  const body = await response.json().catch(() => ({})) as {error?: string; delivered?: boolean; activate?: boolean; exists?: boolean; confirmed?: boolean; methods?: string[]};
  if (!response.ok) throw new Error(body.error || 'No se pudo completar. Inténtalo de nuevo.');
  return body;
}

function sentText(email: string, delivered: boolean | undefined, what: string) {
  return delivered === false
    ? `El correo no se ha podido enviar desde este entorno; búscalo en la bandeja de desarrollo (/radar/dev/correo).`
    : `Te hemos enviado ${what} a ${email}. Revisa también la carpeta de spam.`;
}

function GoogleButton({next, disabled, label = 'Continuar con Google'}: {next: string; disabled?: boolean; label?: string}) {
  const [busy, setBusy] = useState(false);
  if (!GOOGLE_ENABLED) return null;
  return (
    <button type="button" className={secondary} disabled={disabled || busy} onClick={async () => {
      setBusy(true);
      const redirectTo = `${window.location.origin}/auth/callback?next=${encodeURIComponent(next)}`;
      const {error} = await authClient()!.auth.signInWithOAuth({provider: 'google', options: {redirectTo}});
      if (error) setBusy(false);
    }}>
      <svg width="18" height="18" viewBox="0 0 48 48" aria-hidden="true"><path fill="#FFC107" d="M43.6 20.5H42V20H24v8h11.3C33.7 32.7 29.3 36 24 36c-6.6 0-12-5.4-12-12s5.4-12 12-12c3.1 0 5.8 1.2 7.9 3.1l5.7-5.7C34 6.1 29.3 4 24 4 12.9 4 4 12.9 4 24s8.9 20 20 20 20-8.9 20-20c0-1.3-.1-2.4-.4-3.5z"/><path fill="#FF3D00" d="M6.3 14.7l6.6 4.8C14.7 15.1 19 12 24 12c3.1 0 5.8 1.2 7.9 3.1l5.7-5.7C34 6.1 29.3 4 24 4 16.3 4 9.7 8.3 6.3 14.7z"/><path fill="#4CAF50" d="M24 44c5.2 0 9.9-2 13.4-5.2l-6.2-5.2C29.2 35.1 26.7 36 24 36c-5.3 0-9.7-3.3-11.3-8l-6.5 5C9.5 39.6 16.2 44 24 44z"/><path fill="#1976D2" d="M43.6 20.5H42V20H24v8h11.3c-.8 2.2-2.2 4.2-4.1 5.6l6.2 5.2C37 39.2 44 34 44 24c0-1.3-.1-2.4-.4-3.5z"/></svg>
      {busy ? 'Abriendo Google…' : label}
    </button>
  );
}

const Divider = () => <div className="my-5 flex items-center gap-3 text-xs text-slate-400"><span className="h-px flex-1 bg-[var(--portal-paper-deep)]" />o<span className="h-px flex-1 bg-[var(--portal-paper-deep)]" /></div>;

function PasswordInput({value, onChange, autoComplete, autoFocus}: {value: string; onChange: (value: string) => void; autoComplete: string; autoFocus?: boolean}) {
  const [visible, setVisible] = useState(false);
  return (
    <span className="relative mt-1.5 block">
      <input className={`${field} mt-0 pr-20`} type={visible ? 'text' : 'password'} autoComplete={autoComplete} autoFocus={autoFocus}
        minLength={autoComplete === 'new-password' ? 8 : undefined} maxLength={72} required value={value} onChange={event => onChange(event.target.value)} />
      <button type="button" onClick={() => setVisible(v => !v)} className="absolute inset-y-0 right-3 my-auto h-7 rounded-md px-2 text-xs font-semibold text-[var(--portal-ink)]/70 hover:bg-[var(--portal-paper-deep)]">
        {visible ? 'Ocultar' : 'Mostrar'}
      </button>
    </span>
  );
}

const LOGIN_ERRORS: Record<string, string> = {
  google: 'No se pudo entrar con Google. Inténtalo de nuevo o usa tu correo.',
  enlace: 'El enlace ha caducado o ya se ha usado. Escribe tu correo y te enviamos otro.',
};

const SUPPORT = 'info@homes-urbanismo.es';
const RESEND_SECONDS = 60;

// Erratas frecuentes en el dominio del correo: se sugiere la corrección sin bloquear.
const DOMAIN_FIXES: Record<string, string> = {
  'gmial.com': 'gmail.com', 'gmai.com': 'gmail.com', 'gmal.com': 'gmail.com', 'gamil.com': 'gmail.com', 'gnail.com': 'gmail.com',
  'gmail.co': 'gmail.com', 'gmail.con': 'gmail.com', 'gmail.cm': 'gmail.com', 'gmail.om': 'gmail.com', 'gmaill.com': 'gmail.com', 'gmail.es': 'gmail.com',
  'hotmal.com': 'hotmail.com', 'hotmial.com': 'hotmail.com', 'hotmai.com': 'hotmail.com', 'hotmail.co': 'hotmail.com', 'hotmail.con': 'hotmail.com', 'homail.com': 'hotmail.com',
  'hotmal.es': 'hotmail.es', 'hotmial.es': 'hotmail.es', 'hotmai.es': 'hotmail.es', 'homail.es': 'hotmail.es',
  'outlok.com': 'outlook.com', 'outlook.co': 'outlook.com', 'outloo.com': 'outlook.com', 'outlok.es': 'outlook.es',
  'yaho.com': 'yahoo.com', 'yahoo.co': 'yahoo.com', 'yahooo.es': 'yahoo.es', 'yaho.es': 'yahoo.es',
  'icloud.co': 'icloud.com', 'iclud.com': 'icloud.com', 'icoud.com': 'icloud.com',
};

function emailSuggestion(value: string) {
  const [local, domain] = value.trim().toLowerCase().split('@');
  const fixed = local && domain ? DOMAIN_FIXES[domain] : undefined;
  return fixed ? `${local}@${fixed}` : null;
}

type Step = 'email' | 'password' | 'google' | 'signup' | 'sent';
type SentKind = 'signup' | 'recovery' | 'activate';
const TITLES: Record<Step, string> = {
  email: 'Inicia sesión o regístrate',
  password: 'Introduce tu contraseña',
  google: 'Inicia sesión',
  signup: 'Crea tu cuenta',
  sent: 'Revisa tu correo',
};

/**
 * Acceso «correo primero», como en Google, Airbnb o Notion: se pide el correo
 * (o Google) y, según exista o no la cuenta, se pide la contraseña o se crea.
 * Se usa igual en el modal (`AuthModalHost`) y en las páginas /entrar y /registro.
 *
 * Para que nadie se quede bloqueado: un alta a medias (sin confirmar) vuelve al
 * paso de alta y deja elegir otra contraseña; la pantalla de «revisa tu correo»
 * permite reenviar (con espera), corregir el correo, comprobar si ya se activó
 * (también desde otro dispositivo), entrar con Google o escribir a soporte, y
 * detecta sola la sesión si el enlace se abre en otra pestaña.
 */
export function AuthFlow({next: rawNext, initialError, reason, onClose, closeLabel = 'Cerrar'}: {next?: string; initialError?: string; reason?: string; onClose?: () => void; closeLabel?: string}) {
  const next = safeNext(rawNext);
  const [step, setStep] = useState<Step>('email');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [pending, setPending] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(initialError ? LOGIN_ERRORS[initialError] || '' : '');
  const [info, setInfo] = useState('');
  const [sent, setSent] = useState<{kind: SentKind; at: number; delivered?: boolean} | null>(null);
  const [now, setNow] = useState(() => Date.now());
  const suggestion = step === 'email' ? emailSuggestion(email) : null;

  const go = (target: Step, keepPassword = false) => {setStep(target); setError(''); setInfo(''); if (!keepPassword) setPassword('');};

  /** Ejecuta una acción con estado de carga; devuelve si ha ido bien. */
  async function run(work: () => Promise<void>): Promise<boolean> {
    setBusy(true); setError(''); setInfo('');
    try {await work(); return true;}
    catch (failure) {setError(failure instanceof Error ? failure.message : 'No se pudo completar. Inténtalo de nuevo.'); return false;}
    finally {setBusy(false);}
  }

  // En «revisa tu correo»: cuenta atrás del reenvío y detección de la sesión si el
  // enlace se abre en otra pestaña de este navegador (la cookie es compartida).
  useEffect(() => {
    if (step !== 'sent') return;
    const started = Date.now();
    const timer = window.setInterval(async () => {
      setNow(Date.now());
      if (document.hidden || Date.now() - started > 20 * 60_000) return;
      const {data} = await authClient()!.auth.getSession();
      if (data.session) window.location.assign(next);
    }, 3000);
    return () => window.clearInterval(timer);
  }, [step, next]);

  const sendSignup = () => run(async () => {
    const result = await postAuth({action: 'registro', email, password, next});
    setSent({kind: result.activate ? 'activate' : 'signup', at: Date.now(), delivered: result.delivered});
    setNow(Date.now());
    go('sent', true);
  });

  const sendRecovery = () => run(async () => {
    const result = await postAuth({action: 'recuperar', email, next});
    setSent({kind: 'recovery', at: Date.now(), delivered: result.delivered});
    setNow(Date.now());
    go('sent', true);
  });

  const submitEmail = (event: FormEvent) => {
    event.preventDefault();
    void run(async () => {
      const clean = email.trim().toLowerCase();
      const result = await postAuth({action: 'consultar', email: clean});
      setEmail(clean);
      setPending(Boolean(result.exists && !result.confirmed));
      if (!result.exists || !result.confirmed) go('signup');
      else if (result.methods?.includes('email')) go('password');
      else go('google');
    });
  };

  const submitPassword = (event: FormEvent) => {
    event.preventDefault();
    void run(async () => {
      const {error: failed} = await authClient()!.auth.signInWithPassword({email, password});
      if (!failed) {window.location.assign(next); return;}
      if (/confirm/i.test(failed.message)) {setPending(true); go('signup'); return;}
      if (/rate|too many/i.test(failed.message)) throw new Error('Demasiados intentos seguidos. Espera un minuto o recupera la contraseña.');
      throw new Error('Contraseña incorrecta. Vuelve a probar o pulsa «¿Has olvidado la contraseña?».');
    });
  };

  const submitSignup = (event: FormEvent) => {
    event.preventDefault();
    if (password.length < 8) {setError('La contraseña debe tener al menos 8 caracteres.'); return;}
    void sendSignup();
  };

  // «Ya la he activado»: sirve aunque el enlace se haya abierto en el móvil.
  const checkActivated = () => run(async () => {
    const {error: failed} = await authClient()!.auth.signInWithPassword({email, password});
    if (!failed) {window.location.assign(next); return;}
    throw new Error(/confirm/i.test(failed.message)
      ? 'Todavía no está activada. Abre el botón del correo más reciente y vuelve a pulsar aquí.'
      : 'No hemos podido entrar. Vuelve a probar en unos segundos.');
  });

  const wait = sent ? Math.max(0, RESEND_SECONDS - Math.floor((now - sent.at) / 1000)) : 0;
  const resend = () => (sent?.kind === 'recovery' ? sendRecovery() : sendSignup()).then(ok => {if (ok) setInfo('Correo reenviado. Usa el más reciente: los anteriores dejan de valer.');});

  const emailChip = (
    <div className="mb-4 flex items-center justify-between gap-3 rounded-xl border border-[var(--portal-paper-deep)] bg-white px-3.5 py-2.5 text-[15px]">
      <span className="truncate text-[var(--portal-ink)]">{email}</span>
      <button type="button" className={`${link} shrink-0 text-sm`} onClick={() => go('email')}>Cambiar</button>
    </div>
  );
  // Para que los gestores de contraseñas guarden el correo junto a la clave.
  const usernameField = <input type="email" name="username" autoComplete="username" value={email} readOnly hidden />;

  return (
    <div className="flex flex-col">
      <header className="relative flex h-14 shrink-0 items-center justify-center border-b border-[var(--portal-paper-deep)] px-14">
        {step !== 'email' && (
          <button type="button" aria-label="Volver" onClick={() => go('email')} className="absolute left-3 grid h-9 w-9 place-items-center rounded-full text-[var(--portal-ink)] hover:bg-[var(--portal-paper-deep)]">
            <svg width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true"><path d="M10 3 5 8l5 5" /></svg>
          </button>
        )}
        <h2 className="text-[15px] font-semibold text-[var(--portal-ink)]">{TITLES[step]}</h2>
        {onClose && (
          <button type="button" aria-label={closeLabel} title={closeLabel} onClick={onClose} className="absolute right-3 grid h-9 w-9 place-items-center rounded-full text-[var(--portal-ink)] hover:bg-[var(--portal-paper-deep)]">
            <svg width="14" height="14" viewBox="0 0 14 14" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true"><path d="m2 2 10 10M12 2 2 12" /></svg>
          </button>
        )}
      </header>

      <div className="p-6 sm:p-7">
        {error && <Notice tone="error">{error}</Notice>}
        {info && <Notice tone="ok">{info}</Notice>}

        {step === 'email' && <>
          <p className="text-[22px] font-semibold leading-tight tracking-tight text-[var(--portal-ink)]">Te damos la bienvenida a Homes Urbanismo</p>
          <p className="mt-1.5 text-sm leading-relaxed text-slate-600">{reason || 'Crea tu cuenta gratis y entérate el primero de lo que se mueve en tu zona.'}</p>
          <form onSubmit={submitEmail} className="mt-5 space-y-3">
            <label className={label}>Correo electrónico
              <input className={field} type="email" name="email" autoComplete="email" inputMode="email" autoCapitalize="none" spellCheck={false} autoFocus required
                value={email} onChange={event => setEmail(event.target.value)} placeholder="tu@correo.com" />
            </label>
            {suggestion && <p className="text-sm text-slate-600">¿Quisiste decir <button type="button" className={link} onClick={() => setEmail(suggestion)}>{suggestion}</button>?</p>}
            <button className={primary} disabled={busy}>{busy ? 'Un momento…' : 'Continuar'}</button>
          </form>
          {GOOGLE_ENABLED && <><Divider /><GoogleButton next={next} disabled={busy} /></>}
          <p className="mt-5 text-xs leading-relaxed text-slate-500">Si no tienes cuenta, la crearemos con este correo. Solo te escribiremos lo necesario para tu cuenta; los avisos por correo los activas tú si quieres.</p>
        </>}

        {step === 'password' && <>
          {emailChip}
          <form onSubmit={submitPassword} className="space-y-3">
            {usernameField}
            <label className={label}>Contraseña
              <PasswordInput value={password} onChange={setPassword} autoComplete="current-password" autoFocus />
            </label>
            <p className="text-right"><button type="button" className={`${link} text-sm`} disabled={busy} onClick={() => void sendRecovery()}>¿Has olvidado la contraseña?</button></p>
            <button className={primary} disabled={busy}>{busy ? 'Entrando…' : 'Entrar'}</button>
          </form>
        </>}

        {step === 'google' && <>
          {emailChip}
          <p className="mb-4 text-sm leading-relaxed text-slate-600">Esta cuenta se creó con Google. Entra con Google o, si prefieres, crea una contraseña: te enviamos un enlace al correo.</p>
          <GoogleButton next={next} disabled={busy} />
          <Divider />
          <button type="button" className={secondary} disabled={busy} onClick={() => void sendRecovery()}>Crear una contraseña</button>
        </>}

        {step === 'signup' && <>
          {emailChip}
          <p className="mb-4 text-sm leading-relaxed text-slate-600">{pending
            ? 'Ya empezaste a crear esta cuenta, pero falta activarla desde el correo. Elige una contraseña (puede ser otra) y te enviamos un correo de activación nuevo.'
            : 'No hay ninguna cuenta con este correo. Elige una contraseña para crearla.'}</p>
          <form onSubmit={submitSignup} className="space-y-4">
            {usernameField}
            <label className={label}>Contraseña
              <PasswordInput value={password} onChange={setPassword} autoComplete="new-password" autoFocus />
              <span className="mt-1 block text-xs font-normal text-slate-500">Mínimo 8 caracteres.</span>
            </label>
            <button className={primary} disabled={busy}>{busy ? 'Enviando…' : pending ? 'Enviar activación' : 'Crear cuenta'}</button>
          </form>
        </>}

        {step === 'sent' && sent && <>
          <div className="mx-auto mb-4 grid h-12 w-12 place-items-center rounded-full bg-[var(--portal-accent-soft)] text-[var(--portal-accent)]">
            <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden="true"><rect x="3" y="5" width="18" height="14" rx="2" /><path d="m3.5 6 8.5 7 8.5-7" /></svg>
          </div>
          <p className="text-center text-[15px] leading-relaxed text-[var(--portal-ink)]">
            Te hemos enviado un correo a <strong className="break-all">{email}</strong>.
          </p>
          <p className="mt-1.5 text-center text-sm leading-relaxed text-slate-600">
            {sent.kind === 'signup'
              ? <>Pulsa «Activar mi cuenta» en el correo. Puedes abrirlo aquí o en el móvil.</>
              : sent.kind === 'activate'
                ? <>Ya habías empezado a crear la cuenta. Pulsa «Activar y elegir contraseña» en el correo para terminar.</>
                : <>Pulsa «Elegir contraseña» en el correo para poner una nueva.</>}
          </p>
          {sent.delivered === false && <p className="mt-3 rounded-xl bg-[#fbf3e6] px-3.5 py-2.5 text-xs leading-relaxed text-[#7a4f12]">Entorno de desarrollo: el correo no ha salido. Búscalo en /radar/dev/correo.</p>}

          {sent.kind === 'signup' && <button type="button" className={`${primary} mt-5`} disabled={busy} onClick={() => void checkActivated()}>{busy ? 'Comprobando…' : 'Ya la he activado, entrar'}</button>}

          <div className="mt-5 rounded-2xl border border-[var(--portal-paper-deep)] bg-white/60 p-4 text-sm leading-relaxed text-slate-600">
            <p className="font-semibold text-[var(--portal-ink)]">¿No te llega?</p>
            <ul className="mt-1.5 list-disc space-y-1 pl-4">
              <li>Puede tardar un par de minutos. Mira en spam o en «Promociones».</li>
              <li>Lo enviamos desde {SUPPORT}.</li>
              <li>¿Está bien escrito el correo? <button type="button" className={link} onClick={() => go('email')}>Cambiarlo</button></li>
            </ul>
            <button type="button" className={`${secondary} mt-3`} disabled={busy || wait > 0} onClick={() => void resend()}>
              {wait > 0 ? `Reenviar correo (${wait} s)` : 'Reenviar correo'}
            </button>
            {GOOGLE_ENABLED && <div className="mt-2"><GoogleButton next={next} disabled={busy} label="Entrar con Google" /></div>}
            <p className="mt-3 text-xs">Si sigue sin llegar, escríbenos a <a className={link} href={`mailto:${SUPPORT}?subject=${encodeURIComponent('No me llega el correo de Homes Urbanismo')}`}>{SUPPORT}</a> y te damos acceso.</p>
          </div>
        </>}
      </div>
    </div>
  );
}

/** El mismo panel del modal, centrado en una página (/entrar, /registro). */
export function AuthPage(props: {next?: string; initialError?: string; reason?: string}) {
  return (
    <div className="flex min-h-[calc(100dvh-3.5rem)] items-start justify-center bg-[var(--surface)] px-4 py-10 sm:items-center sm:py-16">
      <div className="w-full max-w-[440px] overflow-hidden rounded-3xl border border-[var(--portal-paper-deep)] bg-[var(--portal-paper)] shadow-[0_30px_60px_-40px_rgba(31,79,83,.45)]">
        <AuthFlow {...props} />
      </div>
    </div>
  );
}

export function RecoverForm({next: rawNext}: {next?: string}) {
  const next = safeNext(rawNext);
  const [email, setEmail] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [sent, setSent] = useState('');
  return (
    <AuthCard kicker="Contraseña" title="Recupera el acceso"
      intro="Te enviamos un enlace para elegir una contraseña nueva. También sirve si entraste siempre con enlace y nunca pusiste una."
      footer={<Link className={link} href={`/entrar?next=${encodeURIComponent(next)}`}>Volver a entrar</Link>}>
      {error && <Notice tone="error">{error}</Notice>}
      {sent && <Notice tone="ok">{sent}</Notice>}
      <form className="space-y-4" onSubmit={async event => {
        event.preventDefault();
        setBusy(true); setError(''); setSent('');
        try {
          const result = await postAuth({action: 'recuperar', email, next});
          setSent(result.delivered === false ? sentText(email, false, '') : `Si ${email} tiene cuenta, te llegará un enlace en unos minutos.`);
        } catch (failure) {
          setError(failure instanceof Error ? failure.message : 'No se pudo enviar.');
        } finally {
          setBusy(false);
        }
      }}>
        <label className={label}>Correo electrónico
          <input className={field} type="email" autoComplete="email" required value={email} onChange={event => setEmail(event.target.value)} />
        </label>
        <button className={primary} disabled={busy}>{busy ? 'Enviando…' : 'Enviar enlace'}</button>
      </form>
    </AuthCard>
  );
}

const OTP_TYPES: EmailOtpType[] = ['signup', 'magiclink', 'recovery', 'email', 'invite', 'email_change'];

/**
 * Canjea el enlace del correo por una sesión. Se hace en el navegador (no en
 * un GET del servidor) para que los filtros de correo que abren enlaces no
 * gasten el token de un solo uso.
 */
export function ConfirmLink() {
  const [error, setError] = useState('');
  const [retry, setRetry] = useState('/entrar');
  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const token = params.get('token_hash') || params.get('token');
    const type = (params.get('type') || 'magiclink') as EmailOtpType;
    const auth = authClient()?.auth;
    if (!token || !auth || !OTP_TYPES.includes(type)) {
      queueMicrotask(() => setError('El enlace no es válido. Comprueba que lo has copiado entero.'));
      return;
    }
    const fallback = type === 'recovery' ? '/cuenta/contrasena' : '/radar?bienvenida=1';
    const next = safeNext(params.get('next'), fallback);
    const target = type === 'signup' && next === '/radar' ? '/radar?bienvenida=1' : next;
    queueMicrotask(() => setRetry(`/entrar?next=${encodeURIComponent(type === 'recovery' ? safeNext(new URLSearchParams(next.split('?')[1] || '').get('next')) : next)}`));
    void auth.verifyOtp({token_hash: token, type}).then(async ({error: failed}) => {
      if (!failed) {window.location.replace(target); return;}
      // Enlace ya usado (doble clic, o lo abrió antes un filtro del correo) pero con sesión en este navegador: seguir.
      const {data} = await auth.getSession();
      if (data.session) {window.location.replace(target); return;}
      setError('Puede que ya lo hayas usado, que haya caducado o que pidieras otro después (solo vale el último).');
    }, () => setError('No hay conexión. Comprueba tu red y vuelve a abrir el enlace.'));
  }, []);
  return error
    ? <AuthCard title="Este enlace ya no sirve" intro={error}>
        <p className="mb-5 text-sm leading-relaxed text-slate-600">Vuelve a entrar con tu correo: si tu cuenta ya está activa te pediremos la contraseña; si no, te enviamos otro correo al momento.</p>
        <div className="grid gap-3">
          <Link className={primary} href={retry}>Volver a entrar</Link>
          <a className={secondary} href={`mailto:${SUPPORT}?subject=${encodeURIComponent('Problema con el enlace de Homes Urbanismo')}`}>Escribir a {SUPPORT}</a>
        </div>
      </AuthCard>
    : <AuthCard title="Entrando…" intro="Comprobando tu enlace."><div className="h-1 overflow-hidden rounded-full bg-[var(--portal-paper-deep)]"><div className="h-full w-1/3 animate-pulse rounded-full bg-[var(--portal-accent)]" /></div></AuthCard>;
}

export function NewPasswordForm({email, next: rawNext}: {email: string; next?: string}) {
  const next = safeNext(rawNext, '/cuenta');
  const [password, setPassword] = useState('');
  const [repeat, setRepeat] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [done, setDone] = useState(false);
  return (
    <AuthCard kicker="Contraseña" title="Elige tu contraseña" intro={<>Para <strong>{email}</strong>. Te servirá para entrar sin esperar al correo.</>}>
      {error && <Notice tone="error">{error}</Notice>}
      {done ? <>
        <Notice tone="ok">Contraseña guardada.</Notice>
        <Link className={primary} href={next}>Continuar</Link>
      </> : <form className="space-y-4" onSubmit={async event => {
        event.preventDefault();
        if (password.length < 8) {setError('Mínimo 8 caracteres.'); return;}
        if (password !== repeat) {setError('Las contraseñas no coinciden.'); return;}
        setBusy(true); setError('');
        const {error: failed} = await authClient()!.auth.updateUser({password});
        setBusy(false);
        if (failed) setError(/different|same/i.test(failed.message) ? 'Elige una contraseña distinta de la anterior.' : 'No se pudo guardar. Vuelve a pedir el enlace.');
        else setDone(true);
      }}>
        <label className={label}>Contraseña nueva
          <input className={field} type="password" autoComplete="new-password" minLength={8} maxLength={72} required value={password} onChange={event => setPassword(event.target.value)} />
        </label>
        <label className={label}>Repítela
          <input className={field} type="password" autoComplete="new-password" required value={repeat} onChange={event => setRepeat(event.target.value)} />
        </label>
        <button className={primary} disabled={busy}>{busy ? 'Guardando…' : 'Guardar contraseña'}</button>
      </form>}
    </AuthCard>
  );
}
