// Plantillas de correo del radar: títulos legibles, asuntos cortos y concretos,
// versión de texto coherente, baja en un clic y remitente identificable.
// `--html salida.html` guarda además el resumen de ejemplo para verlo.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {register} from 'node:module';

register(new URL('./radar-test-loader.mjs', import.meta.url).href, import.meta.url);
const {tidyTitle, digestMail, accountMail, teamInviteMail} = await import('../lib/radar-server/emails.ts');

// ---- Títulos: mayúsculas sostenidas, guiones bajos y cortes.
assert.equal(
  tidyTitle('LICITACIÓN OBRAS DE RENOVACIÓN DE ACERAS Y REDES URBANAS, 3ª FASE, EN VILLASUR DE HERREROS', 'Villasur de Herreros, Burgos'),
  'Licitación obras de renovación de aceras y redes urbanas, 3ª fase, en Villasur de Herreros',
);
assert.equal(tidyTitle('ANUNCIO PRESA REVERSIBLE', 'Trespaderne, Burgos'), 'Anuncio presa reversible');
assert.equal(tidyTitle('EDICTO OM 64-26 PROYECTO DE INSTALACION', 'Conil'), 'Edicto OM 64-26 proyecto de instalacion');
assert.equal(tidyTitle('Primera ocupación · Carrer Camí Ral 196', 'Tordera'), 'Primera ocupación · Carrer Camí Ral 196');
const long = tidyTitle('ANUNCIO _ Instalación de una nueva reactancia (REA-1) de 150 MVAr y el equipamiento de su correspondiente posición de 400 kV, 50 kA, ubicada en la calle 4, posición 24 _ RED ELECTR', 'Morella');
assert.ok(long.startsWith('ANUNCIO · Instalación de una nueva reactancia'), long);
assert.ok(long.length <= 120 && long.endsWith('…'), long);
assert.ok(!long.includes('_'));
assert.equal(tidyTitle('   ', ''), 'Operación sin título');
// Municipio solo como palabra entera, sin depender de tildes ni apóstrofos.
assert.equal(tidyTitle('APROBACIÓN DEFINITIVA SESIÓN PLENA DEL AYUNTAMIENTO', 'Lena, Asturias'), 'Aprobación definitiva sesión plena del ayuntamiento');
assert.equal(tidyTitle('OBRAS EN L’HOSPITALET DE LLOBREGAT', "L'Hospitalet de Llobregat, Barcelona"), "Obras en L'Hospitalet de Llobregat");
assert.equal(tidyTitle('REHABILITACION MURALLA DE AVILA', 'Ávila'), 'Rehabilitacion muralla de Ávila');
assert.equal(tidyTitle('CALLE DEL PRECIO $1 EN TORO', 'Toro'), 'Calle del precio $1 en Toro');
// Siglas conocidas se quedan; palabras cortas corrientes, en minúsculas.
assert.equal(tidyTitle('MODIFICACIÓN PUNTUAL DEL PGOU DE ALCOBENDAS', 'Alcobendas'), 'Modificación puntual del PGOU de Alcobendas');
assert.equal(tidyTitle('LICENCIA OBRAS CALLE SAN JUAN SOBRE SU PARCELA', 'Madrid'), 'Licencia obras calle san juan sobre su parcela');
assert.equal(tidyTitle('PROXECTO DE URBANIZACIÓN DA RÚA DO MAR', 'Vigo'), 'Proxecto de urbanización da rúa do mar');
assert.equal(tidyTitle('PLAN PARCIAL SECTOR III FASE II', 'Getafe'), 'Plan parcial sector III fase II');
assert.equal(tidyTitle('PLAN ESPECIAL FASE I SECTOR V', 'Getafe'), 'Plan especial fase I sector V');
assert.equal(tidyTitle('URBANIZACIÓN DE LA FASE I DEL SECTOR V', 'Getafe'), 'Urbanización de la fase I del sector V');
assert.equal(tidyTitle('OBRAS DE LA FASE I, SECTOR NORTE', 'Getafe'), 'Obras de la fase I, sector norte');
assert.equal(tidyTitle('PROYECTO DE URBANIZACIÓN FASE I', 'Getafe'), 'Proyecto de urbanización fase I');
assert.equal(tidyTitle('MODIFICACIÓ DEL SECTOR I URBANITZACIÓ', 'Girona'), 'Modificació del sector i urbanització');
assert.equal(tidyTitle('APROVACIÓ DEL PROJECTE DE LA ZONA I PARCEL·LA', 'Girona'), 'Aprovació del projecte de la zona i parcel·la');
assert.equal(tidyTitle('PROYECTO DE URBANIZACIÓN DEL SECTOR I EN EL TÉRMINO MUNICIPAL', 'Getafe'), 'Proyecto de urbanización del sector I en el término municipal');
assert.equal(tidyTitle('URBANIZACIÓN FASE I POR EL SISTEMA DE COMPENSACIÓN', 'Getafe'), 'Urbanización fase I por el sistema de compensación');
assert.equal(tidyTitle('SECTOR I (NORTE) URBANIZACIÓN', 'Getafe'), 'Sector I (norte) urbanización');
assert.equal(tidyTitle('ANUNCIO _ MODIFICACIÓN PUNTUAL PLAN PARCIAL SECTOR I _ APROBACIÓN INICIAL', 'Getafe'), 'Anuncio · modificación puntual plan parcial sector I · aprobación inicial');
assert.equal(tidyTitle("MODIFICACIÓN PUNTUAL DEL PLAN PARCIAL SECTOR I DE L'ELIANA", "L'Eliana, Valencia"), "Modificación puntual del plan parcial sector I de L'Eliana");
assert.equal(tidyTitle('PROYECTO DE REPARCELACIÓN DEL SECTOR I DE ELS POBLETS', 'Els Poblets, Alicante'), 'Proyecto de reparcelación del sector I de Els Poblets');
assert.equal(tidyTitle("LLICÈNCIA D'OBRES I REFORMA DEL PLA", 'Vic'), "Llicència d'obres i reforma del pla");
assert.equal(tidyTitle('«PROYECTO DE URBANIZACIÓN»', 'Getafe'), '«Proyecto de urbanización»');
// Ambiguo (sigla y municipio se escriben igual): mejor una sigla de más que perder la sigla.
assert.equal(tidyTitle('MODIFICACIÓN DEL PAU DE PAU', 'Pau, Girona'), 'Modificación del PAU de PAU');

// ---- Resumen de varios avisos.
const item = (title, place, group = 'Tu búsqueda «Todas las novedades»') => ({
  title, place, change: 'Nueva operación', milestone: 'Anuncio en el tablón municipal · 27 nov 2026',
  reason: 'Coincide con tu búsqueda «Todas las novedades»', group, url: 'https://homes-urbanismo.es/radar?o=x&y=<1>', facts: [],
});
const items = [
  item('ANUNCIO PRESA REVERSIBLE', 'Trespaderne, Burgos'),
  item('Primera ocupación · Carrer Camí Ral 196', 'Tordera, Barcelona'),
  item('BOCYL-D-26112026-229-30 Correccion Errores PN Palacio Alcantara', 'Soria'),
  item('LICITACIÓN OBRAS DE RENOVACIÓN DE ACERAS Y REDES URBANAS, 3ª FASE, EN VILLASUR DE HERREROS', 'Villasur de Herreros, Burgos', 'Tu cartera'),
];
const digest = digestMail('a@example.com', items, 'https://homes-urbanismo.es/radar', 'https://homes-urbanismo.es/radar/baja?t=1', 'Resumen diario', 'https://homes-urbanismo.es/api/radar/avisos/baja?t=1', 3);
assert.equal(digest.subject, '7 novedades en tu radar: Villasur de Herreros, Trespaderne, Tordera y 1 municipio más');
assert.ok(digest.subject.length <= 90);
assert.ok(!/[A-ZÁÉÍÓÚÑ]{6,}/.test(digest.subject), 'sin palabras en mayúsculas en el asunto');
assert.deepEqual(digest.headers, {'List-Unsubscribe': '<https://homes-urbanismo.es/api/radar/avisos/baja?t=1>', 'List-Unsubscribe-Post': 'List-Unsubscribe=One-Click'});
assert.ok(digest.html.includes('Tienes 7 novedades'));
assert.ok(digest.html.includes('Tu cartera · 1') && digest.html.includes('Tu búsqueda «Todas las novedades» · 3'));
assert.ok(digest.html.includes('Y 3 novedades más'));
assert.ok(digest.html.includes('x&amp;y=&lt;1&gt;'), 'URL escapada');
assert.ok(digest.html.includes('TAPSIA 2005 SL') && digest.html.includes('Paseo de la Habana'));
assert.ok(digest.html.includes('dejar de recibir avisos'));
assert.ok(digest.html.includes('display:none'), 'texto de vista previa');
assert.ok(digest.text.startsWith('Tienes 7 novedades en Homes Radar'));
assert.ok(digest.text.includes('Dejar de recibir avisos: https://homes-urbanismo.es/radar/baja?t=1'));
assert.ok(digest.text.includes('TAPSIA 2005 SL'));
assert.ok(!/<(a|td|p|div)[ >]/.test(digest.text), 'el texto plano no lleva HTML');

// ---- Un solo aviso: asunto con el cambio, el sitio y el título.
// «y N más» cuenta municipios: tres avisos en el mismo sitio no suman sitios.
const same = digestMail('a@example.com', [items[1], items[1], items[1]], 'https://homes-urbanismo.es/radar', 'https://u', 'Resumen diario');
assert.equal(same.subject, '3 novedades en tu radar: Tordera');
// Asunto y vista previa salen de lo primero del cuerpo (la cartera).
assert.ok(digest.html.indexOf('Tu cartera') < digest.html.indexOf('Tu búsqueda'));
assert.ok(digest.html.includes('display:none;max-height:0;overflow:hidden;opacity:0;color:transparent">Nueva operación · Licitación'));
assert.ok(digest.text.includes('Tu cartera (1):') && !digest.text.includes('TU CARTERA'));
const one = digestMail('a@example.com', [items[1]], 'https://homes-urbanismo.es/radar', 'https://u', 'Resumen semanal');
assert.equal(one.subject, 'Nueva operación en Tordera: Primera ocupación · Carrer Camí Ral 196');
assert.ok(one.html.includes('Tienes una novedad'));
assert.ok(one.text.startsWith('Tienes una novedad en Homes Radar'));
assert.equal(one.headers, undefined);

// ---- Cuenta e invitación.
for (const kind of ['signup', 'recovery', 'existing', 'activate']) {
  const mail = accountMail(kind, 'a@example.com', 'https://homes-urbanismo.es/auth?t=1&x=2');
  assert.ok(mail.subject.endsWith('· Homes Urbanismo'), mail.subject);
  assert.ok(mail.text.includes('https://homes-urbanismo.es/auth?t=1&x=2'));
  assert.ok(mail.html.includes('t=1&amp;x=2'));
  assert.ok(mail.html.includes('TAPSIA 2005 SL') && mail.text.includes('TAPSIA 2005 SL'));
}
const invite = teamInviteMail('b@example.com', 'jefa@example.com', 'https://homes-urbanismo.es/radar');
assert.ok(!invite.subject.includes('@'), 'sin direcciones en el asunto');
assert.ok(invite.text.includes('jefa@example.com') && invite.text.includes('b@example.com'));

const out = process.argv.indexOf('--html');
if (out > 0) fs.writeFileSync(process.argv[out + 1], digest.html);
console.log('Correos del radar: títulos, asuntos, texto plano, baja en un clic y remitente OK.');

// ---- Enlaces de los correos: marca para la analítica y, por aviso, para anotar el clic.
process.env.CRON_SECRET = 'secreto-de-prueba';
const {emailLink} = await import('../lib/radar-server/alerts.ts');
const {signAviso, verifyAviso} = await import('../lib/radar-server/email-link.ts');
assert.equal(emailLink('https://homes-urbanismo.es'), 'https://homes-urbanismo.es/radar?via=aviso');
const linked = new URL(emailLink('https://homes-urbanismo.es', 'cat-1 2', 42));
assert.equal(linked.searchParams.get('o'), 'cat-1 2');
assert.equal(linked.searchParams.get('via'), 'aviso');
assert.equal(linked.searchParams.get('a'), '42');
assert.ok(verifyAviso(42, linked.searchParams.get('t')));
assert.ok(!verifyAviso(43, linked.searchParams.get('t')), 'la firma es de ese aviso');
assert.ok(!verifyAviso(42, 'x'.repeat(22)));
assert.equal(verifyAviso(42, 'ñ'.repeat(22)), false, 'caracteres no ASCII: rechazo, sin excepción');
assert.ok(!linked.search.includes('baja'), 'sin el token de baja en los enlaces');
assert.equal(emailLink('https://homes-urbanismo.es', 'x'), 'https://homes-urbanismo.es/radar?o=x&via=aviso');
delete process.env.CRON_SECRET;
assert.equal(signAviso(42), null, 'sin secreto no se firma');
const {sanitizeAnalyticsBatch} = await import('../lib/analytics-validation.ts');
const uuid = '0f0e0d0c-0000-4000-8000-000000000000';
assert.ok(sanitizeAnalyticsBatch({events: [{id: uuid, session: uuid, page: uuid, name: 'page_view', path: '/radar', source: 'correo', at: Date.now(), props: {}}]}));
assert.equal(sanitizeAnalyticsBatch({events: [{id: uuid, session: uuid, page: uuid, name: 'page_view', path: '/radar', source: 'boletin', at: Date.now(), props: {}}]}), null);
console.log('Enlaces de correo y origen «correo» en la analítica OK.');
