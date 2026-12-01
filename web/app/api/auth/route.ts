import {accountsConfigured, radarAdmin} from '@/lib/radar-server/admin';
import {accountMail} from '@/lib/radar-server/emails';
import {sendRadarMail} from '@/lib/radar-server/mail';
import {mailOrigin} from '@/lib/radar-server/origin';
import {safeNext} from '@/lib/auth/routes';

export const runtime = 'nodejs';

const EMAIL = /^[^\s@]{1,64}@[^\s@]{1,190}\.[^\s@]{2,24}$/;
const MIN_PASSWORD = 8;

// Límite sencillo por proceso: 5 correos por dirección y 30 por IP cada 15 minutos.
const recent = new Map<string, number[]>();
function limited(key: string, max: number) {
  const now = Date.now();
  const hits = (recent.get(key) || []).filter(time => now - time < 15 * 60_000);
  hits.push(now);
  recent.set(key, hits);
  if (recent.size > 5000) for (const [k, v] of recent) if (now - v[v.length - 1] > 15 * 60_000) recent.delete(k);
  return hits.length > max;
}

type Kind = 'signup' | 'recovery';

function confirmLink(request: Request, token: string, type: Kind, next: string) {
  const url = new URL('/auth/confirmar', mailOrigin(request));
  url.searchParams.set('token_hash', token);
  url.searchParams.set('type', type);
  url.searchParams.set('next', type === 'recovery' ? `/cuenta/contrasena?next=${encodeURIComponent(next)}` : next);
  return url.toString();
}

type Account = {id: string; confirmed: boolean; methods: string[]};

/**
 * Cuenta asociada al correo (id, si está confirmada y sus métodos: 'email', 'google'…) o null.
 * Por correo exacto (la API de administración busca por subcadena y pagina). Quien
 * entró con Google y luego puso contraseña también puede entrar con ella.
 */
async function lookup(email: string): Promise<Account | null> {
  const {data, error} = await radarAdmin().rpc('radar_usuario_por_correo', {p_email: email});
  if (error) throw error;
  const user = data as {id: string; confirmed: boolean; providers: string[]; password: boolean} | null;
  if (!user) return null;
  const methods = [...new Set([...(user.providers || []), ...(user.password ? ['email'] : [])])];
  return {id: user.id, confirmed: user.confirmed, methods: methods.length ? methods : ['email']};
}

/**
 * Cuentas de la plataforma (Supabase Auth). Los enlaces se generan con la API
 * de administración y se envían desde nuestro buzón, con nuestra plantilla.
 *
 * - `consultar`: primer paso del acceso («correo primero», como Google o Airbnb).
 *   Dice si el correo tiene cuenta, si está confirmada y cómo se entra.
 * - `registro`: alta con contraseña. Si la cuenta existe sin confirmar (alta a
 *   medias), se manda un enlace para activarla y elegir contraseña: nadie se queda
 *   bloqueado y nadie puede fijar la contraseña de otro. Solo vale el último enlace.
 * - `recuperar`: enlace para elegir contraseña. También confirma el correo si
 *   estaba pendiente.
 */
export async function POST(request: Request) {
  if (!accountsConfigured()) return Response.json({error: 'Las cuentas no están configuradas en este entorno.'}, {status: 503});
  const body = await request.json().catch(() => null) as {action?: unknown; email?: unknown; password?: unknown; next?: unknown} | null;
  const action = body?.action;
  const email = typeof body?.email === 'string' ? body.email.trim().toLowerCase() : '';
  const next = safeNext(typeof body?.next === 'string' ? body.next : null);
  if (!EMAIL.test(email)) return Response.json({error: 'Escribe un correo válido.'}, {status: 400});
  const ip = request.headers.get('x-forwarded-for')?.split(',')[0]?.trim() || 'local';

  if (action === 'consultar') {
    if (limited(`q:${ip}`, 40)) return Response.json({error: 'Demasiados intentos. Espera unos minutos.'}, {status: 429});
    try {
      const account = await lookup(email);
      return Response.json({exists: Boolean(account), confirmed: account?.confirmed ?? false, methods: account?.methods || []});
    } catch (error) {
      console.error('[auth consultar]', error);
      return Response.json({error: 'No se pudo comprobar el correo. Inténtalo de nuevo.'}, {status: 502});
    }
  }

  if (limited(`e:${email}`, 5) || limited(`ip:${ip}`, 30)) {
    return Response.json({error: 'Has pedido varios correos seguidos. Espera unos minutos y usa el último que te llegue.'}, {status: 429});
  }
  const admin = radarAdmin().auth.admin;

  try {
    if (action === 'registro') {
      const password = typeof body?.password === 'string' ? body.password : '';
      if (password.length < MIN_PASSWORD || password.length > 72) {
        return Response.json({error: `La contraseña debe tener al menos ${MIN_PASSWORD} caracteres.`}, {status: 400});
      }
      const account = await lookup(email);
      if (account?.confirmed) {
        // Ya existe y está activa: no se cambia nada; se le ofrece elegir contraseña por correo.
        const recovery = await admin.generateLink({type: 'recovery', email});
        if (recovery.error || !recovery.data.properties?.hashed_token) throw recovery.error || new Error('Sin token');
        const {delivered} = await sendRadarMail(accountMail('existing', email, confirmLink(request, recovery.data.properties.hashed_token, 'recovery', next)));
        return Response.json({ok: true, delivered});
      }
      if (account) {
        // Alta a medias: nunca se cambia la contraseña desde una petición sin sesión (cualquiera
        // podría fijarla antes de que el dueño confirme). Se le manda un enlace que confirma el
        // correo y le deja elegir la contraseña a quien de verdad lo recibe.
        const recovery = await admin.generateLink({type: 'recovery', email});
        if (recovery.error || !recovery.data.properties?.hashed_token) throw recovery.error || new Error('Sin token');
        const {delivered} = await sendRadarMail(accountMail('activate', email, confirmLink(request, recovery.data.properties.hashed_token, 'recovery', next)));
        return Response.json({ok: true, delivered, activate: true});
      }
      const signup = await admin.generateLink({type: 'signup', email, password});
      if (signup.error || !signup.data.properties?.hashed_token) throw signup.error || new Error('Sin token');
      const {delivered} = await sendRadarMail(accountMail('signup', email, confirmLink(request, signup.data.properties.hashed_token, 'signup', next)));
      return Response.json({ok: true, delivered});
    }

    if (action === 'recuperar') {
      const {data, error} = await admin.generateLink({type: 'recovery', email});
      if (error || !data.properties?.hashed_token) {
        // Correo sin cuenta: misma respuesta, sin enviar nada.
        if (error && !/not.?found|no user/i.test(error.message)) console.error('[auth recuperar]', error.message);
        return Response.json({ok: true, delivered: true});
      }
      const {delivered} = await sendRadarMail(accountMail('recovery', email, confirmLink(request, data.properties.hashed_token, 'recovery', next)));
      return Response.json({ok: true, delivered});
    }

    return Response.json({error: 'Acción desconocida.'}, {status: 400});
  } catch (error) {
    console.error('[auth]', error);
    return Response.json({error: 'No se pudo enviar el correo. Inténtalo de nuevo en unos minutos.'}, {status: 502});
  }
}
