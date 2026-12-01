import 'server-only';

import nodemailer, {type Transporter} from 'nodemailer';

export type RadarMail = {to: string; subject: string; html: string; text: string; headers?: Record<string, string>};
export type OutboxEntry = RadarMail & {sentAt: string; delivered: boolean; error?: string};

let transporter: Transporter | null | undefined;

function smtp(): Transporter | null {
  if (transporter !== undefined) return transporter;
  const host = process.env.SMTP_HOST;
  const user = process.env.SMTP_USER;
  const pass = process.env.SMTP_PASS;
  const port = Number(process.env.SMTP_PORT || 465);
  transporter = host && user && pass ? nodemailer.createTransport({host, port, secure: port === 465, auth: {user, pass}}) : null;
  return transporter;
}

export function mailConfigured() {
  return Boolean(process.env.SMTP_HOST && process.env.SMTP_USER && process.env.SMTP_PASS);
}

/**
 * Bandeja de desarrollo: copia de los últimos correos (enviados o no) para
 * revisarlos en /radar/dev/correo. Solo existe fuera de producción.
 */
const store = globalThis as unknown as {__radarOutbox?: OutboxEntry[]};
export function devOutbox(): OutboxEntry[] {
  return process.env.NODE_ENV === 'production' ? [] : (store.__radarOutbox ||= []);
}

function remember(entry: OutboxEntry) {
  if (process.env.NODE_ENV === 'production') return;
  const outbox = devOutbox();
  outbox.unshift(entry);
  outbox.length = Math.min(outbox.length, 50);
}

/**
 * Envía por el SMTP configurado. Sin SMTP, en desarrollo el correo solo queda
 * en la bandeja local; en producción es un error.
 */
export async function sendRadarMail(mail: RadarMail): Promise<{delivered: boolean}> {
  const transport = smtp();
  const sentAt = new Date().toISOString();
  if (!transport) {
    if (process.env.NODE_ENV === 'production') throw new Error('El envío de correo no está configurado.');
    remember({...mail, sentAt, delivered: false, error: 'SMTP no configurado: solo en la bandeja local'});
    return {delivered: false};
  }
  try {
    await transport.sendMail({
      // El remitente debe ser el buzón autenticado (Hostinger rechaza otro From); SPF, DKIM y DMARC del dominio lo avalan.
      from: process.env.MAIL_FROM || `Homes Urbanismo <${process.env.SMTP_USER}>`,
      to: mail.to, subject: mail.subject, html: mail.html, text: mail.text, headers: mail.headers,
    });
    remember({...mail, sentAt, delivered: true});
    return {delivered: true};
  } catch (error) {
    remember({...mail, sentAt, delivered: false, error: error instanceof Error ? error.message : 'Error de envío'});
    throw error;
  }
}
