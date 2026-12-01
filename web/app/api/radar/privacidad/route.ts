import {authServerClient} from '@/lib/auth/server';
import {getViewer} from '@/lib/radar-server/account';
import {DeleteAccountError, deleteAccount, exportAccountData} from '@/lib/radar-server/privacy';

export const runtime = 'nodejs';
export const dynamic = 'force-dynamic';

const NO_STORE = {'cache-control': 'private, no-store'};

/** Las peticiones que cambian algo solo se aceptan desde la propia web. */
function sameOrigin(request: Request) {
  const origin = request.headers.get('origin');
  if (!origin) return true;
  try {
    return new URL(origin).host === (request.headers.get('x-forwarded-host') || request.headers.get('host'));
  } catch {
    return false;
  }
}

/** Descarga de los datos propios (JSON). */
export async function GET(request: Request) {
  try {
    const viewer = await getViewer(request);
    if (!viewer.user || !viewer.account) return Response.json({error: 'Entra en tu cuenta.'}, {status: 401, headers: NO_STORE});
    const data = await exportAccountData(viewer.user.id);
    if (!data) return Response.json({error: 'No hay datos de esta cuenta.'}, {status: 404, headers: NO_STORE});
    const day = new Date().toISOString().slice(0, 10);
    return new Response(JSON.stringify(data, null, 2), {headers: {
      ...NO_STORE,
      'content-type': 'application/json; charset=utf-8',
      'content-disposition': `attachment; filename="homes-mis-datos-${day}.json"`,
    }});
  } catch (error) {
    console.error('[radar privacidad] exportar', error);
    return Response.json({error: 'No se pudieron preparar tus datos.'}, {status: 503, headers: NO_STORE});
  }
}

/** Borra la cuenta. Body: {confirmacion: <correo de la cuenta>}. */
export async function DELETE(request: Request) {
  if (!sameOrigin(request)) return Response.json({error: 'Origen no permitido.'}, {status: 403, headers: NO_STORE});
  const body = await request.json().catch(() => null) as {confirmacion?: unknown} | null;
  try {
    const viewer = await getViewer(request);
    if (!viewer.user || !viewer.account) return Response.json({error: 'Entra en tu cuenta.'}, {status: 401, headers: NO_STORE});
    const typed = typeof body?.confirmacion === 'string' ? body.confirmacion.trim().toLowerCase() : '';
    if (typed !== viewer.account.email.toLowerCase()) {
      return Response.json({error: 'Escribe el correo de tu cuenta para confirmar.'}, {status: 400, headers: NO_STORE});
    }
    await deleteAccount(viewer.account);
    // Cierra la sesión (borra las cookies); el usuario ya no existe en Auth.
    await (await authServerClient())?.auth.signOut({scope: 'local'}).catch(() => {});
    return Response.json({ok: true}, {headers: NO_STORE});
  } catch (error) {
    if (error instanceof DeleteAccountError) return Response.json({error: error.message}, {status: error.status, headers: NO_STORE});
    console.error('[radar privacidad] borrar', error);
    return Response.json({error: 'No se pudo borrar la cuenta. Inténtalo más tarde.'}, {status: 500, headers: NO_STORE});
  }
}
