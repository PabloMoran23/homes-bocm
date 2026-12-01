import type {Metadata} from 'next';
import {notFound} from 'next/navigation';
import {devOutbox} from '@/lib/radar-server/mail';

export const metadata: Metadata = {title: 'Bandeja de desarrollo', robots: {index: false, follow: false}};
export const dynamic = 'force-dynamic';

/** Últimos correos del radar en este proceso de desarrollo. No existe en producción. */
export default function RadarDevOutbox() {
  if (process.env.NODE_ENV === 'production') notFound();
  const mails = devOutbox();
  return (
    <main style={{maxWidth: 900, margin: '0 auto', padding: '24px 16px', fontFamily: 'system-ui'}}>
      <h1 style={{fontSize: 22}}>Bandeja de desarrollo del radar</h1>
      <p style={{color: '#6a6158'}}>Copia de los últimos {mails.length} correos generados por este servidor (enviados o no).</p>
      {mails.map((mail, index) => (
        <details key={index} open={index === 0} style={{border: '1px solid #ddd', borderRadius: 10, margin: '12px 0', padding: 12, background: '#fff'}}>
          <summary style={{cursor: 'pointer'}}>
            <strong>{mail.subject}</strong> → {mail.to} · {new Date(mail.sentAt).toLocaleString('es-ES')} · {mail.delivered ? 'enviado' : `no enviado (${mail.error})`}
          </summary>
          <iframe title={mail.subject} srcDoc={mail.html} sandbox="" style={{width: '100%', height: 560, border: 0, marginTop: 10}} />
        </details>
      ))}
    </main>
  );
}
