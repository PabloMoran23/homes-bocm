import type {Metadata} from 'next';
import {RecoverForm} from '@/components/auth/AuthForms';

export const metadata: Metadata = {title: 'Recuperar contraseña', robots: {index: false, follow: false}};

export default async function RecuperarPage({searchParams}: {searchParams: Promise<{next?: string}>}) {
  const {next} = await searchParams;
  return <RecoverForm next={next} />;
}
