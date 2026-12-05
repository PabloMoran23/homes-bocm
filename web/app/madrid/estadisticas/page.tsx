import { permanentRedirect } from "next/navigation";

/** El panel de estadísticas se retiró: sus visitas (y su posicionamiento) van a los proyectos de Madrid, página pública. */
export default function EstadisticasRetiradas() {
  permanentRedirect("/proyectos/madrid/madrid");
}
