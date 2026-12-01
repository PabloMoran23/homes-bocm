import type {Metadata} from 'next';
import Link from 'next/link';
import {LEGAL_OWNER as O} from '@/lib/legal';

export const metadata: Metadata = {
  title: 'Política de cookies',
  description: 'Homes Urbanismo solo usa cookies y almacenamiento técnicos, necesarios para iniciar sesión y medir el uso sin rastreo.',
  alternates: {canonical: '/legal/cookies'},
};

export default function Cookies() {
  return (
    <>
      <h1>Política de cookies</h1>
      <p>
        {O.site} solo usa cookies y almacenamiento local <strong>técnicos</strong>, necesarios para que la web funcione.
        No usamos cookies publicitarias ni de seguimiento entre sitios, por eso no te pedimos consentimiento con un
        banner (art. 22.2 LSSI-CE). Si en el futuro añadimos cookies que lo requieran, lo pediremos antes de usarlas.
      </p>

      <h2>Qué usamos</h2>
      <table>
        <thead>
          <tr><th>Nombre</th><th>Tipo y titular</th><th>Para qué</th><th>Duración</th></tr>
        </thead>
        <tbody>
          <tr>
            <td><code>sb-…-auth-token</code></td>
            <td>Cookie propia (Supabase)</td>
            <td>Mantener la sesión iniciada</td>
            <td>Hasta cerrar sesión o caducar la sesión</td>
          </tr>
          <tr>
            <td><code>homes_analytics_session_v1</code></td>
            <td>Almacenamiento de sesión del navegador, propio</td>
            <td>Agrupar las visitas de una misma sesión para medir el uso de forma seudónima</td>
            <td>Se borra al cerrar la pestaña</td>
          </tr>
          <tr>
            <td>Municipios recientes del mapa</td>
            <td>Almacenamiento local, propio</td>
            <td>Recordar los últimos municipios que has abierto en el mapa</td>
            <td>Hasta que lo borres</td>
          </tr>
          <tr>
            <td>Vercel Web Analytics</td>
            <td>Sin cookies (Vercel)</td>
            <td>Contar páginas vistas de forma agregada</td>
            <td>No guarda nada en tu navegador</td>
          </tr>
          <tr>
            <td>Cookies de Stripe</td>
            <td>De terceros, solo en las páginas de pago de Stripe</td>
            <td>Seguridad y prevención del fraude en el pago</td>
            <td>Las fija Stripe (ver su política)</td>
          </tr>
        </tbody>
      </table>

      <h2>Cómo borrarlas o bloquearlas</h2>
      <p>
        Puedes borrar o bloquear las cookies desde la configuración de tu navegador. Si bloqueas las técnicas, no podrás
        iniciar sesión.
      </p>

      <p>
        Más información sobre el tratamiento de datos en la <Link href="/legal/privacidad">Política de privacidad</Link>.
        Contacto: <a href={`mailto:${O.email}`}>{O.email}</a>.
      </p>
    </>
  );
}
