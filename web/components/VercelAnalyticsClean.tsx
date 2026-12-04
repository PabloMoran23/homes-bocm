'use client';

import {Analytics} from '@vercel/analytics/next';

/** Parámetros que no deben salir hacia Vercel Analytics (los de los enlaces de los correos). */
const PRIVATE_PARAMS = ['a', 't', 'via'];

/** Vercel Web Analytics sin los parámetros de los enlaces de los correos de avisos. */
export function VercelAnalyticsClean() {
  return <Analytics beforeSend={event => {
    try {
      const url = new URL(event.url);
      PRIVATE_PARAMS.forEach(key => url.searchParams.delete(key));
      return {...event, url: url.toString()};
    } catch {
      return event;
    }
  }} />;
}
