import 'server-only';

import Stripe from 'stripe';
import {adminRpc} from '@/lib/radar-server/admin';
import {effectivePlan, zonesForPlan, type RadarAccount} from '@/lib/radar-server/account';
import {radarOptions} from '@/lib/radar-live';
import {BILLING_INTERVALS, RADAR_PAID_PLANS, RADAR_PLANS, planPrice, type BillingInterval, type RadarPaidPlanId} from '@/lib/radar-plans';
import {INVOICE_FOOTER} from '@/lib/legal';

let client: Stripe | null | undefined;

export function stripeConfigured() {
  return Boolean(process.env.STRIPE_SECRET_KEY);
}

function stripe(): Stripe {
  if (client === undefined) client = process.env.STRIPE_SECRET_KEY ? new Stripe(process.env.STRIPE_SECRET_KEY) : null;
  if (!client) throw new Error('Falta STRIPE_SECRET_KEY.');
  return client;
}

// El precio y el periodo van en la clave: un precio de Stripe no se puede
// cambiar, así que un precio nuevo crea otro (y los suscritos al anterior siguen con el suyo).
const lookupKey = (plan: RadarPaidPlanId, interval: BillingInterval) =>
  `homes_radar_${plan}_${planPrice(RADAR_PLANS[plan], interval)}eur_${interval}`;
type PlanPrices = Record<RadarPaidPlanId, Record<BillingInterval, Stripe.Price>>;
let prices: Promise<PlanPrices> | null = null;

/**
 * Precios mensuales y anuales de cada plan, identificados por lookup_key. Si no
 * existen (primera vez en una cuenta de Stripe), se crean; los dos periodos de un
 * plan comparten producto.
 */
export function planPrices() {
  prices ||= (async () => {
    const api = stripe();
    const keys = RADAR_PAID_PLANS.flatMap(plan => BILLING_INTERVALS.map(interval => lookupKey(plan, interval)));
    const found = await api.prices.list({lookup_keys: keys, active: true, limit: 20});
    const result = {} as PlanPrices;
    for (const plan of RADAR_PAID_PLANS) {
      result[plan] = {} as Record<BillingInterval, Stripe.Price>;
      const existing = BILLING_INTERVALS.map(interval => found.data.find(price => price.lookup_key === lookupKey(plan, interval)));
      let product = existing.find(Boolean)?.product;
      for (const [i, interval] of BILLING_INTERVALS.entries()) {
        if (existing[i]) {
          result[plan][interval] = existing[i]!;
          continue;
        }
        product ||= (await api.products.create({
          name: `Homes Radar · ${RADAR_PLANS[plan].name}`,
          description: RADAR_PLANS[plan].features.join(' · '),
          metadata: {radar_plan: plan},
        })).id;
        result[plan][interval] = await api.prices.create({
          product: typeof product === 'string' ? product : product.id, currency: 'eur',
          unit_amount: planPrice(RADAR_PLANS[plan], interval) * 100,
          recurring: {interval: interval === 'anual' ? 'year' : 'month'}, lookup_key: lookupKey(plan, interval), tax_behavior: 'exclusive',
          metadata: {radar_plan: plan, radar_periodo: interval},
        });
      }
    }
    return result;
  })().catch(error => {
    prices = null;
    throw error;
  });
  return prices;
}

/** IVA español: 21 % sobre el precio (los precios del radar son sin IVA). */
const VAT_PERCENT = 21;
let vatRate: Promise<string> | null = null;

/** Tipo de IVA de las suscripciones. Se busca por metadato y, si no existe, se crea. */
export function vatTaxRate() {
  vatRate ||= (async () => {
    const api = stripe();
    for await (const rate of api.taxRates.list({active: true, limit: 100})) {
      if (rate.metadata?.radar_iva === String(VAT_PERCENT) && !rate.inclusive) return rate.id;
    }
    const rate = await api.taxRates.create({
      display_name: 'IVA', description: `IVA ${VAT_PERCENT} % (España)`, percentage: VAT_PERCENT,
      inclusive: false, country: 'ES', jurisdiction: 'ES', tax_type: 'vat', metadata: {radar_iva: String(VAT_PERCENT)},
    });
    return rate.id;
  })().catch(error => {
    vatRate = null;
    throw error;
  });
  return vatRate;
}

const portalConfigs = new Map<string, Promise<string>>();

/**
 * Configuración del portal de facturación: facturas, datos fiscales, tarjeta,
 * cambio de plan y baja a fin de periodo. Una por dominio (enlaces legales).
 */
function portalConfiguration(origin: string) {
  let config = portalConfigs.get(origin);
  if (!config) {
    config = (async () => {
      const api = stripe();
      const all = await planPrices();
      const version = 'v3';
      for await (const existing of api.billingPortal.configurations.list({active: true, limit: 100})) {
        if (existing.metadata?.radar_origin === origin && existing.metadata?.radar_version === version) return existing.id;
      }
      const created = await api.billingPortal.configurations.create({
        name: `Homes Radar (${origin})`,
        business_profile: {
          headline: 'Homes Urbanismo · Radar: facturas, datos fiscales y plan',
          privacy_policy_url: `${origin}/legal/privacidad`,
          terms_of_service_url: `${origin}/legal/terminos`,
        },
        features: {
          invoice_history: {enabled: true},
          customer_update: {enabled: true, allowed_updates: ['name', 'email', 'address', 'tax_id']},
          payment_method_update: {enabled: true},
          subscription_cancel: {
            enabled: true, mode: 'at_period_end', proration_behavior: 'none',
            cancellation_reason: {enabled: true, options: ['too_expensive', 'missing_features', 'unused', 'switched_service', 'other']},
          },
          subscription_update: {
            // Subir de plan se cobra en el acto (con «create_prorations» la diferencia quedaba
            // pendiente hasta la renovación y no se cobraba si cancelaba antes).
            enabled: true, default_allowed_updates: ['price'], proration_behavior: 'always_invoice',
            products: RADAR_PAID_PLANS.map(plan => {
              const {product} = all[plan].mensual;
              return {product: typeof product === 'string' ? product : product.id, prices: BILLING_INTERVALS.map(interval => all[plan][interval].id)};
            }),
          },
        },
        default_return_url: `${origin}/radar?pago=portal`,
        metadata: {radar_origin: origin, radar_version: version},
      });
      return created.id;
    })().catch(error => {
      portalConfigs.delete(origin);
      throw error;
    });
    portalConfigs.set(origin, config);
  }
  return config;
}

/** Planes anteriores a la tarifa de 2026-11-30, por si queda alguna suscripción con su precio. */
const LEGACY_PLAN: Record<string, RadarPaidPlanId> = {local: 'profesional', profesional: 'profesional', empresa: 'equipo', equipo: 'equipo'};

async function planFromPrice(price: Stripe.Price | undefined): Promise<RadarPaidPlanId | null> {
  if (!price) return null;
  const all = await planPrices();
  return RADAR_PAID_PLANS.find(plan => BILLING_INTERVALS.some(interval => all[plan][interval].id === price.id))
    || LEGACY_PLAN[price.metadata?.radar_plan || ''] || null;
}

const STATUS: Partial<Record<Stripe.Subscription.Status, RadarAccount['estado']>> = {
  active: 'activa', trialing: 'prueba', past_due: 'impago', unpaid: 'impago',
  canceled: 'cancelada', incomplete_expired: 'cancelada', paused: 'impago',
};

/** Días que se mantiene el plan mientras Stripe reintenta un cobro fallido (como sus reintentos). */
const PAYMENT_GRACE_DAYS = 14;

/** Copia el estado de una suscripción de Stripe en la cuenta del radar. */
export async function syncSubscription(userId: string, subscription: Stripe.Subscription) {
  const item = subscription.items.data[0] as (Stripe.SubscriptionItem & {current_period_end?: number; current_period_start?: number}) | undefined;
  const plan = await planFromPrice(item?.price);
  const legacy = subscription as Stripe.Subscription & {current_period_end?: number; current_period_start?: number};
  const start = item?.current_period_start ?? legacy.current_period_start;
  const now = Math.floor(Date.now() / 1000);
  // El periodo de una renovación fallida no está pagado: el acceso no puede durar hasta su final.
  //  - past_due (Stripe reintenta): unos días de gracia desde el inicio del periodo impagado;
  //  - unpaid / paused, o cancelada por impago: se acaba ya.
  const unpaidNow = ['unpaid', 'paused'].includes(subscription.status)
    || (subscription.status === 'canceled' && subscription.cancellation_details?.reason === 'payment_failed');
  // La gracia cuenta desde la factura que falló (no desde el inicio del periodo, que puede estar pagado).
  // Se mira la renovación impagada más antigua (no la última factura: un cambio de plan posterior
  // no puede alargar el acceso). Sin renovación pendiente, el periodo actual está pagado.
  let grace: number | null = null;
  if (subscription.status === 'past_due') {
    grace = (start ?? now) + PAYMENT_GRACE_DAYS * 86400;
    const open = await stripe().invoices.list({subscription: subscription.id, status: 'open', limit: 20}).catch(() => null);
    if (open) {
      const renewals = open.data.filter(invoice => invoice.billing_reason === 'subscription_cycle').map(invoice => invoice.created);
      grace = renewals.length ? Math.min(...renewals) + PAYMENT_GRACE_DAYS * 86400 : null;
    }
  }
  const periodEnd = unpaidNow ? (subscription.ended_at ?? now)
    : grace ?? item?.current_period_end ?? legacy.current_period_end;
  const estado = STATUS[subscription.status];
  if (subscription.status === 'incomplete') return;
  const updated = await adminRpc<RadarAccount>('radar_cuenta_suscripcion', {p_user: userId, p: {
    ...(plan ? {plan} : {}),
    ...(estado ? {estado} : {}),
    periodoFin: periodEnd ? new Date(periodEnd * 1000).toISOString() : null,
    stripeCustomerId: typeof subscription.customer === 'string' ? subscription.customer : subscription.customer.id,
    stripeSubscriptionId: subscription.status === 'canceled' ? null : subscription.id,
    // La base ignora una suscripción que no es la guardada (p. ej. un webhook tardío
    // o un enlace de pago antiguo de una suscripción ya cancelada).
    suscripcion: subscription.id,
  }});
  return updated ? adaptZones(userId, updated) : updated;
}

/**
 * Al subir de un plan por municipio a uno por provincias, convierte los
 * municipios elegidos en sus provincias para no pedirle la zona otra vez.
 */
async function adaptZones(userId: string, account: RadarAccount) {
  const plan = effectivePlan(account);
  if (plan.zone.type !== 'provincia' || zonesForPlan(plan, account.zonas).length) return account;
  const towns = account.zonas.filter(zone => zone.type === 'municipio').map(zone => zone.value);
  if (!towns.length) return account;
  const info = await radarOptions().catch(() => null);
  const provinces = [...new Set(towns.flatMap(slug => info?.municipalities.find(m => m.slug === slug)?.province || []))].slice(0, plan.zone.max);
  if (!provinces.length) return account;
  return adminRpc<RadarAccount>('radar_cuenta_preferencias', {p_user: userId, p: {
    zonas: [...provinces.map(value => ({type: 'provincia', value})), ...account.zonas],
  }});
}

async function customerFor(account: RadarAccount) {
  if (account.stripeCustomerId) return account.stripeCustomerId;
  const customer = await stripe().customers.create({
    email: account.email, preferred_locales: ['es'], metadata: {radar_user: account.userId},
    invoice_settings: {footer: INVOICE_FOOTER},
  });
  await adminRpc('radar_cuenta_suscripcion', {p_user: account.userId, p: {stripeCustomerId: customer.id}});
  return customer.id;
}

/**
 * Cambia a un plan de pago. Con suscripción activa se cambia el precio en el
 * acto (con prorrateo); si no, abre el checkout de Stripe con 14 días de prueba.
 */
export async function startPlan(account: RadarAccount, plan: RadarPaidPlanId, interval: BillingInterval, origin: string): Promise<{url: string} | {changed: true} | {error: string}> {
  const api = stripe();
  const [price, vat] = await Promise.all([planPrices().then(all => all[plan][interval]), vatTaxRate()]);
  // Una sola suscripción por cliente: si ya hay una en curso (aunque la cuenta no la
  // tenga guardada, p. ej. otra pestaña), se cambia esa en vez de abrir otro pago.
  const customerId = account.stripeCustomerId;
  const live = account.stripeSubscriptionId ? await api.subscriptions.retrieve(account.stripeSubscriptionId)
    : customerId ? (await api.subscriptions.list({customer: customerId, status: 'all', limit: 20})).data
      .find(item => ['active', 'trialing', 'past_due'].includes(item.status)) ?? null
    : null;
  if (live) {
    const current = live;
    if (['past_due', 'unpaid', 'paused'].includes(current.status)) {
      // Con un pago pendiente no se cambia de plan: primero hay que pagar desde Facturación.
      return {error: 'Tienes un pago pendiente. Actualiza la tarjeta en «Facturación y facturas» y después cambia de plan.'};
    }
    if (!['canceled', 'incomplete_expired'].includes(current.status)) {
      // El cambio de precio solo se aplica si el cobro de la diferencia sale bien: si la tarjeta
      // falla o pide verificación, el cliente se queda en su plan pagado (no pasa a impago).
      const updated = await api.subscriptions.update(current.id, {
        items: [{id: current.items.data[0].id, price: price.id}],
        proration_behavior: 'always_invoice',
        payment_behavior: 'pending_if_incomplete',
        expand: ['latest_invoice'],
      });
      if (updated.pending_update) {
        // Falta el pago (tarjeta rechazada o verificación del banco): se manda a pagarlo.
        const invoice = updated.latest_invoice && typeof updated.latest_invoice !== 'string' ? updated.latest_invoice : null;
        if (invoice?.hosted_invoice_url) return {url: invoice.hosted_invoice_url};
        return {error: 'El banco no ha aceptado el cobro del cambio de plan. Revisa la tarjeta en «Facturación y facturas».'};
      }
      // Cambio hecho: IVA y reactivación (si había pedido la baja) por separado, porque un
      // cambio «pendiente» solo admite precio y prorrateo.
      const final = await api.subscriptions.update(current.id, {cancel_at_period_end: false, default_tax_rates: [vat]});
      await syncSubscription(account.userId, final);
      return {changed: true};
    }
  }
  const customer = await customerFor(account);
  // Un pago a medias en otra pestaña se anula: así no quedan dos suscripciones con dos pruebas.
  for await (const open of api.checkout.sessions.list({customer, status: 'open', limit: 20})) {
    await api.checkout.sessions.expire(open.id).catch(() => undefined);
  }
  // La prueba de 14 días es una por cliente: también cuenta una cuenta anterior con el mismo
  // correo (borrada y vuelta a crear), que en Stripe es otro cliente.
  const sameEmail = (await api.customers.list({email: account.email, limit: 10})).data.map(item => item.id);
  const hadSubscription = async (id: string) => (await api.subscriptions.list({customer: id, status: 'all', limit: 1})).data.length > 0;
  const previous = {data: (await Promise.all([...new Set([customer, ...sameEmail])].map(hadSubscription))).filter(Boolean)};
  const session = await api.checkout.sessions.create({
    mode: 'subscription',
    customer,
    client_reference_id: account.userId,
    line_items: [{price: price.id, quantity: 1}],
    subscription_data: {
      trial_period_days: previous.data.length ? undefined : 14,
      default_tax_rates: [vat],
      metadata: {radar_user: account.userId, radar_plan: plan, radar_periodo: interval},
    },
    allow_promotion_codes: true,
    // Factura completa: dirección de facturación y NIF/CIF con razón social.
    billing_address_collection: 'required',
    tax_id_collection: {enabled: true, required: 'if_supported'},
    customer_update: {address: 'auto', name: 'auto'},
    custom_text: {
      submit: {message: `Precio sin IVA; se añade el ${VAT_PERCENT} % de IVA en la factura. Al suscribirte aceptas los [Términos de suscripción](${origin}/legal/terminos) y la [Política de privacidad](${origin}/legal/privacidad).`},
    },
    locale: 'es',
    success_url: `${origin}/radar?pago=ok&session_id={CHECKOUT_SESSION_ID}`,
    cancel_url: `${origin}/radar?pago=cancelado`,
  });
  return {url: session.url!};
}

/** Tras volver del checkout: confirma la sesión y sincroniza sin esperar al webhook. */
export async function confirmCheckout(account: RadarAccount, sessionId: string) {
  const session = await stripe().checkout.sessions.retrieve(sessionId, {expand: ['subscription']});
  if (session.client_reference_id !== account.userId) throw new Error('La sesión de pago no pertenece a esta cuenta.');
  if (session.subscription && typeof session.subscription !== 'string') return syncSubscription(account.userId, session.subscription);
  return null;
}

/** Vuelve a leer la suscripción (p. ej. al volver del portal de facturación). */
export async function refreshSubscription(account: RadarAccount) {
  if (!account.stripeSubscriptionId) return null;
  return syncSubscription(account.userId, await stripe().subscriptions.retrieve(account.stripeSubscriptionId));
}

export async function billingPortal(account: RadarAccount, origin: string) {
  const session = await stripe().billingPortal.sessions.create({
    customer: await customerFor(account),
    configuration: await portalConfiguration(origin),
    return_url: `${origin}/radar?pago=portal`,
    locale: 'es',
  });
  return session.url;
}

/** Suscripción a la que pertenece una factura (cambió de sitio en la API 2025-03). */
function invoiceSubscription(invoice: Stripe.Invoice) {
  const legacy = (invoice as Stripe.Invoice & {subscription?: string | Stripe.Subscription | null}).subscription;
  const ref = invoice.parent?.subscription_details?.subscription ?? legacy;
  return ref ? (typeof ref === 'string' ? ref : ref.id) : null;
}

/** Eventos que cambian el estado de la cuenta. Todos se resuelven releyendo la suscripción. */
export const WEBHOOK_EVENTS = [
  'checkout.session.completed',
  'customer.subscription.created', 'customer.subscription.updated', 'customer.subscription.deleted',
  'customer.subscription.paused', 'customer.subscription.resumed', 'customer.subscription.trial_will_end',
  'invoice.paid', 'invoice.payment_failed', 'invoice.payment_action_required',
] as const;

/**
 * Webhook de Stripe: alta (checkout), prueba, renovación (invoice.paid),
 * impago (invoice.payment_failed → past_due/unpaid), cambio de plan y baja.
 * Se relee la suscripción en Stripe en vez de fiarse del objeto del evento,
 * porque los eventos pueden llegar desordenados o repetidos.
 */
export async function handleWebhook(payload: string, signature: string) {
  const secret = process.env.STRIPE_WEBHOOK_SECRET;
  if (!secret) throw new Error('Falta STRIPE_WEBHOOK_SECRET.');
  const api = stripe();
  const event = api.webhooks.constructEvent(payload, signature, secret);
  let subscriptionId: string | null = null;
  let userId: string | null = null;
  if (event.type === 'checkout.session.completed') {
    const session = event.data.object;
    userId = session.client_reference_id;
    subscriptionId = typeof session.subscription === 'string' ? session.subscription : session.subscription?.id ?? null;
  } else if (event.type.startsWith('customer.subscription.')) {
    subscriptionId = (event.data.object as Stripe.Subscription).id;
  } else if (event.type.startsWith('invoice.')) {
    subscriptionId = invoiceSubscription(event.data.object as Stripe.Invoice);
  }
  if (!subscriptionId) return event.type;
  const subscription = await api.subscriptions.retrieve(subscriptionId);
  if (!userId) {
    const customer = typeof subscription.customer === 'string' ? subscription.customer : subscription.customer.id;
    userId = await adminRpc<string | null>('radar_cuenta_por_cliente', {p_customer: customer});
  }
  if (userId) await syncSubscription(userId, subscription);
  return event.type;
}

/**
 * Cancela en el acto la suscripción de una cuenta (al borrarla). Sin prorrateo
 * ni reembolso; las facturas emitidas se conservan en Stripe. Si ya estaba
 * cancelada o no existe, no hace nada.
 */
export async function cancelSubscription(account: RadarAccount) {
  if (!account.stripeSubscriptionId) return null;
  const api = stripe();
  const current = await api.subscriptions.retrieve(account.stripeSubscriptionId).catch(error => {
    if ((error as {code?: string})?.code === 'resource_missing') return null;
    throw error;
  });
  if (!current || ['canceled', 'incomplete_expired'].includes(current.status)) return current?.status || null;
  return (await api.subscriptions.cancel(current.id)).status;
}
