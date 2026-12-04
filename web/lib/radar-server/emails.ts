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

/** Siglas habituales en boletines y urbanismo: se quedan en mayúsculas. */
const ACRONYMS = new Set([
  'AAC', 'AAP', 'ADIF', 'AIU', 'APE', 'API', 'APR', 'BOA', 'BOC', 'BOCM', 'BOCYL', 'BOE', 'BOIB', 'BOJA', 'BON', 'BOP', 'BOPV', 'BORM',
  'CV', 'DOCM', 'DOE', 'DOG', 'DOGC', 'DOGV', 'EDAR', 'IBI', 'ICIO', 'IVACE', 'NNSS', 'OM', 'PA', 'PAI', 'PAU', 'PE', 'PECUAU', 'PERI',
  'PGOU', 'PGM', 'PN', 'POUM', 'PP', 'PPO', 'PSU', 'RBD', 'SAU', 'SUNC', 'SUS', 'SUZ', 'UA', 'UE', 'VPO', 'VPP',
]);
const ROMAN = /^[IVX]{2,5}$/;
/**
 * Rasgos de un título en catalán (en mayúsculas, antes de pasarlo a minúsculas): punto
 * volado entre letras, «-ció» o palabras que no existen en castellano. D'/L', ELS o AMB no cuentan:
 * aparecen en nombres de municipio o siglas dentro de anuncios en castellano (L'Eliana, Els Poblets, AMB).
 */
const CATALAN = /\p{L}·\p{L}|CIÓ(?!\p{L})|(?<!\p{L})(?:PROJECTE|LLICÈNCIA|AJUNTAMENT|OBRES)(?!\p{L})/u;
/** Tras estas palabras, una I, V o X suelta es un número romano (no la «i» catalana). */
const BEFORE_ROMAN = new Set(['fase', 'sector', 'polígono', 'poligono', 'etapa', 'ámbito', 'ambito', 'unidad', 'zona', 'parcela', 'manzana', 'tramo', 'lote', 'bloque']);

/** Para comparar nombres: sin tildes, con un solo tipo de apóstrofo y en minúsculas. */
function fold(value: string) {
  return value.normalize('NFD').replace(/\p{M}/gu, '').replace(/[’‘`´]/g, "'").toLocaleLowerCase('es');
}

/** Devuelve el título con el nombre del municipio bien escrito donde aparezca como palabra entera. */
function restoreTown(title: string, town: string) {
  const target = fold(town);
  if (target.length < 3) return title;
  // Texto plegado carácter a carácter, con la posición de origen de cada uno.
  let folded = '';
  const origin: number[] = [];
  for (let i = 0; i < title.length; i++) {
    for (const ch of fold(title[i])) { folded += ch; origin.push(i); }
  }
  const edges: [number, number][] = [];
  let from = 0;
  for (let at = folded.indexOf(target, from); at >= 0; at = folded.indexOf(target, from)) {
    const before = folded[at - 1] || ' ';
    const after = folded[at + target.length] || ' ';
    // Una sigla de la lista ya en mayúsculas (el PAU frente al municipio de Pau) no se toca.
    const original = title.slice(origin[at], origin[at + target.length - 1] + 1);
    const isAcronym = ACRONYMS.has(original) && original === original.toLocaleUpperCase('es');
    if (!isAcronym && !/[\p{L}\p{N}]/u.test(before) && !/[\p{L}\p{N}]/u.test(after)) {
      edges.push([origin[at], origin[at + target.length - 1] + 1]);
    }
    from = at + target.length;
  }
  for (const [a, b] of edges.reverse()) title = title.slice(0, a) + town + title.slice(b);
  return title;
}

/**
 * Títulos de los anuncios oficiales, legibles en un correo: sin mayúsculas
 * sostenidas (los filtros de correo las penalizan y cuestan de leer), sin los
 * guiones bajos de los tablones y cortados por palabras. Las siglas conocidas,
 * los números romanos y los códigos con cifras se quedan como están; el
 * municipio, con su nombre.
 */
export function tidyTitle(raw: string, place = '', max = 120) {
  let title = raw.replace(/\s*_+\s*/g, ' · ').replace(/\s+/g, ' ').replace(/^[\s·]+|[\s·]+$/g, '');
  if (!title) return 'Operación sin título';
  const letters = title.replace(/[^\p{L}]/gu, '');
  const upper = letters.replace(/[^\p{Lu}]/gu, '').length;
  if (letters.length >= 8 && upper / letters.length > 0.6) {
    const words = title.split(' ');
    const catalan = CATALAN.test(raw);
    title = words.map((word, i) => {
      const bare = word.replace(/[^\p{L}]/gu, '');
      if (/\d/.test(word) || ACRONYMS.has(bare) || ROMAN.test(bare)) return word;
      const previous = (words[i - 1] || '').replace(/[^\p{L}]/gu, '').toLocaleLowerCase('es');
      if (/^[VX]$/.test(bare) && BEFORE_ROMAN.has(previous)) return word;
      // La I suelta es romano salvo en títulos en catalán, donde es la conjunción («sector i urbanització»).
      if (bare === 'I' && BEFORE_ROMAN.has(previous) && !catalan) return word;
      return word.toLocaleLowerCase('es');
    }).join(' ');
    // Mayúscula en la primera letra, aunque el título empiece por comillas o paréntesis.
    title = title.replace(/\p{L}/u, char => char.toLocaleUpperCase('es'));
    const town = place.split(',')[0].trim();
    if (town) title = restoreTown(title, town);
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
  // La cartera primero (es lo que la persona sigue de cerca); asunto y vista previa salen del mismo orden.
  const shown = items.map(item => ({...item, title: tidyTitle(item.title, item.place)}))
    .sort((x, y) => Number(y.group === 'Tu cartera') - Number(x.group === 'Tu cartera'));
  const total = shown.length + more;
  const towns = [...new Set(shown.map(item => item.place.split(',')[0].trim()).filter(Boolean))];
  const otherTowns = towns.length - 3;
  const first = shown[0];
  const subject = total === 1 && first
    ? cut(`${first.change}${towns[0] ? ` en ${towns[0]}` : ''}: ${first.title}`, 90)
    : cut(`${plural(total, 'novedad', 'novedades')} en tu radar${towns.length ? `: ${towns.slice(0, 3).join(', ')}${otherTowns > 0 ? ` y ${plural(otherTowns, 'municipio más', 'municipios más')}` : ''}` : ''}`, 90);
  const preheader = first ? cut(`${first.change} · ${first.title}${first.milestone ? ` · ${first.milestone}` : ''}`, 140) : 'Novedades en tu radar';

  const groups = new Map<string, typeof shown>();
  for (const item of shown) {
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
      `${group} (${list.length}):`,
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
