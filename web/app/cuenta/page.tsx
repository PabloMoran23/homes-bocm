import type {Metadata} from 'next';
import {AccountPage} from '@/components/account/AccountPages';

export const metadata: Metadata = {title: 'Mi cuenta', robots: {index: false, follow: false}};

export default function CuentaPage() {
  return <AccountPage />;
}
