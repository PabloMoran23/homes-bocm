import type { Metadata } from 'next';
import { RadarApp } from '@/components/radar/RadarApp';
import { EmailLinkTracker } from '@/components/radar/EmailLinkTracker';

export const metadata: Metadata = {
  title: 'Radar de oportunidades',
  description: 'Operaciones urbanísticas de toda España con cifras, promotores, hitos y fuentes oficiales.',
  robots: {index:false, follow:false},
};
export default function RadarPage() {
  return <><EmailLinkTracker /><RadarApp /></>;
}
