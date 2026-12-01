# Cobro del radar con Stripe: cómo pasar a real

Estado a 2026-11-30: el cobro está listo y probado en **modo test**. El acceso abierto sigue activo (toda cuenta con sesión tiene el plan Equipo) hasta que se cierre (paso 6).

Código: `web/lib/radar-server/stripe.ts`, `web/app/api/radar/pago/route.ts` (checkout, confirmación, portal) y `web/app/api/radar/stripe/route.ts` (webhook). Planes y precios: `web/lib/radar-plans.ts`. Datos del titular: `web/lib/legal.ts`.

## Qué hace hoy

- **Precios:** se buscan por `lookup_key` (`homes_radar_<plan>_<precio>eur_mensual`) y se crean solos la primera vez en cada cuenta de Stripe, también en la cuenta live.
- **IVA:** 21 % fijo, sin Stripe Tax. Un tax rate «IVA 21 %» (metadato `radar_iva=21`) se crea solo y se aplica a todas las suscripciones. Los precios son sin IVA.
- **Checkout:** pide la dirección de facturación y el NIF/CIF con la razón social (obligatorio), y muestra el enlace a los términos y la privacidad. La prueba de 14 días solo se da a clientes sin suscripciones anteriores.
- **Facturas:** las crea Stripe con cada cobro. Llevan el NIF del cliente, el IVA desglosado y un pie con los datos de TAPSIA 2005 SL (NIF, domicilio, Registro Mercantil).
- **Portal de facturación:** se crea solo una configuración por dominio, con historial de facturas, cambio de datos fiscales y de tarjeta, cambio de plan (con prorrateo) y baja a fin de periodo.
- **Webhook** (`/api/radar/stripe`): verifica la firma con `STRIPE_WEBHOOK_SECRET` y, para cada evento, vuelve a leer la suscripción en Stripe. Así da igual si los eventos llegan desordenados o repetidos.

| Situación | Evento | Estado en la cuenta |
|---|---|---|
| Alta con prueba | `checkout.session.completed`, `customer.subscription.created` | `prueba` |
| Fin de prueba o renovación cobrada | `invoice.paid`, `customer.subscription.updated` | `activa` |
| Cobro fallido | `invoice.payment_failed`, `customer.subscription.updated` (past_due) | `impago`, con acceso hasta fin de periodo mientras Stripe reintenta |
| Cambio de plan (web o portal) | `customer.subscription.updated` | plan nuevo |
| Baja | `customer.subscription.deleted` | `cancelada`; conserva el plan hasta `periodoFin` (si Stripe da de baja por impago, el acceso se corta ya) |

## Prueba de principio a fin (modo test, 2026-11-30)

Hecha con la cuenta de prueba pmoran@hotmail.es contra el servidor local, reenviando al webhook local, firmados, los eventos reales de Stripe test:

1. Checkout en Stripe con la tarjeta 4242: IVA 21 %, NIF y dirección obligatorios → `profesional / prueba`.
2. Fin de la prueba: factura de 39 € + 8,19 € de IVA = 47,19 €, con el NIF del cliente y el pie del emisor → `activa`.
3. Cambio a Equipo desde la web: el cambio se aplica en el acto con prorrateo → `equipo / activa`.
4. Portal de facturación: muestra las facturas, la tarjeta y los datos fiscales.
5. Baja → `cancelada`. Nueva alta sin prueba → `activa` (no se repite la prueba).
6. Prueba con una tarjeta que falla al cobrar → `impago` (past_due); baja → `cancelada`.
7. Firma inválida → 400.

Con `NEXT_PUBLIC_RADAR_ABIERTO=0` (en un servidor aparte, puerto 3043) también se comprobaron los límites:
- **Gratis:** filtros avanzados ignorados, fichas resumidas salvo las 3 seguidas, la 4.ª se rechaza, sin exportación ni avisos diarios.
- **Profesional:** 1 provincia (la 2.ª se rechaza), resultados y fichas completas solo de su provincia.
- **Equipo:** toda España.

## Pasos para pasar a real (los hace el usuario)

Las claves no se escriben en el chat ni en el repositorio: solo en Vercel (y en `web/.env.local` en local).

1. **Cuenta de Stripe** (Ajustes → Empresa):
   - activar la cuenta live con los datos de TAPSIA 2005 SL;
   - nombre público «Homes Urbanismo»: hoy el checkout dice «homes sandbox»;
   - dirección y NIF del emisor (Ajustes → Facturación → Facturas → «Información fiscal» / ID fiscal de la cuenta);
   - URLs de términos (`https://homes-urbanismo.es/legal/terminos`) y privacidad (`/legal/privacidad`) en Ajustes → Empresa → Detalles públicos.
2. **Facturas con numeración legal** (Ajustes → Facturación → Facturas):
   - numeración **secuencial para toda la cuenta**, no por cliente. En test salen números del tipo `JBIVLEZR-0005`, que no sirven como serie correlativa;
   - prefijo de serie, por ejemplo `HR-`;
   - pie por defecto con los datos de `INVOICE_FOOTER` (`web/lib/legal.ts`), para que también lo lleven los clientes antiguos.
3. **Correos de Stripe** (Ajustes → Facturación → Suscripciones y correos): activar el envío de recibos, el aviso de cobro fallido y el de fin de prueba, y los reintentos inteligentes. Elegir qué pasa tras agotar los reintentos: **cancelar la suscripción**.
4. **Endpoint del webhook en modo live** (Desarrolladores → Webhooks → Añadir destino):
   - URL: `https://homes-urbanismo.es/api/radar/stripe`;
   - eventos: `checkout.session.completed`, `customer.subscription.created`, `customer.subscription.updated`, `customer.subscription.deleted`, `customer.subscription.paused`, `customer.subscription.resumed`, `customer.subscription.trial_will_end`, `invoice.paid`, `invoice.payment_failed`, `invoice.payment_action_required` (lista en `WEBHOOK_EVENTS`, en `stripe.ts`);
   - copiar su secreto de firma (`whsec_…`).
5. **Variables en Vercel** (Producción):
   - `STRIPE_SECRET_KEY` = clave secreta live (`sk_live_…`, o mejor una clave restringida con permisos de escritura en Customers, Checkout Sessions, Subscriptions, Prices, Products, Tax Rates, Billing Portal y de lectura en Invoices y Events);
   - `STRIPE_WEBHOOK_SECRET` = el `whsec_…` del paso 4.

   Después, volver a desplegar.
6. **Cerrar el acceso abierto:** en Vercel, `NEXT_PUBLIC_RADAR_ABIERTO=0` y volver a desplegar. Es una variable pública: se fija al compilar, así que cambiarla sin desplegar no basta. Sin ella, o con cualquier otro valor, sigue abierto. Alternativa: `OPEN_ACCESS = false` en `web/lib/radar-plans.ts`.
7. **Limpiar los datos de prueba** de las cuentas que tengan ids de Stripe test (hoy pmt1994@gmail.com tiene `cus_…` y `sub_…` de test). En live, esos ids no existen y el pago fallaría. Hay que ponerlos a `NULL` (plan `gratis`, estado `activa`) antes de abrir el cobro. Es una escritura en producción: confirmarla antes.
8. **Primer cobro real de comprobación:** suscribirse con una tarjeta propia y comprobar:
   - la factura: datos del emisor, NIF del cliente, IVA y numeración;
   - el portal;
   - en Stripe → Webhooks, que los eventos llegan con 200.

   Después, darse de baja y reembolsar desde el panel.

## Límites conocidos

- **IVA fijo al 21 %:** no cubre Canarias, Ceuta y Melilla (no llevan IVA) ni la inversión del sujeto pasivo de clientes empresa de otros países de la UE. Si llegan esos clientes, habrá que pasar a Stripe Tax o crear tipos por país.
- **NIF obligatorio** en el checkout: pensado para profesionales y empresas. Si se quiere vender a particulares sin NIF, cambiar `tax_id_collection.required` a `'never'`.
- **Medios de pago:** el checkout ofrece los que estén activos en el panel de Stripe (en test aparecen Klarna, Amazon Pay y Satispay). Para una suscripción B2B conviene dejar tarjeta y, si se quiere, adeudo SEPA.
- **Texto legal:** las páginas de `web/app/legal/` son un borrador para revisar con un abogado antes de cobrar.
