-- Tarifa 2026-11-30: Gratis, Profesional (39 €) y Equipo (149 €).
-- Local pasa a Profesional y Empresa a Equipo (no había cuentas en esos planes).
UPDATE homes.radar_cuenta SET plan = 'profesional' WHERE plan = 'local';
UPDATE homes.radar_cuenta SET plan = 'equipo' WHERE plan = 'empresa';
ALTER TABLE homes.radar_cuenta DROP CONSTRAINT IF EXISTS radar_cuenta_plan_check;
ALTER TABLE homes.radar_cuenta ADD CONSTRAINT radar_cuenta_plan_check CHECK (plan IN ('gratis', 'profesional', 'equipo'));
