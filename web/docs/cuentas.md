# Cuentas, login y niveles

Una sola cuenta (Supabase Auth) y un solo sistema de planes para toda la plataforma.

## Qué pide sesión

`lib/auth/routes.ts` → `PROTECTED_PREFIXES`: `/explore` (mapa), `/boletin` (Tu zona), `/radar` y `/cuenta`.
Sin sesión no se redirige: la página se ve un segundo y `AuthModalHost` abre encima el modal de acceso, con el
fondo difuminado y sin poder cerrarlo (la X lleva a la portada). El middleware solo verifica y renueva la sesión;
los datos privados los protege cada API con `getViewer()`.
Siguen abiertas la portada, `/proyectos`, las fichas, el dashboard y `/planes` (se indexan).
Excepciones dentro de `/radar`: `/radar/baja` y `/radar/acceso` (enlaces de correo) y `/radar/dev` (solo desarrollo).

## Cómo se entra

Un único flujo «correo primero» (`AuthFlow` en `components/auth/AuthForms.tsx`), igual que Google, Airbnb o Notion:
se escribe el correo (o se pulsa Google) y, según `POST /api/auth {action:'consultar'}`, se pide la contraseña,
se ofrece Google (cuentas creadas con Google) o se crea la cuenta. Se abre como modal desde la barra superior
(`openAuth()` de `components/auth/AuthModal.tsx`; sin sesión, los enlaces al mapa, Tu zona y Radar también lo abren)
y como página en `/entrar` y `/registro` (mismo panel).

- **Correo + contraseña**: alta → correo de activación → `/auth/confirmar` abre la sesión.
- No hay acceso sin contraseña por enlace: solo correo + contraseña o Google.
- **Recuperar / poner contraseña**: `/recuperar` → enlace → `/cuenta/contrasena`.
- **Google**: botón «Continuar con Google» (se oculta con `NEXT_PUBLIC_AUTH_GOOGLE=0`).

Los enlaces se generan con la API de administración (`generateLink`) y se envían desde nuestro SMTP con nuestra
plantilla (`app/api/auth/route.ts`, `lib/radar-server/emails.ts`). El token se canjea en el navegador
(`ConfirmLink`), no en un GET del servidor, para que los filtros de correo que abren enlaces no lo gasten.
`consultar` sí dice si un correo tiene cuenta (limitado a 40 consultas por IP cada 15 min); el resto de respuestas no. Si alguien se registra con un correo existente, no se
cambia nada: se le envía «Ya tienes cuenta» con un enlace para elegir contraseña.

La sesión vive en cookies (`@supabase/ssr`): `lib/auth/browser.ts` (cliente) y `lib/auth/server.ts` (servidor).
`/api/radar/*` identifica al usuario por la cookie y acepta también `Authorization: Bearer`.

El alta no pide permiso para correos: solo se envían los de la cuenta (activación, contraseña). Las cuentas nuevas
empiezan con avisos desactivados (`aviso_frecuencia` por defecto `'nunca'`, migración `20261125120000`) y el
usuario los activa después.

## Que nadie se quede bloqueado

- **Alta a medias** (no activó el correo): `consultar` devuelve `confirmed:false` y el flujo vuelve a «Crea tu cuenta».
  Puede poner otra contraseña: el servidor la fija con `updateUserById` (Supabase no la cambia al repetir el alta)
  y envía una activación nueva. Solo vale el último enlace; los correos lo dicen.
- **Pantalla «Revisa tu correo»**: reenviar (espera de 60 s; máximo 5 por correo cada 15 min), corregir el correo,
  «Ya la he activado, entrar» (prueba la contraseña: sirve si activó desde el móvil), Google y soporte
  (info@homes-urbanismo.es). Si el enlace se abre en otra pestaña del mismo navegador, entra sola.
- **Erratas** en el dominio (gmial.com, hotmial.es…): se sugiere la corrección.
- **Contraseña olvidada** o cuenta creada con Google: enlace de recuperación (también activa un alta a medias).
- **Enlace usado o caducado**: si ya hay sesión en ese navegador, sigue; si no, explica y lleva a «Volver a entrar».
- Los correos incluyen el enlace en texto por si el botón no funciona.
- En local, los enlaces de los correos usan la IP de la red (`mailOrigin`) para poder abrirlos desde el móvil.

## Niveles

**Periodo de pruebas (ahora):** `OPEN_ACCESS` en `lib/radar-plans.ts` da a toda cuenta con sesión el plan Empresa
(`effectivePlan` en `lib/radar-server/account.ts`), pague o no; `/planes` y `/cuenta` lo avisan. Para empezar a
cobrar: `NEXT_PUBLIC_RADAR_ABIERTO=0` en el entorno (o cambiar la constante). Las suscripciones de Stripe se
siguen guardando (`subscribedPlan`), así que al cerrarlo cada cuenta vuelve a su plan real.

Los planes son los de `lib/radar-plans.ts` (Gratis, Local, Profesional, Empresa; cobro con Stripe).
`components/TierProvider.tsx` expone en toda la web `useTier()` → `{user, ready, tier, paid, limits}`;
`lib/tiers.ts` traduce el plan a límites de las vistas generales. Para limitar una función nueva por plan,
léelo de `useTier()` en el cliente y **compruébalo también en el servidor** con `getViewer()`.

## Activar «Continuar con Google»

1. Google Cloud Console → APIs y servicios → Credenciales → Crear ID de cliente OAuth (aplicación web).
   - Orígenes autorizados: `https://homes-urbanismo.es`, `http://localhost:3042`.
   - URI de redirección autorizada: `https://rjwcmbllrzqvsbgaajmp.supabase.co/auth/v1/callback` (la que muestra
     Supabase en el proveedor Google; allí no se puede editar, se registra en Google). Sin ella Google responde
     `redirect_uri_mismatch`.
2. Supabase → Authentication → Sign In / Providers → Google: activar y pegar Client ID y Client Secret.
3. Supabase → Authentication → URL Configuration → Redirect URLs: añadir
   `http://localhost:3042/auth/callback` y `https://homes-urbanismo.es/auth/callback`.
4. No hace falta variable de entorno: el botón está activo salvo `NEXT_PUBLIC_AUTH_GOOGLE=0`.
