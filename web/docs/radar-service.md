# Radar de oportunidades · primera versión

Ruta: `/radar`. Explorador de todas las operaciones urbanísticas de la base de Homes en Supabase (unas 81.700 fichas en más de 900 municipios). Abre por defecto en «Novedades»: operaciones con un hito en los últimos 12 meses. No acredita oportunidades comerciales abiertas: cada cifra enlaza a su fuente.

## De dónde salen los datos

La web consulta Supabase directamente mediante RPC (`public.radar_buscar`, `public.radar_opciones`, `public.radar_detalle`), definidas en `supabase/migrations/20261124190000_radar_ficha.sql`. No hay índices locales ni exportadores.

- `homes.radar_ficha` es una vista materializada con una fila por expediente de `homes.proyecto` y solo los campos para filtrar, ordenar y detectar cambios: título legible (`homes.asunto`), provincia normalizada (`homes.radar_municipio_provincia`), ubicación (ámbito o centro del municipio), etapa (del último hito), instrumento, usos, viviendas, superficie, edificabilidad, si tiene promotor, último hito, completitud y marcas de filtrado. Las cifras salen de los datos publicables de la investigación vigente (`homes.proyecto_dato_extra`).
- Los textos de la tarjeta (resumen, promotor, constructor, detalle de viviendas, enlace oficial) se leen de las tablas de origen al construir cada página (`homes.radar_tarjeta`). La ficha completa reutiliza `homes.get_proyecto_info_extra` y `homes.proyecto_tramite`.
- Todo enlace que ve el cliente (tarjeta, trámites, `fuenteUrl` de datos y hallazgos) pasa por `homes.radar_enlace(url)`: reescribe el visor de Madrid (`www-s` → `servpub`, `%26` → `&`) y devuelve NULL si la URL está en `homes.radar_enlace_roto`. Un anuncio retirado del tablón no lleva enlace. La lista de rotos la mantiene `python3 -m radar_fuentes.enlaces` (workflow `radar-enlaces.yml`, diario), que lee el contenido de la página: las vistas previas `preview-document` de Gestiona responden 200 con «Página deshabilitada» cuando el documento sale del tablón.
- `pg_cron` ejecuta `homes.radar_refrescar()` cada hora (refresco incremental: solo los proyectos encolados por los disparadores en `homes.radar_cola`, unos segundos). El recálculo completo es `homes.radar_refrescar_todo()`, solo a mano y con cuidado (consume mucha CPU).

## Cambios para avisar a clientes

En cada refresco, `homes.refresh_radar_ficha()` compara las operaciones (urbanismo, investigadas, sin duplicados) con su última versión en `homes.radar_estado` y anota en `homes.radar_evento`:

- `nueva_operacion`: aparece una operación que no estaba.
- `nuevo_hito`: el último hito tiene una fecha más reciente.
- `avance_etapa`: la etapa avanza (En tramitación → Aprobado → Gestión → Urbanización → Edificación).
- `nuevo_dato`: aparecen por primera vez viviendas, superficie o promotor.

Cada evento guarda `hecho_fecha` (cuándo ocurrió) y `detectado_at` (cuándo lo vimos). `notificable` solo es verdadero si el hecho tiene menos de 90 días: una carga histórica se registra, pero no se avisa. La primera ejecución fija la referencia sin eventos. Si cambian las reglas de derivación, sube la columna `reglas` de la vista: el siguiente refresco rehace la referencia sin eventos. Las tarjetas muestran el último cambio notificable de los últimos 30 días. El envío a clientes (cruce con búsquedas guardadas y cartera, resumen por correo, baja) no está implementado.

- Alcances: «Novedades» (hito en 12 meses), «Todas las operaciones» (urbanismo investigado) y «Archivo completo» (incluye documentos sueltos, registros sin investigar y trámites ajenos al urbanismo, como empleo público u ordenanzas fiscales, que se excluyen por defecto).
- Las cifras de viviendas solo cuentan si la investigación las etiqueta como viviendas previstas; se descartan cifras de viviendas existentes y otras unidades.

## Cuentas, planes, pagos y avisos

Migración `supabase/migrations/20261124200000_radar_cuentas.sql` (aplicada). Las tablas (`homes.radar_cuenta`, `radar_busqueda`, `radar_seguimiento`, `radar_aviso`, `radar_envio`, `radar_cursor`) solo las toca el servidor con `SUPABASE_SERVICE_ROLE_KEY` mediante funciones `public.radar_*` que anon no puede ejecutar. Sustituye a las migraciones de piloto 20261123090000 y 20261124100000, que nunca se aplicaron.

- **Acceso:** `POST /api/radar/acceso` crea el usuario en Supabase Auth si no existe, genera un enlace mágico y lo envía por SMTP (`/radar/acceso` lo canjea). El navegador manda el token de sesión a `/api/radar*` y el servidor carga la cuenta y su plan.
- **Planes:** `web/lib/radar-plans.ts` (Gratis, Local 59 €, Profesional 249 €, Empresa 990 €/mes). El servidor aplica zona contratada, alcance, ficha completa o recortada, exportación, comparador y límites de búsquedas y cartera. Sin cuenta o sin zona se ve el escaparate: primera página y tarjetas recortadas.
- **Pagos:** Stripe Checkout con 14 días de prueba, cambio de plan con prorrateo y portal de facturación (`/api/radar/pago`). Los productos y precios se crean solos la primera vez (lookup_key `homes_radar_<plan>_mensual`). En local la suscripción se confirma al volver del checkout; en producción, además, webhook `/api/radar/stripe` (`STRIPE_WEBHOOK_SECRET`). El portal de facturación requiere guardar su configuración una vez en el panel de Stripe.
- **Avisos:** `/api/radar/cron/avisos` (Vercel cron cada hora, `Authorization: Bearer CRON_SECRET`) cruza los eventos notificables nuevos con la cartera y las búsquedas con avisos de cada cuenta, dentro de su zona, y envía el resumen según la frecuencia (semanal, diaria, inmediata). `?forzar=1` envía ya los pendientes. Baja con un clic confirmado en `/radar/baja`.
- **Correo:** SMTP (`SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASS`, opcional `MAIL_FROM`). Sin SMTP, en desarrollo los correos se ven en `/radar/dev/correo`.
- **Variables:** `SUPABASE_SERVICE_ROLE_KEY`, SMTP, `STRIPE_SECRET_KEY`, `STRIPE_WEBHOOK_SECRET` (producción), `CRON_SECRET`, `RADAR_APP_URL` (origen público para enlaces en producción).

## Funcionamiento disponible

- Explorador con filtros combinables, tabla ordenable y mapa de los resultados con ubicación. La búsqueda documental consulta fragmentos recogidos durante la investigación y enlaza sus fuentes. Los totales con cifras incompatibles o alcance parcial quedan fuera de los filtros de tamaño.
- Fichas con lectura comercial separada de los hechos, actores, cifras etiquetadas, cronología y expedientes relacionados.
- Comparación de hasta cuatro resultados, búsquedas guardadas con nombre, carpeta de seguimiento con estado, notas, próximo paso y fecha objetivo, enlaces a fichas y exportación CSV.
- Acceso opcional por enlace de correo para usuarios existentes de Supabase Auth. No crea cuentas desde la pantalla.
- Cuentas: notas, seguimiento y búsqueda privados mediante RLS. El catálogo de muestra sigue siendo público. No usar este catálogo público para contenido reservado a suscriptores.

## Operación del servicio

Para los primeros clientes: selección editorial común de Madrid y seguimiento personal privado. Revisión humana de fuentes y actores antes de cada entrega. El catálogo editorial se prepara fuera del área del cliente, se revisa en Git y se publica mediante el flujo existente. El panel editorial, equipos/roles, facturación, envíos y cambios entre capturas son trabajo posterior: no están simulados en esta versión.

Piloto editorial de Madrid (histórico, ya no lo usa la página). Regeneración explícita desde el análisis local:

```bash
node scripts/build-radar.mjs /ruta/absoluta/radar.json
```

El generador conserva cinco agrupaciones editoriales y el resto como expedientes. Usa el ámbito de SIGMA para situar los resultados que tienen coincidencia de expediente. El marcador indica el centro aproximado de ese ámbito. El resultado autocontenido se guarda en `web/data/radar-pilot.json`. No conecta en tiempo real a SQLite ni a las fuentes municipales.

Antes de activar el servicio semanal: introducir identificación estable de operaciones, capturas fechadas y comparación de versiones, evidencia de revisión completa de cada fuente, control de retrasos y revisión editorial de cada cambio. Una fecha de captura nunca sustituye al hito. Preparar un envío solo con cambios aceptados, registrar destinatarios y entregas y permitir baja. No hay automatizaciones ni correos recurrentes activos.

## Validación

`node scripts/test-radar.mjs` comprueba filtros, notas válidas, protección CSV y contrato del catálogo. `npx tsc --noEmit` comprueba integración TypeScript. La prueba visual recorre búsqueda, seguimiento, notas, recarga, filtro guardado, ficha y vista móvil. El acceso real y las políticas RLS requieren Supabase configurado; no están certificados por las pruebas locales.
