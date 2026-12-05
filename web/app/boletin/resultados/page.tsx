import { permanentRedirect } from "next/navigation";
import { radarDireccionDesde } from "@/lib/radar-direccion";

/** «Tu zona» es ahora la búsqueda por dirección del radar. */
export default async function BusquedaPorDireccion({ searchParams }: { searchParams: Promise<Record<string, string | string[] | undefined>> }) {
  permanentRedirect(radarDireccionDesde(await searchParams));
}
