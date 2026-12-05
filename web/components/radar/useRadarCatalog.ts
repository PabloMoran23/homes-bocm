'use client';

import {useEffect, useState} from 'react';
import type {RadarCatalogInfo, RadarFilters, RadarNear, RadarOpportunity, RadarSearchPage, RadarSort} from '@/lib/radar';
import {radarFetch} from './radarSession';

/** Consulta al catálogo con la sesión del usuario: el servidor aplica su plan. */
async function request(payload: Record<string, unknown>, signal?: AbortSignal) {
  const response = await radarFetch('/api/radar', {method: 'POST', body: JSON.stringify(payload), signal});
  if (!response.ok) {
    const body = await response.json().catch(() => null) as {error?: string} | null;
    throw new Error(body?.error || 'No se pudo consultar el catálogo.');
  }
  return response;
}

/**
 * `identity` cambia al entrar, salir o cambiar de plan: obliga a repetir la consulta.
 * `near`: búsqueda por dirección. `enabled` en falso no consulta (dirección aún sin elegir).
 */
export function useRadarCatalog(filters: RadarFilters, followed: string[], sort: RadarSort, page: number, map: boolean, identity: string,
  near: RadarNear | null = null, licensePage = 1, enabled = true) {
  const [info, setInfo] = useState<RadarCatalogInfo | null>(null);
  const [result, setResult] = useState<RadarSearchPage | null>(null);
  // Búsqueda por dirección a la que corresponde `result` (para no enseñar resultados de otra búsqueda).
  const [resultNear, setResultNear] = useState<RadarNear | null>(null);
  const [pending, setPending] = useState(true);
  const [error, setError] = useState('');
  const [retry, setRetry] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    void request({action: 'info'}, controller.signal)
      .then(response => response.json()).then(setInfo)
      .catch(() => {if (!controller.signal.aborted) setError('No se pudo cargar el catálogo.');});
    return () => controller.abort();
  }, [retry]);

  useEffect(() => {
    if (!enabled) return;
    const controller = new AbortController();
    const timer = window.setTimeout(() => {
      setPending(true);
      setError('');
      void request({action: 'search', filters, followed, sort, page, map, near, licensePage}, controller.signal)
        .then(response => response.json())
        .then((data: RadarSearchPage) => {
          if (controller.signal.aborted) return;
          setResult(data);
          setResultNear(near);
          setPending(false);
        })
        .catch(() => {
          if (controller.signal.aborted) return;
          setError('No se pudieron cargar los resultados.');
          setPending(false);
        });
    }, 130);
    return () => {
      controller.abort();
      window.clearTimeout(timer);
    };
  }, [filters, followed, sort, page, map, retry, identity, near, licensePage, enabled]);

  return {info, result, resultNear, pending, error, retry: () => setRetry(value => value + 1)};
}

export function useRadarRecords(ids: string[], identity: string) {
  const [cache, setCache] = useState<{identity: string; map: Map<string, RadarOpportunity>}>(() => ({identity, map: new Map()}));
  const records = cache.identity === identity ? cache.map : new Map<string, RadarOpportunity>();
  const [error, setError] = useState(false);
  useEffect(() => {
    if (!ids.length) return;
    const missing = ids.filter(id => !records.has(id));
    if (!missing.length) return;
    const controller = new AbortController();
    const batches: string[][] = [];
    for (let i = 0; i < missing.length; i += 50) batches.push(missing.slice(i, i + 50));
    void Promise.all(batches.map(batch => request({action: 'records', ids: batch}, controller.signal).then(response => response.json())))
      .then((data: RadarOpportunity[][]) => {
        if (!controller.signal.aborted) {
          setError(false);
          setCache(previous => ({identity, map: new Map([...(previous.identity === identity ? previous.map : []), ...data.flat().map(record => [record.id, record] as const)])}));
        }
      })
      .catch(() => {if (!controller.signal.aborted) setError(true);});
    return () => controller.abort();
    // Fetch on selection changes. Caching a response must not restart a request.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [ids, identity]);
  return {records, error};
}

/** Ficha completa (investigación, cronología y fuentes) de la actuación abierta. */
export function useRadarDetail(id: string | null, identity: string) {
  const [detail, setDetail] = useState<{id: string; record: RadarOpportunity | null} | null>(null);
  useEffect(() => {
    if (!id) return;
    const controller = new AbortController();
    void request({action: 'detail', id}, controller.signal)
      .then(response => response.json() as Promise<RadarOpportunity>)
      .then(record => {if (!controller.signal.aborted) setDetail({id, record});})
      .catch(() => {if (!controller.signal.aborted) setDetail({id, record: null});});
    return () => controller.abort();
  }, [id, identity]);
  return detail && detail.id === id ? detail : null;
}

export async function exportRadarCatalog(filters: RadarFilters, followed: string[], sort: RadarSort) {
  const response = await request({action: 'export', filters, followed, sort});
  return response.blob();
}
