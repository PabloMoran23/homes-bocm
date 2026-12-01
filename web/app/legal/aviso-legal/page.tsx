import type {Metadata} from 'next';
import Link from 'next/link';
import {LEGAL_OWNER as O} from '@/lib/legal';

export const metadata: Metadata = {
  title: 'Aviso legal',
  description: 'Titular de Homes Urbanismo, condiciones de uso del sitio y propiedad intelectual.',
  alternates: {canonical: '/legal/aviso-legal'},
};

export default function AvisoLegal() {
  return (
    <>
      <h1>Aviso legal</h1>

      <h2>1. Titular del sitio</h2>
      <p>
        En cumplimiento del artículo 10 de la Ley 34/2002, de servicios de la sociedad de la información y de comercio
        electrónico (LSSI-CE), se informa de que {O.site} y el servicio {O.brand} son titularidad de:
      </p>
      <ul>
        <li><strong>Razón social:</strong> {O.name}</li>
        <li><strong>NIF:</strong> {O.taxId}</li>
        <li><strong>Domicilio:</strong> {O.address}</li>
        <li><strong>Datos registrales:</strong> {O.registry}</li>
        <li><strong>Correo de contacto:</strong> <a href={`mailto:${O.email}`}>{O.email}</a></li>
      </ul>

      <h2>2. Objeto</h2>
      <p>
        {O.brand} reúne y ordena información pública sobre urbanismo, planeamiento, licencias y anuncios oficiales
        (boletines, portales municipales y datos abiertos) para facilitar su consulta. Parte del servicio es gratuita y
        parte se ofrece por suscripción, según los <Link href="/legal/terminos">Términos de suscripción</Link>.
      </p>

      <h2>3. Naturaleza de la información</h2>
      <p>
        La información procede de fuentes oficiales y se resume, clasifica y enlaza de forma automatizada y editorial.
        Puede contener errores, omisiones o retrasos respecto a la publicación original. No es asesoramiento jurídico,
        urbanístico ni de inversión, ni sustituye la consulta del boletín, expediente o registro oficial, que es el único
        que produce efectos. Cada ficha enlaza a su fuente cuando está disponible.
      </p>

      <h2>4. Condiciones de uso</h2>
      <p>
        Quien usa el sitio se compromete a hacerlo de buena fe y conforme a la ley. No está permitido extraer de forma
        masiva o automatizada el contenido (robots, raspado o reventa de datos), saltarse las limitaciones técnicas o de
        plan, ni usar el servicio para actividades ilícitas o que dañen a terceros.
      </p>

      <h2>5. Propiedad intelectual</h2>
      <p>
        El diseño, el software, los textos propios, las clasificaciones y la base de datos elaborada son de {O.name} o
        se usan con licencia. Los documentos oficiales enlazados son de sus autores y se citan como fuente. Los datos
        cartográficos proceden de OpenStreetMap y sus colaboradores (licencia ODbL) y de los servicios que se indican en
        el mapa.
      </p>

      <h2>6. Responsabilidad</h2>
      <p>
        {O.name} pone medios razonables para que la información sea exacta y esté disponible, pero no garantiza la
        ausencia de errores ni la continuidad del servicio, y no responde de las decisiones tomadas solo con base en
        ella. Tampoco responde del contenido de sitios de terceros a los que se enlaza.
      </p>

      <h2>7. Protección de datos y cookies</h2>
      <p>
        El tratamiento de datos personales se explica en la <Link href="/legal/privacidad">Política de privacidad</Link> y
        el uso de cookies en la <Link href="/legal/cookies">Política de cookies</Link>.
      </p>

      <h2>8. Ley aplicable</h2>
      <p>
        Este aviso se rige por la ley española. Para cualquier controversia serán competentes los juzgados y tribunales
        que correspondan según la ley; si la persona usuaria es consumidora, los de su domicilio.
      </p>
    </>
  );
}
