import { DeferredLandingAreaMap } from "@/components/DeferredLandingAreaMap";
import { LandingAddressForm } from "@/components/LandingAddressForm";

export function LandingTuZonaSection() {
  return <section className="landing-area-section" aria-labelledby="landing-tu-zona-heading">
    <div className="landing-area-copy"><p className="landing-eyebrow">Radar · Cerca de una dirección</p><h2 id="landing-tu-zona-heading">Entérate de todo lo que<br />pasa alrededor de una dirección.</h2><p>Obras, licencias y planeamiento en torno a un activo o una calle, con sus fuentes. Antes de visitar, comprar o proyectar.</p>
      <div className="landing-area-benefits"><span><b>01</b> Localiza una dirección</span><span><b>02</b> Delimita el área de estudio</span><span><b>03</b> Consulta las actuaciones y sus fuentes</span></div>
      <LandingAddressForm submitLabel="Consultar entorno" showSecondaryLink={false} />
    </div>
    <DeferredLandingAreaMap />
  </section>;
}
