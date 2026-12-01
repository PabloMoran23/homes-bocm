import { NextResponse } from "next/server";
import type { NextRequest } from "next/server";
import {
  getEdition,
  isDevOnlyRoute,
  isPublicApiRoute,
} from "@/lib/edition";
import {
  ADMIN_COOKIE,
  isAdminPath,
  isAdminPublicPath,
  isValidAdminSession,
} from "@/lib/admin-auth";
import { clientIpFrom, decideAccess } from "@/lib/bot-guard";
import { webDataObjectUrl, webDataUsesStorage } from "@/lib/web-data";
import { createServerClient } from "@supabase/ssr";
import { isProtectedPath } from "@/lib/auth/routes";

/**
 * /data/* → live object in Supabase Storage. Same-origin URLs for the
 * browser; Vercel proxies, compresses and caches the response (see the
 * /data headers in vercel.json). Falls through to public/ when Storage is
 * off (local dev) or the file is not published.
 */
async function webDataRewrite(request: NextRequest): Promise<NextResponse> {
  if (!webDataUsesStorage()) return NextResponse.next();
  const target = await webDataObjectUrl(request.nextUrl.pathname);
  if (!target) return NextResponse.next();
  // Browser caching comes from the object's own Cache-Control (5 min, set by
  // publish-web-data.mjs); vercel.json sets the CDN cache for /data/*.
  return NextResponse.rewrite(new URL(target));
}

function wwwRedirect(request: NextRequest): NextResponse | null {
  const host = request.headers.get("host") ?? "";
  const siteUrl = process.env.NEXT_PUBLIC_SITE_URL?.replace(/\/$/, "");
  if (!siteUrl) return null;

  let canonicalHost: string;
  try {
    canonicalHost = new URL(siteUrl).host;
  } catch {
    return null;
  }

  if (host !== `www.${canonicalHost}`) return null;

  const url = request.nextUrl.clone();
  url.host = canonicalHost;
  url.protocol = "https:";
  return NextResponse.redirect(url, 301);
}

function isMetadataRoute(pathname: string): boolean {
  const base = pathname.split("?")[0];
  return (
    base === "/opengraph-image" ||
    base === "/twitter-image" ||
    base === "/sitemap.xml" ||
    base === "/robots.txt" ||
    base === "/manifest.webmanifest"
  );
}

/**
 * Mapa, Tu zona, Radar y Cuenta exigen sesión (Supabase Auth en cookies).
 * Verifica el JWT y, si hace falta, renueva la sesión en la respuesta. El
 * bloqueo para quien no ha entrado lo hace el modal en el cliente; los datos
 * privados los protege cada API (`getViewer`).
 */
async function authGate(request: NextRequest): Promise<NextResponse | null> {
  const { pathname } = request.nextUrl;
  if (!isProtectedPath(pathname)) return null;
  const url = process.env.NEXT_PUBLIC_SUPABASE_URL;
  const key = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY;
  if (!url || !key) return null;

  let response = NextResponse.next({ request });
  const supabase = createServerClient(url, key, {
    cookies: {
      getAll: () => request.cookies.getAll(),
      setAll: (list) => {
        for (const { name, value } of list) request.cookies.set(name, value);
        response = NextResponse.next({ request });
        for (const { name, value, options } of list) response.cookies.set(name, value, options);
      },
    },
  });
  // Sin sesión no se redirige: la página se ve un segundo y el modal de acceso
  // se abre encima (AuthModalHost). Aquí solo se verifica y renueva la sesión.
  await supabase.auth.getClaims();
  return response;
}

async function adminGate(request: NextRequest): Promise<NextResponse | null> {
  const { pathname } = request.nextUrl;
  if (!isAdminPath(pathname)) return null;

  const edition = getEdition();
  const radarAdmin = pathname === "/admin/radar" || pathname === "/api/admin/radar";
  const analyticsAccess = pathname === "/admin/analitica" || radarAdmin || isAdminPublicPath(pathname);
  if (edition === "public" && !analyticsAccess) {
    if (pathname.startsWith("/api/admin")) {
      return NextResponse.json({ error: "No disponible" }, { status: 404 });
    }
    const url = request.nextUrl.clone();
    url.pathname = "/en-desarrollo";
    url.searchParams.set("from", pathname);
    return NextResponse.redirect(url);
  }

  if (isAdminPublicPath(pathname)) return NextResponse.next();

  // Local screenshots of /admin/analitica?muestra=1. Production builds set
  // NODE_ENV=production, so this branch is absent there. Bot blocking above
  // is unchanged.
  if (
    process.env.NODE_ENV === "development" &&
    pathname === "/admin/analitica" &&
    request.nextUrl.searchParams.get("muestra") === "1"
  ) {
    return NextResponse.next();
  }

  const ok = await isValidAdminSession(request.cookies.get(ADMIN_COOKIE)?.value);
  if (ok) return NextResponse.next();

  if (pathname.startsWith("/api/admin")) {
    return NextResponse.json({ error: "No autorizado" }, { status: 401 });
  }

  const login = request.nextUrl.clone();
  login.pathname = "/admin/login";
  login.searchParams.set("from", pathname);
  return NextResponse.redirect(login);
}

async function botGuard(request: NextRequest): Promise<NextResponse | null> {
  // Baja en un clic de los correos (RFC 8058): la hace el servidor del proveedor
  // de correo, con un user agent cualquiera o vacío. La ruta solo acepta un token.
  if (request.method === "POST" && request.nextUrl.pathname === "/api/radar/avisos/baja") return null;
  const decision = await decideAccess({
    pathname: request.nextUrl.pathname,
    userAgent: request.headers.get("user-agent"),
    ip: clientIpFrom(request.headers),
  });
  if (decision.action === "allow") return null;

  const headers = new Headers({
    "cache-control": "private, no-store",
    "cdn-cache-control": "no-store",
    "content-type": "text/plain; charset=utf-8",
    vary: "User-Agent",
    "x-robots-tag": "noindex",
  });
  if (decision.action === "rate_limit") {
    headers.set("retry-after", String(decision.retryAfterSec));
    return new NextResponse("Too Many Requests", { status: 429, headers });
  }
  return new NextResponse("Forbidden", { status: 403, headers });
}

export async function middleware(request: NextRequest) {
  // Static data files never went through bot guard or edition gates.
  if (request.nextUrl.pathname.startsWith("/data/")) return webDataRewrite(request);

  const blocked = await botGuard(request);
  if (blocked) return blocked;

  const www = wwwRedirect(request);
  if (www) return www;

  const { pathname } = request.nextUrl;

  if (isMetadataRoute(pathname)) return NextResponse.next();

  const admin = await adminGate(request);
  if (admin) return admin;

  const auth = await authGate(request);

  const edition = getEdition();
  if (edition === "full") return auth ?? NextResponse.next();

  if (pathname.startsWith("/_next") || pathname.startsWith("/favicon")) {
    return NextResponse.next();
  }

  if (pathname.startsWith("/api")) {
    if (isPublicApiRoute(pathname)) return NextResponse.next();
    return NextResponse.next();
  }

  if (pathname === "/en-desarrollo") return NextResponse.next();

  if (isDevOnlyRoute(pathname)) {
    const url = request.nextUrl.clone();
    url.pathname = "/en-desarrollo";
    url.searchParams.set("from", pathname);
    return NextResponse.redirect(url);
  }

  // Let the router return the existing 404 page for unknown URLs.
  return auth ?? NextResponse.next();
}

export const config = {
  matcher: ["/((?!_next/static|_next/image|favicon.ico|.*\\..*).*)", "/data/:path*"],
};
