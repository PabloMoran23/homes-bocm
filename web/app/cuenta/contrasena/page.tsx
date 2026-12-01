import type {Metadata} from 'next';
import {redirect} from 'next/navigation';
import {NewPasswordForm} from '@/components/auth/AuthForms';
import {currentUser} from '@/lib/auth/server';
import {loginUrl} from '@/lib/auth/routes';

export const metadata: Metadata = {title: 'Contraseña', robots: {index: false, follow: false}};
export const dynamic = 'force-dynamic';

export default async function ContrasenaPage({searchParams}: {searchParams: Promise<{next?: string}>}) {
  const {next} = await searchParams;
  const user = await currentUser();
  if (!user) redirect(loginUrl('/cuenta/contrasena'));
  return <NewPasswordForm email={user.email} next={next} />;
}
