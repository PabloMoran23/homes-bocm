import {SITE_CONTACT_EMAIL} from '@/lib/site-contact';

/** Titular de Homes Urbanismo: datos para los textos legales y el pie de las facturas. */
export const LEGAL_OWNER = {
  name: 'TAPSIA 2005 SL',
  taxId: 'B84260991',
  address: 'Paseo de la Habana 200, 1º dcha., 28036 Madrid (España)',
  registry: 'Inscrita en el Registro Mercantil de Madrid, tomo 21074, folio 75, hoja 2-373995, inscripción 1.ª',
  email: SITE_CONTACT_EMAIL,
  brand: 'Homes Urbanismo',
  site: 'homes-urbanismo.es',
} as const;

/** Fecha de la versión vigente de los textos legales. */
export const LEGAL_UPDATED = '30 de noviembre de 2026';

export const LEGAL_PAGES = [
  {href: '/legal/terminos', label: 'Términos de suscripción'},
  {href: '/legal/privacidad', label: 'Privacidad'},
  {href: '/legal/cookies', label: 'Cookies'},
  {href: '/legal/aviso-legal', label: 'Aviso legal'},
] as const;

/** Pie de las facturas de Stripe (datos del emisor que exige el Reglamento de facturación). */
export const INVOICE_FOOTER = `${LEGAL_OWNER.name} · NIF ${LEGAL_OWNER.taxId} · ${LEGAL_OWNER.address}. ${LEGAL_OWNER.registry}. Contacto: ${LEGAL_OWNER.email}`;
