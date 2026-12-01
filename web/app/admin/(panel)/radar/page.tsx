import {redirect} from 'next/navigation';
import {RadarAdminPanel} from '@/components/admin/RadarAdminPanel';
import {isAdmin, loadAdminRadar} from '@/lib/radar-server/admin-panel';
import {OPEN_ACCESS} from '@/lib/radar-plans';

export const dynamic = 'force-dynamic';
export const metadata = {
  title: {absolute: 'Radar · Admin · Homes'},
  robots: {index: false, follow: false},
};

export default async function AdminRadarPage() {
  if (!(await isAdmin())) redirect('/admin/login?from=/admin/radar');
  let data: Awaited<ReturnType<typeof loadAdminRadar>> | null = null;
  let error = '';
  try {
    data = await loadAdminRadar();
  } catch (failure) {
    console.error('[admin radar]', failure);
    error = failure instanceof Error ? failure.message : 'Error';
  }
  if (!data) return <p className="rounded-xl bg-red-50 p-4 text-sm text-red-800">No se pudieron cargar las cuentas del radar: {error}</p>;
  return <RadarAdminPanel cuentas={data.cuentas} metricas={data.metricas} openAccess={OPEN_ACCESS} />;
}
