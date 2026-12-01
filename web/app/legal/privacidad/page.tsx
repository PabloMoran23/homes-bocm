import type {Metadata} from 'next';
import Link from 'next/link';
import {LEGAL_OWNER as O} from '@/lib/legal';

export const metadata: Metadata = {
  title: 'Política de privacidad',
  description: 'Qué datos personales trata Homes Urbanismo, para qué, con quién y cómo ejercer tus derechos.',
  alternates: {canonical: '/legal/privacidad'},
};

export default function Privacidad() {
  return (
    <>
      <h1>Política de privacidad</h1>

      <h2>1. Responsable</h2>
      <p>
        {O.name}, NIF {O.taxId}, {O.address}. Contacto para protección de datos:{' '}
        <a href={`mailto:${O.email}`}>{O.email}</a>.
      </p>

      <h2>2. Qué datos tratamos, para qué y con qué base</h2>
      <table>
        <thead>
          <tr><th>Datos</th><th>Finalidad</th><th>Base jurídica</th></tr>
        </thead>
        <tbody>
          <tr>
            <td>Correo electrónico y, si entras con Google, nombre e identificador de esa cuenta</td>
            <td>Crear tu cuenta y darte acceso</td>
            <td>Ejecución del contrato (art. 6.1.b RGPD)</td>
          </tr>
          <tr>
            <td>Preferencias del radar: zonas, proyectos seguidos, notas, búsquedas guardadas y frecuencia de avisos</td>
            <td>Prestar el servicio y enviarte los avisos que pides</td>
            <td>Ejecución del contrato</td>
          </tr>
          <tr>
            <td>Correos de las personas que invitas a tu equipo</td>
            <td>Enviarles la invitación y darles acceso</td>
            <td>Ejecución del contrato con el titular e interés legítimo</td>
          </tr>
          <tr>
            <td>Datos de facturación: razón social o nombre, NIF/CIF, dirección, plan e historial de pagos</td>
            <td>Cobrar la suscripción y emitir facturas</td>
            <td>Ejecución del contrato y obligación legal (normativa fiscal y mercantil)</td>
          </tr>
          <tr>
            <td>Datos de uso: páginas vistas y acciones dentro de la web, de forma seudónima, e IP y navegador en los registros técnicos</td>
            <td>Seguridad, prevención de abusos y mejora del servicio</td>
            <td>Interés legítimo (art. 6.1.f RGPD)</td>
          </tr>
          <tr>
            <td>Mensajes que nos envías</td>
            <td>Responderte</td>
            <td>Tu solicitud e interés legítimo</td>
          </tr>
        </tbody>
      </table>
      <p>
        Los datos de la tarjeta los trata directamente Stripe; Homes no los recibe ni los guarda. No tomamos decisiones
        automatizadas con efectos jurídicos sobre ti ni elaboramos perfiles con fines publicitarios.
      </p>

      <h2>3. Datos personales en la información pública del radar</h2>
      <p>
        El catálogo recoge anuncios publicados en boletines oficiales, portales municipales y datos abiertos, que a veces
        incluyen nombres de promotores, titulares de licencias u otras personas. Los tratamos con base en el interés
        legítimo de informar sobre la actividad urbanística, limitándonos a lo ya publicado por la Administración y
        enlazando a la fuente. Si apareces en una ficha y quieres oponerte o pedir que se corrija o se quite tu nombre,
        escríbenos a <a href={`mailto:${O.email}`}>{O.email}</a> indicando la ficha.
      </p>

      <h2>4. Con quién compartimos datos</h2>
      <p>No vendemos datos. Los comparten con nosotros, como encargados del tratamiento, solo estos proveedores:</p>
      <ul>
        <li><strong>Supabase</strong> (base de datos y acceso a la cuenta).</li>
        <li><strong>Vercel</strong> (alojamiento de la web y medición de visitas sin cookies).</li>
        <li><strong>Stripe</strong> (pagos, facturas y portal de facturación).</li>
        <li><strong>Hostinger</strong> (envío de correos y avisos).</li>
        <li><strong>Google</strong>, solo si eliges entrar con tu cuenta de Google.</li>
        <li>Servicios de mapas, que reciben tu IP al cargar las teselas del mapa.</li>
      </ul>
      <p>
        Algunos de ellos pueden tratar datos fuera del Espacio Económico Europeo (por ejemplo, en Estados Unidos). En esos
        casos la transferencia se ampara en el Marco de Privacidad de Datos UE-EE. UU. o en cláusulas contractuales tipo
        aprobadas por la Comisión Europea. También comunicaremos datos a las autoridades cuando lo exija la ley.
      </p>

      <h2>5. Cuánto tiempo los guardamos</h2>
      <ul>
        <li>Los datos de la cuenta y del radar, mientras la cuenta exista. Si la borras, se eliminan en el acto, salvo lo que haya que conservar por ley.</li>
        <li>Las facturas y datos de pago, el tiempo que exige la normativa fiscal y mercantil (hasta seis años).</li>
        <li>Los registros técnicos y de uso, un máximo de doce meses.</li>
      </ul>

      <h2>6. Tus derechos</h2>
      <p>
        Puedes ejercer tus derechos de acceso, rectificación, supresión, oposición, limitación del tratamiento y
        portabilidad escribiendo a <a href={`mailto:${O.email}`}>{O.email}</a>. Desde «Mi cuenta» en el{' '}
        <Link href="/radar">radar</Link> puedes además descargar tus datos y borrar la cuenta tú mismo. Si crees que no
        hemos atendido bien tu solicitud, puedes reclamar ante la Agencia Española de Protección de Datos
        (<a href="https://www.aepd.es" rel="noopener noreferrer" target="_blank">aepd.es</a>).
      </p>

      <h2>7. Seguridad</h2>
      <p>
        Aplicamos medidas técnicas y organizativas razonables: conexiones cifradas, acceso restringido a la base de datos
        y claves guardadas fuera del código.
      </p>

      <h2>8. Cambios</h2>
      <p>
        Si cambiamos esta política de forma relevante te lo avisaremos por correo o en la web. Las cookies se explican en
        la <Link href="/legal/cookies">Política de cookies</Link>.
      </p>
    </>
  );
}
