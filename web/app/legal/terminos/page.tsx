import type {Metadata} from 'next';
import Link from 'next/link';
import {LEGAL_OWNER as O} from '@/lib/legal';
import {RADAR_PAID_PLANS, RADAR_PLANS} from '@/lib/radar-plans';

export const metadata: Metadata = {
  title: 'Términos de suscripción',
  description: 'Condiciones de contratación de los planes de pago del radar de Homes Urbanismo: precio, prueba, renovación, cambios y baja.',
  alternates: {canonical: '/legal/terminos'},
};

const euros = (value: number) => value.toLocaleString('es-ES', {style: 'currency', currency: 'EUR', maximumFractionDigits: 2});

export default function Terminos() {
  return (
    <>
      <h1>Términos de suscripción</h1>
      <p>
        Estas condiciones regulan la contratación de los planes de pago del radar de {O.brand} (en adelante, «el
        servicio»), que presta {O.name}, NIF {O.taxId}, con domicilio en {O.address} (en adelante, «Homes»). Al
        suscribirte declaras haberlas leído y aceptado. Para cualquier duda escribe a{' '}
        <a href={`mailto:${O.email}`}>{O.email}</a>.
      </p>

      <h2>1. Planes y precios</h2>
      <p>El plan Gratis no requiere pago. Los planes de pago se pueden contratar con facturación mensual o anual (el pago anual equivale a diez meses):</p>
      <table>
        <thead>
          <tr><th>Plan</th><th>Periodo</th><th>Precio sin IVA</th><th>IVA (21 %)</th><th>Total</th></tr>
        </thead>
        <tbody>
          {RADAR_PAID_PLANS.flatMap(id => {
            const plan = RADAR_PLANS[id];
            return ([['Mensual', plan.price], ['Anual', plan.annualPrice]] as const).map(([period, price]) => (
              <tr key={`${id}-${period}`}>
                <td>{plan.name}</td>
                <td>{period}</td>
                <td>{euros(price)}</td>
                <td>{euros(price * 0.21)}</td>
                <td>{euros(price * 1.21)}</td>
              </tr>
            ));
          })}
        </tbody>
      </table>
      <p>
        Lo que incluye cada plan (zona, avisos, filtros, exportación, usuarios) es lo descrito en{' '}
        <Link href="/planes">/planes</Link> en el momento de contratar. Los precios se muestran sin IVA; el IVA se añade
        en el pago y en la factura.
      </p>

      <h2>2. Contratación y periodo de prueba</h2>
      <ul>
        <li>Para contratar hace falta una cuenta y un medio de pago válido. El pago lo procesa Stripe; Homes no ve ni guarda los datos completos de la tarjeta.</li>
        <li>La primera suscripción de cada cuenta incluye <strong>14 días de prueba gratuita</strong>. No se cobra nada durante la prueba; si no la cancelas antes de que termine, se cobra el primer periodo (mes o año, según lo contratado).</li>
        <li>La prueba es una por cliente: si te das de baja y vuelves a suscribirte, se cobra desde el primer día.</li>
      </ul>

      <h2>3. Renovación y pago</h2>
      <ul>
        <li>La suscripción se renueva automáticamente al final de cada periodo (cada mes o cada año, según lo contratado), en la misma fecha, hasta que la canceles.</li>
        <li>Si falla el cobro de una renovación, Stripe lo reintentará y te avisaremos por correo. Mientras tanto mantienes el acceso durante 14 días. Si el pago no se completa, la suscripción se cancela y la cuenta pasa al plan Gratis.</li>
        <li>Si cambiamos el precio, te lo comunicaremos por correo con al menos 30 días de antelación; el nuevo precio se aplicará en la siguiente renovación y podrás cancelar antes sin coste.</li>
      </ul>

      <h2>4. Facturas</h2>
      <p>
        Cada cobro genera una factura a nombre de la razón social, NIF/CIF y dirección de facturación que indiques al
        contratar. Puedes descargarlas y corregir tus datos fiscales desde «Facturación» en tu cuenta (portal de
        Stripe). Eres responsable de que esos datos sean correctos.
      </p>

      <h2>5. Cambio de plan</h2>
      <p>
        Puedes subir o bajar de plan en cualquier momento. La diferencia se prorratea por los días que quedan del
        periodo: al subir, se cobra en el acto y el cambio se aplica cuando el cobro se completa; al bajar, lo que
        corresponde queda como saldo a tu favor para las próximas facturas. También
        puedes pasar de facturación mensual a anual, o al revés, desde «Facturación».
      </p>

      <h2>6. Cancelación</h2>
      <ul>
        <li>Puedes cancelar cuando quieras desde «Facturación» en tu cuenta, sin penalización.</li>
        <li>La baja surte efecto al final del periodo ya pagado: hasta entonces conservas el plan. No se devuelven las partes del periodo no usadas, salvo lo previsto en el apartado 7 o cuando lo exija la ley.</li>
        <li>Al terminar, la cuenta pasa al plan Gratis: conservas tus datos, pero se aplican sus límites. Puedes borrar la cuenta y todos sus datos desde «Mi cuenta».</li>
      </ul>

      <h2>7. Consumidores: derecho de desistimiento</h2>
      <p>
        El servicio está pensado para profesionales y empresas. Si contratas como consumidor, tienes derecho a desistir
        del contrato en un plazo de 14 días naturales desde la contratación, sin indicar el motivo, escribiendo a{' '}
        <a href={`mailto:${O.email}`}>{O.email}</a>. Si pediste empezar a usar el servicio de pago dentro de ese plazo, se
        descontará la parte proporcional al tiempo ya prestado.
      </p>

      <h2>8. Plan Equipo</h2>
      <p>
        El titular del plan Equipo puede invitar hasta a cuatro personas más (cinco usuarios en total). El titular es
        responsable del uso que hagan sus invitados y puede retirarles el acceso. Las cuentas son personales: no se
        permite compartir credenciales.
      </p>

      <h2>9. Uso del servicio y de los datos</h2>
      <ul>
        <li>La información procede de fuentes públicas y puede contener errores o retrasos; no sustituye la consulta de la fuente oficial ni es asesoramiento profesional (ver <Link href="/legal/aviso-legal">Aviso legal</Link>).</li>
        <li>Puedes usar las fichas y exportaciones dentro de tu organización. No está permitido revenderlas, publicarlas de forma masiva ni extraer el catálogo con medios automatizados.</li>
        <li>Homes puede suspender una cuenta que incumpla estas condiciones, avisando antes salvo en casos graves.</li>
      </ul>

      <h2>10. Disponibilidad y responsabilidad</h2>
      <p>
        Homes procura que el servicio esté disponible y actualizado, pero puede haber interrupciones por mantenimiento o
        por cambios en las fuentes oficiales. La responsabilidad de Homes frente a clientes profesionales se limita, en
        lo que permita la ley, al importe pagado en los últimos doce meses.
      </p>

      <h2>11. Datos personales</h2>
      <p>
        El tratamiento de tus datos se explica en la <Link href="/legal/privacidad">Política de privacidad</Link>.
      </p>

      <h2>12. Cambios en estas condiciones</h2>
      <p>
        Si cambiamos estas condiciones te avisaremos por correo con antelación razonable. Si no estás de acuerdo, podrás
        cancelar antes de que entren en vigor.
      </p>

      <h2>13. Ley y jurisdicción</h2>
      <p>
        Se rigen por la ley española. Con clientes profesionales, las partes se someten a los juzgados y tribunales de
        Madrid; si eres consumidor, a los de tu domicilio.
      </p>
    </>
  );
}
