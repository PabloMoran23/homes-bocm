import 'server-only';

import type {RadarMail} from '@/lib/radar-server/mail';

const INK = '#2a2622';
const MUTED = '#6a6158';
const ACCENT = '#1f4f53';
const PAPER = '#f7f3eb';

function escape(value: string) {
  return value.replace(/[&<>"']/g, char => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[char]!));
}

function layout(title: string, body: string, footer: string, brand = 'Homes Radar') {
  return `<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>${escape(title)}</title></head>
<body style="margin:0;background:${PAPER};font-family:-apple-system,Segoe UI,Helvetica,Arial,sans-serif;color:${INK}">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:${PAPER};padding:28px 12px"><tr><td align="center">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:600px;background:#fffdf8;border-radius:16px;border:1px solid #e6dfd2">
<tr><td style="padding:22px 28px 6px;font-size:12px;letter-spacing:.14em;text-transform:uppercase;color:${ACCENT};font-weight:700">● ${escape(brand)}</td></tr>
<tr><td style="padding:6px 28px 26px">${body}</td></tr>
</table>
<p style="max-width:600px;margin:14px auto 0;font-size:12px;line-height:1.5;color:${MUTED}">${footer}</p>
</td></tr></table></body></html>`;
}

type AccountMailKind = 'signup' | 'recovery' | 'existing' | 'activate';

const ACCOUNT_COPY: Record<AccountMailKind, {subject: string; title: string; text: string; button: string; note: string}> = {
  signup: {
    subject: 'Confirma tu correo en Homes Urbanismo', title: 'Confirma tu correo',
    text: 'Pulsa el botón para activar tu cuenta de Homes Urbanismo. El enlace solo sirve una vez.',
    button: 'Activar mi cuenta', note: 'Si no has creado esta cuenta, ignora este correo.',
  },
  recovery: {
    subject: 'Elige tu contraseña de Homes Urbanismo', title: 'Elige una contraseña nueva',
    text: 'Pulsa el botón para poner una contraseña nueva. El enlace solo sirve una vez.',
    button: 'Elegir contraseña', note: 'Si no lo has pedido tú, ignora este correo: tu contraseña no cambia.',
  },
  activate: {
    subject: 'Termina de crear tu cuenta de Homes Urbanismo', title: 'Termina de crear tu cuenta',
    text: 'Ya habías empezado a crear una cuenta con este correo. Pulsa el botón para activarla y elegir tu contraseña. El enlace solo sirve una vez.',
    button: 'Activar y elegir contraseña', note: 'Si no has sido tú, ignora este correo: no se activa nada.',
  },
  existing: {
    subject: 'Ya tienes cuenta en Homes Urbanismo', title: 'Ya tienes una cuenta con este correo',
    text: 'Alguien (probablemente tú) ha intentado registrarse con este correo, que ya tiene cuenta. Si no recuerdas la contraseña o nunca pusiste una, elige una ahora:',
    button: 'Elegir contraseña', note: 'Si no has sido tú, ignora este correo: tu cuenta sigue igual.',
  },
};

/** Correos de cuenta (confirmación de alta, recuperación, alta con correo ya registrado). */
export function accountMail(kind: AccountMailKind, to: string, link: string): RadarMail {
  const copy = ACCOUNT_COPY[kind];
  const html = layout(copy.subject, `
<h1 style="margin:0 0 12px;font-size:22px;line-height:1.25">${escape(copy.title)}</h1>
<p style="margin:0 0 20px;font-size:15px;line-height:1.55;color:${MUTED}">${escape(copy.text)}</p>
<p style="margin:0 0 22px"><a href="${escape(link)}" style="display:inline-block;background:${ACCENT};color:#fffdf8;text-decoration:none;font-weight:600;padding:12px 22px;border-radius:999px">${escape(copy.button)}</a></p>
<p style="margin:0 0 10px;font-size:13px;line-height:1.5;color:${MUTED}">Si el botón no funciona, copia este enlace en el navegador:<br><a href="${escape(link)}" style="color:${MUTED};word-break:break-all">${escape(link)}</a></p>
<p style="margin:0 0 10px;font-size:13px;line-height:1.5;color:${MUTED}">Si has pedido varios correos, usa el más reciente: los anteriores dejan de valer.</p>
<p style="margin:0;font-size:13px;color:${MUTED}">${escape(copy.note)}</p>`,
  'Homes Urbanismo · info@homes-urbanismo.es', 'Homes Urbanismo');
  return {to, subject: copy.subject, html, text: `${copy.text}\n${link}\n\n${copy.note}`};
}

/** Invitación a un equipo del radar. El enlace lleva al radar; la persona entra o crea cuenta con ese correo. */
export function teamInviteMail(to: string, ownerEmail: string, link: string): RadarMail {
  const subject = `${ownerEmail} te invita a su equipo en Homes Radar`;
  const text = `${ownerEmail} te ha añadido a su equipo en Homes Radar. Entra o crea tu cuenta con este correo (${to}) y tendrás su plan: avisos, filtros y fichas completas.`;
  const html = layout(subject, `
<h1 style="margin:0 0 12px;font-size:22px;line-height:1.25">Te han invitado a un equipo</h1>
<p style="margin:0 0 20px;font-size:15px;line-height:1.55;color:${MUTED}">${escape(text)}</p>
<p style="margin:0 0 22px"><a href="${escape(link)}" style="display:inline-block;background:${ACCENT};color:#fffdf8;text-decoration:none;font-weight:600;padding:12px 22px;border-radius:999px">Abrir el radar</a></p>
<p style="margin:0 0 10px;font-size:13px;line-height:1.5;color:${MUTED}">Si el botón no funciona, copia este enlace en el navegador:<br><a href="${escape(link)}" style="color:${MUTED};word-break:break-all">${escape(link)}</a></p>
<p style="margin:0;font-size:13px;color:${MUTED}">Tu cartera, tus búsquedas y tus avisos son tuyos: el equipo solo comparte el plan. Si no conoces a quien te invita, ignora este correo.</p>`,
  'Homes Urbanismo · info@homes-urbanismo.es', 'Homes Radar');
  return {to, subject, html, text: `${text}\n${link}`};
}

export type DigestItem = {
  title: string; place: string; change: string; milestone: string | null; reason: string; url: string; facts: string[];
};

/**
 * Resumen de avisos. `oneClickUrl` es la baja en un clic (POST) que Gmail ofrece
 * junto al remitente; `unsubscribeUrl` la página con botón del pie del correo.
 */
export function digestMail(to: string, items: DigestItem[], appUrl: string, unsubscribeUrl: string, frequency: string, oneClickUrl?: string, more = 0): RadarMail {
  const subject = items.length === 1
    ? `Homes Radar · ${items[0].change}: ${items[0].title}`.slice(0, 140)
    : `Homes Radar · ${items.length} cambios en tus operaciones y búsquedas`;
  const rows = items.map(item => `
<tr><td style="padding:14px 0;border-top:1px solid #ece5d8">
<div style="font-size:12px;color:#8a5a1c;font-weight:700">${escape(item.change)} <span style="color:${MUTED};font-weight:500">· ${escape(item.place)}</span></div>
<a href="${escape(item.url)}" style="display:block;margin:4px 0;font-size:16px;font-weight:650;color:${INK};text-decoration:none;line-height:1.3">${escape(item.title)}</a>
${item.facts.length ? `<div style="font-size:13px;color:${INK}">${item.facts.map(escape).join(' · ')}</div>` : ''}
${item.milestone ? `<div style="font-size:13px;color:${MUTED}">${escape(item.milestone)}</div>` : ''}
<div style="margin-top:4px;font-size:12px;color:${MUTED}">${escape(item.reason)}</div>
</td></tr>`).join('');
  const moreRow = more > 0 ? `
<tr><td style="padding:14px 0;border-top:1px solid #ece5d8;font-size:14px;color:${MUTED}">Y ${more} ${more === 1 ? 'cambio más' : 'cambios más'}: <a href="${escape(appUrl)}" style="color:${ACCENT};font-weight:600">míralos en el radar</a>.</td></tr>` : '';
  const html = layout(subject, `
<h1 style="margin:0 0 6px;font-size:22px;line-height:1.25">${items.length === 1 ? 'Hay un cambio' : `Hay ${items.length} cambios`} en lo que sigues</h1>
<p style="margin:0 0 10px;font-size:14px;color:${MUTED}">Detectados en boletines, sedes municipales e investigación de Homes.</p>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0">${rows}${moreRow}</table>
<p style="margin:20px 0 0"><a href="${escape(appUrl)}" style="display:inline-block;background:${ACCENT};color:#fffdf8;text-decoration:none;font-weight:600;padding:11px 20px;border-radius:999px">Abrir el radar</a></p>`,
  `Recibes este correo porque tienes avisos activos en Homes Radar (${escape(frequency.toLowerCase())}). <a href="${escape(unsubscribeUrl)}" style="color:${MUTED}">Dejar de recibir avisos</a>.`);
  const text = [
    `${items.length} cambios en Homes Radar`, '',
    ...items.map(item => `- ${item.change} · ${item.title} (${item.place})\n  ${[...item.facts, item.milestone].filter(Boolean).join(' · ')}\n  ${item.reason}\n  ${item.url}`),
    '', `Abrir el radar: ${appUrl}`, `Dejar de recibir avisos: ${unsubscribeUrl}`,
  ].join('\n');
  const headers = oneClickUrl ? {'List-Unsubscribe': `<${oneClickUrl}>`, 'List-Unsubscribe-Post': 'List-Unsubscribe=One-Click'} : undefined;
  return {to, subject, html, text, headers};
}
