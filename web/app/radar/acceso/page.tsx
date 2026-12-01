import {redirect} from 'next/navigation';

/** Enlaces antiguos del radar (`/radar/acceso?token=…`): pasan al acceso común. */
export default async function RadarAccesoLegacy({searchParams}: {searchParams: Promise<{token?: string}>}) {
  const {token} = await searchParams;
  if (!token) redirect('/entrar?next=/radar');
  redirect(`/auth/confirmar?token_hash=${encodeURIComponent(token)}&type=magiclink&next=${encodeURIComponent('/radar?bienvenida=1')}`);
}
