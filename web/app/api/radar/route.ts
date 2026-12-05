import {radarDetail, radarExport, radarLicenses, radarOptions, radarRecords, radarSearch, redactOpportunity} from '@/lib/radar-live';
import {basicFilters, readFilters, readNear, radarCsv, type RadarAccess, type RadarLicensePage, type RadarOpportunity, type RadarSort} from '@/lib/radar';
import {adminRpc} from '@/lib/radar-server/admin';
import {allowedScope, getViewer, isShowcase, missingZone, zoneQuery, zonesForPlan, type RadarViewer} from '@/lib/radar-server/account';

export const runtime = 'nodejs';

const SORTS: RadarSort[] = ['date', 'homes', 'buildable', 'title', 'completeness'];

function validIds(value: unknown): string[] {
  if (!Array.isArray(value) || value.length > 1000) return [];
  return [...new Set(value.filter((id): id is string => typeof id === 'string' && id.length > 0 && id.length <= 200))];
}

/** Una ficha está dentro de la zona contratada (o el plan no restringe zona). */
function inZone(viewer: RadarViewer, o: RadarOpportunity) {
  if (viewer.plan.zone.type === 'nacional') return true;
  // Un plan por zona sin zona elegida no ve nada completo hasta que la elija.
  const zones = viewer.account ? zonesForPlan(viewer.plan, viewer.account.zonas) : [];
  if (!zones.length) return false;
  return zones.some(zone => zone.type === 'provincia' ? zone.value === o.province
    : zone.type === 'distrito' ? zone.value === o.districtKey : zone.value === o.municipalityKey);
}

/** Las fichas sueltas (detalle, cartera) no traen su distrito: se lee del índice si la zona tiene distritos. */
async function withDistricts(viewer: RadarViewer, rows: RadarOpportunity[]) {
  const zones = viewer.account ? zonesForPlan(viewer.plan, viewer.account.zonas) : [];
  const ids = rows.filter(o => o.municipalityKey === 'madrid' && o.districtKey === undefined).map(o => o.id);
  if (!ids.length || !zones.some(zone => zone.type === 'distrito')) return rows;
  const keys = await adminRpc<Record<string, string>>('radar_distritos', {p_ids: ids});
  return rows.map(o => ids.includes(o.id) ? {...o, districtKey: keys[o.id] || null} : o);
}

/**
 * Proyectos que la cuenta sigue: sin fichas completas en su plan (gratis), los
 * que sigue sí las ven completas. Se leen en el servidor, no se fían del cliente.
 */
async function followedByAccount(viewer: RadarViewer): Promise<Set<string>> {
  if ((viewer.plan.fullCards && !missingZone(viewer)) || !viewer.user || !viewer.account) return new Set();
  const space = await adminRpc<{items: {opportunity_id: string}[]}>('radar_espacio', {p_user: viewer.user.id});
  return new Set((space?.items || []).slice(0, viewer.plan.maxPortfolio).map(item => item.opportunity_id));
}

function present(viewer: RadarViewer, o: RadarOpportunity, followed: Set<string>) {
  if (followed.has(o.id)) return o;
  return viewer.plan.fullCards && inZone(viewer, o) ? o : redactOpportunity(o);
}

export async function POST(request: Request) {
  let input;
  try {
    const body = await request.text();
    if (body.length > 120_000) return Response.json({error: 'Consulta demasiado larga.'}, {status: 413});
    input = JSON.parse(body);
  } catch {
    return Response.json({error: 'Consulta inválida.'}, {status: 400});
  }
  if (!input || typeof input !== 'object') return Response.json({error: 'Consulta inválida.'}, {status: 400});

  try {
    if (input.action === 'info') return Response.json(await radarOptions());
    const viewer = await getViewer(request);

    if (input.action === 'records') {
      const [records, mine] = await Promise.all([radarRecords(validIds(input.ids)), followedByAccount(viewer)]);
      return Response.json((await withDistricts(viewer, records)).map(record => present(viewer, record, mine)));
    }
    if (input.action === 'detail') {
      const [id] = validIds([input.id]);
      const [record, mine] = await Promise.all([id ? radarDetail(id) : null, followedByAccount(viewer)]);
      return record ? Response.json(present(viewer, (await withDistricts(viewer, [record]))[0], mine)) : Response.json({error: 'Ficha no encontrada.'}, {status: 404});
    }

    const requestedFilters = readFilters(input.filters);
    if (!requestedFilters) return Response.json({error: 'Filtros inválidos.'}, {status: 400});
    const filters = viewer.plan.advancedFilters ? requestedFilters : basicFilters(requestedFilters);
    if (!filters) return Response.json({error: 'Filtros inválidos.'}, {status: 400});
    const followed = validIds(input.followed);
    // Sin fichas completas no se ordena por cifras que no se ven.
    const allowedSorts: RadarSort[] = viewer.plan.fullCards && !missingZone(viewer) ? SORTS : ['date', 'title'];
    const sort: RadarSort = allowedSorts.includes(input.sort) ? input.sort : 'date';
    const scope = allowedScope(viewer, filters.alcance);
    const zone = zoneQuery(viewer);
    const query = {...filters, alcance: scope};

    if (input.action === 'export') {
      if (!viewer.plan.exportRows) return Response.json({error: 'La exportación está incluida desde el plan Profesional.', code: 'plan_limit'}, {status: 403});
      if (missingZone(viewer)) return Response.json({error: 'Elige tu zona en Mi cuenta para exportar.', code: 'zone_required'}, {status: 403});
      const rows = await radarExport(query, sort, followed, zone || {}, viewer.plan.exportRows);
      return new Response(radarCsv(rows, {}), {
        headers: {'Content-Type': 'text/csv; charset=utf-8', 'Content-Disposition': 'attachment; filename="homes-radar.csv"'},
      });
    }
    if (input.action !== 'search') return Response.json({error: 'Consulta inválida.'}, {status: 400});

    const showcase = isShowcase(viewer);
    const requested = Number.isSafeInteger(input.page) && input.page >= 1 ? input.page : 1;
    const licensePage = Number.isSafeInteger(input.licensePage) && input.licensePage >= 1 ? input.licensePage : 1;
    // Búsqueda por dirección: lo que hay alrededor del punto elegido.
    const near = readNear(input.near);
    const [result, mine, licenses] = await Promise.all([
      radarSearch(query, sort, showcase ? 1 : requested, input.map === true, followed, zone || {}, near),
      followedByAccount(viewer),
      // Las licencias no deben tumbar la búsqueda: si fallan, salen los proyectos solos.
      radarLicenses(query, showcase ? 1 : licensePage, input.map === true, zone || {}, near).catch((error): RadarLicensePage | null => {
        console.error('[radar] licencias', error);
        return null;
      }),
    ]);
    const access: RadarAccess = {
      plan: viewer.plan.id,
      signedIn: Boolean(viewer.account),
      showcase,
      fullCards: viewer.plan.fullCards,
      zones: viewer.account ? zonesForPlan(viewer.plan, viewer.account.zonas) : [],
      scope,
      scopeLimited: scope !== filters.alcance,
    };
    const fullView = viewer.plan.fullCards && !missingZone(viewer);
    return Response.json({
      ...result,
      rows: result.rows.map(row => present(viewer, row, mine)),
      // Los puntos del mapa no llevan cifras si el plan no las incluye.
      points: fullView ? result.points : (result.points || []).map(point => ({...point, homes: null})),
      // El escaparate no recorre páginas: muestra cuántas hay, no su contenido.
      page: showcase ? 1 : result.page,
      // El titular de la licencia es información de la ficha completa.
      licenses: licenses && {...licenses, page: showcase ? 1 : licenses.page, rows: fullView ? licenses.rows : licenses.rows.map(row => ({...row, holder: null}))},
      access,
    });
  } catch (error) {
    console.error('[radar]', error);
    return Response.json({error: 'El catálogo no está disponible en este momento.'}, {status: 503});
  }
}
