import type {Metadata} from 'next';
import {redirect} from 'next/navigation';
import {AuthPage} from '@/components/auth/AuthForms';
import {currentUser} from '@/lib/auth/server';
import {reasonFor, safeNext} from '@/lib/auth/routes';

export const metadata: Metadata = {title: 'Entrar', robots: {index: false, follow: false}};
export const dynamic = 'force-dynamic';

export default async function EntrarPage({searchParams}: {searchParams: Promise<{next?: string; error?: string}>}) {
  const {next, error} = await searchParams;
  const target = safeNext(next);
  if (await currentUser()) redirect(target);
  const reason = reasonFor(target);
  return <AuthPage next={target} initialError={error} reason={reason} />;
}
