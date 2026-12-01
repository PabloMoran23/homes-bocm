import type {Metadata} from 'next';
import {redirect} from 'next/navigation';
import {AuthPage} from '@/components/auth/AuthForms';
import {currentUser} from '@/lib/auth/server';
import {safeNext} from '@/lib/auth/routes';

export const metadata: Metadata = {title: 'Crear cuenta', robots: {index: false, follow: false}};
export const dynamic = 'force-dynamic';

export default async function RegistroPage({searchParams}: {searchParams: Promise<{next?: string}>}) {
  const {next} = await searchParams;
  const target = safeNext(next);
  if (await currentUser()) redirect(target);
  return <AuthPage next={target} />;
}
