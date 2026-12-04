import 'server-only';

import {LEGAL_OWNER} from '@/lib/legal';
import type {RadarMail} from '@/lib/radar-server/mail';

const INK = '#2a2622';
const MUTED = '#6a6158';
const ACCENT = '#1f4f53';
const PAPER = '#f7f3eb';
const LINE = '#ece5d8';

function escape(value: string) {
  return value.replace(/[&<>"']/g, char => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[char]!));
}

/** Quién envía: lo que piden la LSSI y los filtros de correo (remitente identificable). */
const SENDER_HTML = `${escape(LEGAL_OWNER.brand)} es un servicio de ${escape(LEGAL_OWNER.name)} · ${escape(LEGAL_OWNER.address)} · <a href="mailto:${LEGAL_OWNER.email}" style="color:${MUTED}">${LEGAL_OWNER.email}</a>`;
const SENDER_TEXT = `${LEGAL_OWNER.brand} es un servicio de ${LEGAL_OWNER.name} · ${LEGAL_OWNER.address} · ${LEGAL_OWNER.email}`;

/**
 * Esqueleto común. `preheader` es el texto que el buzón muestra junto al asunto
 * en la lista de correos; si falta, el buzón coge el primer texto del cuerpo.
 */
function layout(title: string, preheader: string, body: string, footer: string, brand = 'Homes Radar') {
  return `<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="color-scheme" content="light"><meta name="supported-color-schemes" content="light"><title>${escape(title)}</title></head>
<body style="margin:0;background:${PAPER};font-family:-apple-system,Segoe UI,Helvetica,Arial,sans-serif;color:${INK}">
<div style="display:none;max-height:0;overflow:hidden;opacity:0;color:transparent">${escape(preheader)}&#8199;&#65279;&#847;&#8199;&#65279;&#847;&#8199;&#65279;&#847;&#8199;&#65279;&#847;</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:${PAPER};padding:28px 12px"><tr><td align="center">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:600px;background:#fffdf8;border-radius:16px;border:1px solid #e6dfd2">
<tr><td style="padding:22px 28px 6px;font-size:12px;letter-spacing:.14em;text-transform:uppercase;color:${ACCENT};font-weight:700">${escape(brand)}</td></tr>
<tr><td style="padding:6px 28px 26px">${body}</td></tr>
</table>
<p style="max-width:600px;margin:14px auto 0;font-size:12px;line-height:1.55;color:${MUTED};text-align:left">${footer}</p>
<p style="max-width:600px;margin:8px auto 0;font-size:11px;line-height:1.5;color:${MUTED};text-align:left">${SENDER_HTML}</p>
</td></tr></table></body></html>`;
}

function button(href: string, label: string) {
  return `<a href="${escape(href)}" style="display:inline-block;background:${ACCENT};color:#fffdf8;text-decoration:none;font-weight:600;padding:12px 22px;border-radius:999px">${escape(label)}</a>`;
}

function fallbackLink(link: string) {
  return `<p style="margin:0 0 10px;font-size:13px;line-height:1.5;color:${MUTED}">Si el botón no funciona, copia este enlace en el navegador:<br><a href="${escape(link)}" style="color:${MUTED};word-break:break-all">${escape(link)}</a></p>`;
}

function cut(value: string, max: number) {
  if (value.length <= max) return value;
  const head = value.slice(0, max - 1);
  const space = head.lastIndexOf(' ');
  return `${(space > max * 0.6 ? head.slice(0, space) : head).replace(/[\s,.;:·_-]+$/, '')}…`;
}

const LOWER = new Set(['a', 'al', 'con', 'de', 'del', 'e', 'el', 'en', 'la', 'las', 'lo', 'los', 'o', 'para', 'por', 'u', 'un', 'una', 'y']);

/**
 * Títulos de los anuncios oficiales, legibles en un correo: sin mayúsculas
 * sostenidas (los filtros de correo las penalizan y cuestan de leer), sin los
 * guiones bajos de los tablones y cortados por palabras. Las siglas cortas y
 * los códigos con cifras se quedan como están; el municipio, con su nombre.
 */
export function tidyTitle(raw: string, place = '', max = 120) {
  let title = raw.replace(/\s*_+\s*/g, ' · ').replace(/\s+/g, ' ').replace(/^[\s·]+|[\s·]+$/g, '');
  if (!title) return 'Operación sin título';
  const letters = title.replace(/[^\p{L}]/gu, '');
  const upper = letters.replace(/[^\p{Lu}]/gu, '').length;
  if (letters.length >= 8 && upper / letters.length > 0.6) {
    title = title.split(' ').map(word => {
      const bare = word.replace(/[^\p{L}]/gu, '');
      if (/\d/.test(word)) return word;
      if (bare.length >= 2 && bare.length <= 3 && !LOWER.has(bare.toLowerCase())) return word;
      return word.toLocaleLowerCase('es');
    }).join(' ');
    title = title.charAt(0).toLocaleUpperCase('es') + title.slice(1);
    const town = place.split(',')[0].trim();
    if (town.length > 2) {
      const pattern = new RegExp(town.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'), 'giu');
      title = title.replace(pattern, town);
    }
  }
  return cut(title, max);
}

type AccountMailKind = 'signup' | 'recovery' | 'existing' | 'activate';

const ACCOUNT_COPY: Record<AccountMailKind, {subject: string; title: string; text: string; button: string; note: string}> = {
  signup: {
    subject: 'Confirma tu correo para activar tu cuenta', title: 'Confirma tu correo',
    text: 'Gracias por registrarte en Homes Urbanismo. Pulsa el botón para confirmar que este correo es tuyo y activar la cuenta. El enlace solo sirve una vez.',
    button: 'Confirmar y activar', note: 'Si no has creado esta cuenta, ignora este correo: sin confirmar no se activa nada.',
  },
  recovery: {
    subject: 'Enlace para elegir una contraseña nueva', title: 'Elige una contraseña nueva',
    text: 'Hemos recibido una petición para cambiar la contraseña de tu cuenta de Homes Urbanismo. Pulsa el botón para elegir una nueva. El enlace solo sirve una vez.',
    button: 'Elegir contraseña', note: 'Si no lo has pedido tú, ignora este correo: tu contraseña no cambia.',
  },
  activate: {
    subject: 'Termina de crear tu cuenta', title: 'Termina de crear tu cuenta',
    text: 'Ya habías empezado a crear una cuenta en Homes Urbanismo con este correo. Pulsa el botón para activarla y elegir tu contraseña. El enlace solo sirve una vez.',
    button: 'Activar y elegir contraseña', note: 'Si no has sido tú, ignora este correo: no se activa nada.',
  },
  existing: {
    subject: 'Ya tienes una cuenta con este correo', title: 'Ya tienes una cuenta con este correo',
    text: 'Alguien (probablemente tú) ha intentado registrarse en Homes Urbanismo con este correo, que ya tiene cuenta. Si no recuerdas la contraseña o nunca pusiste una, elige una ahora:',
    button: 'Elegir contraseña', note: 'Si no has sido tú, ignora este correo: tu cuenta sigue igual.',
  },
};

/** Correos de cuenta (confirmación de alta, recuperación, alta con correo ya registrado). */
export function accountMail(kind: AccountMailKind, to: string, link: string): RadarMail {
  const copy = ACCOUNT_COPY[kind];
  const subject = `${copy.subject} · Homes Urbanismo`;
  const html = layout(subject, copy.text, `
<h1 style="margin:0 0 12px;font-size:22px;line-height:1.25">${escape(copy.title)}</h1>
<p style="margin:0 0 20px;font-size:15px;line-height:1.55;color:${MUTED}">${escape(copy.text)}</p>
<p style="margin:0 0 22px">${button(link, copy.button)}</p>
${fallbackLink(link)}
<p style="margin:0 0 10px;font-size:13px;line-height:1.5;color:${MUTED}">Si has pedido varios correos, usa el más reciente: los anteriores dejan de valer.</p>
<p style="margin:0;font-size:13px;color:${MUTED}">${escape(copy.note)}</p>`,
  `Te escribimos porque se ha usado esta dirección (${escape(to)}) en el acceso a Homes Urbanismo.`, 'Homes Urbanismo');
  const text = [copy.title, '', copy.text, '', `${copy.button}: ${link}`, '',
    'Si has pedido varios correos, usa el más reciente: los anteriores dejan de valer.', copy.note, '', '--', SENDER_TEXT].join('\n');
  return {to, subject, html, text};
}

/** Invitación a un equipo del radar. El enlace lleva al radar; la persona entra o crea cuenta con ese correo. */
export function teamInviteMail(to: string, ownerEmail: string, link: string): RadarMail {
  // Sin la dirección de quien invita en el asunto: los filtros desconfían de asuntos con correos.
  const subject = 'Te han invitado a un equipo de Homes Radar';
  const intro = `${ownerEmail} te ha añadido a su equipo en Homes Radar, el radar de operaciones urbanísticas de Homes Urbanismo.`;
  const how = `Entra o crea tu cuenta con este mismo correo (${to}) y tendrás su plan: avisos, filtros y fichas completas.`;
  const html = layout(subject, intro, `
<h1 style="margin:0 0 12px;font-size:22px;line-height:1.25">Te han invitado a un equipo</h1>
<p style="margin:0 0 10px;font-size:15px;line-height:1.55;color:${MUTED}">${escape(intro)}</p>
<p style="margin:0 0 20px;font-size:15px;line-height:1.55;color:${MUTED}">${escape(how)}</p>
<p style="margin:0 0 22px">${button(link, 'Abrir el radar')}</p>
${fallbackLink(link)}
<p style="margin:0;font-size:13px;color:${MUTED}">Tu cartera, tus búsquedas y tus avisos son tuyos: el equipo solo comparte el plan. Si no conoces a quien te invita, ignora este correo.</p>`,
  `Te escribimos porque ${escape(ownerEmail)} ha añadido esta dirección a su equipo.`, 'Homes Radar');
  const text = [intro, how, '', `Abrir el radar: ${link}`, '',
    'Tu cartera, tus búsquedas y tus avisos son tuyos: el equipo solo comparte el plan. Si no conoces a quien te invita, ignora este correo.',
    '', '--', SENDER_TEXT].join('\n');
  return {to, subject, html, text};
}

export type DigestItem = {
  title: string; place: string; change: string; milestone: string | null; reason: string; url: string; facts: string[];
  /** Grupo del correo (p. ej. «Tu cartera», «Búsqueda «Alcalá»»); sin él se agrupa por `reason`. */
  group?: string;
};

function plural(n: number, one: string, many: string) {
  return `${n} ${n === 1 ? one : many}`;
}

/**
 * Resumen de avisos. `oneClickUrl` es la baja en un clic (POST) que Gmail ofrece
 * junto al remitente; `unsubscribeUrl` la página con botón del pie del correo.
 * `more`: avisos que no caben en el correo y se resumen al final.
 */
export function digestMail(to: string, items: DigestItem[], appUrl: string, unsubscribeUrl: string, frequency: string, oneClickUrl?: string, more = 0): RadarMail {
  const shown = items.map(item => ({...item, title: tidyTitle(item.title, item.place)}));
  const total = shown.length + more;
  const towns = [...new Set(shown.map(item => item.place.split(',')[0].trim()).filter(Boolean))];
  const first = shown[0];
  const subject = total === 1 && first
    ? cut(`${first.change}${towns[0] ? ` en ${towns[0]}` : ''}: ${first.title}`, 90)
    : cut(`${plural(total, 'novedad', 'novedades')} en tu radar${towns.length ? `: ${towns.slice(0, 3).join(', ')}${total > Math.min(3, towns.length) ? ` y ${total - Math.min(3, towns.length)} más` : ''}` : ''}`, 90);
  const preheader = first ? cut(`${first.change} · ${first.title}${first.milestone ? ` · ${first.milestone}` : ''}`, 140) : 'Novedades en tu radar';

  const groups = new Map<string, typeof shown>();
  // La cartera primero: es lo que la persona sigue de cerca.
  const ordered = [...shown].sort((x, y) => Number(y.group === 'Tu cartera') - Number(x.group === 'Tu cartera'));
  for (const item of ordered) {
    const key = item.group || item.reason;
    groups.set(key, [...(groups.get(key) || []), item]);
  }
  const card = (item: (typeof shown)[number]) => `
<tr><td style="padding:14px 0;border-top:1px solid ${LINE}">
<div style="font-size:12px;color:#8a5a1c;font-weight:700">${escape(item.change)}${item.place ? ` <span style="color:${MUTED};font-weight:500">· ${escape(item.place)}</span>` : ''}</div>
<a href="${escape(item.url)}" style="display:block;margin:4px 0;font-size:16px;font-weight:650;color:${INK};text-decoration:none;line-height:1.35">${escape(item.title)}</a>
${item.milestone ? `<div style="font-size:13px;color:${MUTED}">Último paso: ${escape(item.milestone)}</div>` : ''}
${item.facts.length ? `<div style="margin-top:2px;font-size:13px;color:${INK}">${item.facts.map(escape).join(' · ')}</div>` : ''}
<div style="margin-top:6px;font-size:13px"><a href="${escape(item.url)}" style="color:${ACCENT};font-weight:600;text-decoration:none">Ver la ficha →</a></div>
</td></tr>`;
  const sections = [...groups].map(([group, list]) => `
<tr><td style="padding:18px 0 4px;font-size:12px;letter-spacing:.06em;text-transform:uppercase;color:${MUTED};font-weight:700">${escape(group)} · ${list.length}</td></tr>${list.map(card).join('')}`).join('');
  const moreRow = more > 0 ? `
<tr><td style="padding:14px 0;border-top:1px solid ${LINE};font-size:14px;color:${MUTED}">Y ${plural(more, 'novedad más', 'novedades más')} que no caben aquí: <a href="${escape(appUrl)}" style="color:${ACCENT};font-weight:600">míralas en el radar</a>.</td></tr>` : '';
  const html = layout(subject, preheader, `
<h1 style="margin:0 0 6px;font-size:22px;line-height:1.25">${total === 1 ? 'Tienes una novedad' : `Tienes ${total} novedades`}</h1>
<p style="margin:0 0 6px;font-size:14px;line-height:1.5;color:${MUTED}">Operaciones nuevas o con cambios que coinciden con tus búsquedas guardadas o tu cartera. Las detectamos en boletines oficiales, tablones y sedes municipales.</p>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0">${sections}${moreRow}</table>
<p style="margin:22px 0 0">${button(appUrl, 'Abrir el radar')}</p>`,
  `Te escribimos porque tienes activados los avisos de Homes Radar (${escape(frequency.toLowerCase())}). Puedes cambiar la frecuencia o las búsquedas desde el <a href="${escape(appUrl)}" style="color:${MUTED}">radar</a>, o <a href="${escape(unsubscribeUrl)}" style="color:${MUTED}">dejar de recibir avisos</a>.`);

  const text = [
    total === 1 ? 'Tienes una novedad en Homes Radar' : `Tienes ${total} novedades en Homes Radar`, '',
    ...[...groups].flatMap(([group, list]) => [
      `${group.toUpperCase()} (${list.length})`,
      ...list.map(item => [
        `- ${item.change}${item.place ? ` · ${item.place}` : ''}`,
        `  ${item.title}`,
        item.milestone ? `  Último paso: ${item.milestone}` : null,
        item.facts.length ? `  ${item.facts.join(' · ')}` : null,
        `  ${item.url}`,
      ].filter(Boolean).join('\n')),
      '',
    ]),
    ...(more > 0 ? [`Y ${plural(more, 'novedad más', 'novedades más')} en el radar.`, ''] : []),
    `Abrir el radar: ${appUrl}`, '',
    `Te escribimos porque tienes activados los avisos de Homes Radar (${frequency.toLowerCase()}).`,
    `Dejar de recibir avisos: ${unsubscribeUrl}`, '', '--', SENDER_TEXT,
  ].join('\n');
  const headers = oneClickUrl ? {'List-Unsubscribe': `<${oneClickUrl}>`, 'List-Unsubscribe-Post': 'List-Unsubscribe=One-Click'} : undefined;
  return {to, subject, html, text, headers};
}
