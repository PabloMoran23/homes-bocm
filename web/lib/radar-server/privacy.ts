import 'server-only';

import {adminRpc, radarAdmin} from '@/lib/radar-server/admin';
import type {RadarAccount} from '@/lib/radar-server/account';
import {cancelSubscription, stripeConfigured} from '@/lib/radar-server/stripe';

/** Nombres legibles para las tablas que devuelve radar_datos_exportar. */
const SECTION: Record<string, string> = {busqueda: 'busquedas', seguimiento: 'cartera', aviso: 'avisos', envio: 'envios'};

/** Todos los datos de la cuenta, listos para descargar como JSON. */
export async function exportAccountData(userId: string) {
  const raw = await adminRpc<Record<string, unknown> | null>('radar_datos_exportar', {p_user: userId});
  if (!raw) return null;
  const data: Record<string, unknown> = {
    aviso: 'Datos de tu cuenta en Homes Urbanismo: cuenta y plan, búsquedas guardadas, cartera, avisos, correos enviados y equipo.',
  };
  for (const [key, value] of Object.entries(raw)) data[SECTION[key] || key] = value;
  return data;
}

export class DeleteAccountError extends Error {
  constructor(message: string, readonly status = 409) {
    super(message);
  }
}

/**
 * Borra una cuenta: cancela su suscripción de Stripe (si no se puede, no borra
 * nada), borra los datos del radar y después el usuario de Supabase Auth.
 */
export async function deleteAccount(account: RadarAccount) {
  if (account.stripeSubscriptionId && account.estado !== 'cancelada') {
    if (!stripeConfigured()) throw new DeleteAccountError('No podemos cancelar tu suscripción ahora mismo. Escríbenos y la cancelamos.');
    try {
      await cancelSubscription(account);
    } catch (error) {
      console.error('[radar borrar cuenta] stripe', error);
      throw new DeleteAccountError('No hemos podido cancelar tu suscripción, así que no hemos borrado nada. Inténtalo más tarde o escríbenos.', 502);
    }
  }
  await adminRpc<boolean>('radar_cuenta_borrar', {p_user: account.userId});
  const {error} = await radarAdmin().auth.admin.deleteUser(account.userId);
  if (error && error.status !== 404) {
    console.error('[radar borrar cuenta] auth', error);
    throw new DeleteAccountError('Hemos borrado los datos del radar, pero no tu acceso. Escríbenos y lo terminamos.', 500);
  }
}
