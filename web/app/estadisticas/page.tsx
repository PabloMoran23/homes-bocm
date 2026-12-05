import { permanentRedirect } from "next/navigation";

/** El panel de estadísticas se retiró: sus visitas van al mapa. */
export default function EstadisticasRedirect() {
  permanentRedirect("/explore");
}
