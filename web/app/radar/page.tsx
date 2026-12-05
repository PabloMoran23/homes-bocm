import type { Metadata } from 'next';
import { RadarApp } from '@/components/radar/RadarApp';
import { EmailLinkTracker } from '@/components/radar/EmailLinkTracker';

export const metadata: Metadata = {
  title: 'Radar de oportunidades',
  description: 'Entérate el primero de los proyectos urbanísticos de España: fase, cifras, promotor, hitos y fuente oficial de cada operación.',
  robots: {index:false, follow:false},
};
export default function RadarPage() {
  return <><EmailLinkTracker /><RadarApp /></>;
}
