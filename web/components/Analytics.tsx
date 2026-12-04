import { VercelAnalyticsClean } from "@/components/VercelAnalyticsClean";
import { isPublicEdition } from "@/lib/edition";
import { SessionAnalytics } from "@/components/SessionAnalytics";

/** Vercel Web Analytics (pageviews). Activar en Vercel → Project → Analytics. */
export function Analytics() {
  if (!isPublicEdition()) return null;
  return <><VercelAnalyticsClean /><SessionAnalytics /></>;
}
