import type {Metadata} from 'next';
import {ConfirmLink} from '@/components/auth/AuthForms';

export const metadata: Metadata = {title: 'Entrando', robots: {index: false, follow: false}};

export default function ConfirmarPage() {
  return <ConfirmLink />;
}
