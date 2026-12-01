-- El alta ya no pide permiso para enviar avisos: las cuentas nuevas empiezan sin
-- avisos por correo y el usuario los activa después desde su cuenta.
-- Las cuentas existentes conservan su preferencia.
ALTER TABLE homes.radar_cuenta ALTER COLUMN aviso_frecuencia SET DEFAULT 'nunca';
