import 'server-only';

import {adminRpc} from '@/lib/radar-server/admin';
import {FICHA_DESBLOQUEOS_MES, type FichaDesbloqueos} from '@/lib/ficha-acceso';

type Estado = {usados: number; ids: string[]};
type Resultado = {ok: boolean; ya: boolean; usados: number};

/**
 * En desarrollo, si la migración de desbloqueos aún no está en la base, se
 * guardan en memoria para poder probar la ficha. En producción nunca.
 */
const DEV = process.env.NODE_ENV !== 'production';
const memoria = new Map<string, Set<string>>();
let avisado = false;

function mesActual() {
  return new Intl.DateTimeFormat('es-ES', {timeZone: 'Europe/Madrid', year: 'numeric', month: '2-digit'}).format(new Date());
}

function enMemoria(user: string) {
  const key = `${user}:${mesActual()}`;
  let set = memoria.get(key);
  if (!set) memoria.set(key, set = new Set());
  return set;
}

function faltaMigracion(error: unknown) {
  const text = error instanceof Error ? error.message : String(error);
  return /could not find the function|does not exist|schema cache/i.test(text);
}

function avisar() {
  if (avisado) return;
  avisado = true;
  console.warn('[fichas] Sin migración de desbloqueos en la base: en desarrollo se guardan en memoria.');
}

export async function desbloqueosDelMes(user: string): Promise<Estado> {
  try {
    const data = await adminRpc<Estado | null>('radar_ficha_desbloqueos', {p_user: user});
    return {usados: Number(data?.usados) || 0, ids: Array.isArray(data?.ids) ? data!.ids.map(String) : []};
  } catch (error) {
    if (!DEV || !faltaMigracion(error)) throw error;
    avisar();
    const set = enMemoria(user);
    return {usados: set.size, ids: [...set]};
  }
}

export async function desbloquearFicha(user: string, proyecto: string): Promise<Resultado> {
  try {
    const data = await adminRpc<Resultado>('radar_ficha_desbloquear', {p_user: user, p_proyecto: proyecto, p_limite: FICHA_DESBLOQUEOS_MES});
    return {ok: Boolean(data?.ok), ya: Boolean(data?.ya), usados: Number(data?.usados) || 0};
  } catch (error) {
    if (!DEV || !faltaMigracion(error)) throw error;
    avisar();
    const set = enMemoria(user);
    if (set.has(proyecto)) return {ok: true, ya: true, usados: set.size};
    if (set.size >= FICHA_DESBLOQUEOS_MES) return {ok: false, ya: false, usados: set.size};
    set.add(proyecto);
    return {ok: true, ya: false, usados: set.size};
  }
}

export function resumenDesbloqueos(usados: number): FichaDesbloqueos {
  return {limite: FICHA_DESBLOQUEOS_MES, usados, restantes: Math.max(0, FICHA_DESBLOQUEOS_MES - usados)};
}
