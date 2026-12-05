'use client';

import {useEffect, useMemo} from 'react';
import {Circle, CircleMarker, MapContainer, Tooltip, useMap} from 'react-leaflet';
import {HomesBasemapLayer} from '@/components/map/HomesBasemapLayer';
import {HOMES_MAP_MAX_ZOOM, HOMES_MAP_MIN_ZOOM} from '@/lib/map-tiles';
import {recordTypeLabel, type RadarNear, type RadarPoint} from '@/lib/radar';
import 'leaflet/dist/leaflet.css';
import {formatNumber} from './radarFormat';
import {PHASE_ORDER, phaseTone} from './radarTheme';
import styles from './RadarApp.module.css';

function FitResults({points, center}: {points: RadarPoint[]; center?: RadarNear | null}) {
  const map = useMap();
  useEffect(() => {
    // Búsqueda por dirección: el encuadre es el círculo de búsqueda, no los puntos.
    if (center) {
      const dLat = center.radius / 111000, dLng = center.radius / (111000 * Math.cos(center.lat * Math.PI / 180));
      map.fitBounds([[center.lat - dLat, center.lng - dLng], [center.lat + dLat, center.lng + dLng]], {padding: [20, 20]});
    } else if (points.length) map.fitBounds(points.map(p => [p.lat, p.lng]), {padding: [30, 30], maxZoom: 15});
  }, [map, points, center]);
  return null;
}

/** `center`: búsqueda por dirección (se dibuja el radio). `licencias`: puntos de licencias, sin fases. */
export default function RadarMap({points, onOpen, center = null, licencias = false, licencePoints = []}: {
  points: RadarPoint[]; onOpen: (id: string) => void; center?: RadarNear | null; licencias?: boolean;
  /** Capa de licencias bajo las operaciones (vista «Todo»). */
  licencePoints?: RadarPoint[];
}) {
  // Memorizado: un array nuevo en cada render haría que el mapa se reencuadrara solo y pelease con el usuario.
  const fitPoints = useMemo(() => licencePoints.length ? [...points, ...licencePoints] : points, [points, licencePoints]);
  return (
    <div className={`homes-map-shell ${styles.mapCanvas}`}>
      <MapContainer center={[40.2, -3.7]} zoom={6} minZoom={HOMES_MAP_MIN_ZOOM} maxZoom={HOMES_MAP_MAX_ZOOM} scrollWheelZoom={false}>
        <HomesBasemapLayer />
        <FitResults points={fitPoints} center={center} />
        {licencePoints.map(p => (
          <CircleMarker key={p.id} center={[p.lat, p.lng]} radius={4}
            pathOptions={{color: '#fffdf8', weight: 1, fillColor: '#4f7339', fillOpacity: .75}}>
            <Tooltip direction="top" offset={[0, -4]} className={styles.mapTip}>
              <strong>{p.title}</strong><span>Licencia{p.municipality ? ` · ${p.municipality}` : ''}</span>
            </Tooltip>
          </CircleMarker>
        ))}
        {center && <>
          <Circle center={[center.lat, center.lng]} radius={center.radius} pathOptions={{color: '#1f4f53', weight: 1.5, fillColor: '#1f4f53', fillOpacity: .06, dashArray: '4 4'}} />
          <CircleMarker center={[center.lat, center.lng]} radius={6} pathOptions={{color: '#fffdf8', weight: 2, fillColor: '#c2410c', fillOpacity: 1}}>
            <Tooltip direction="top" offset={[0, -6]} className={styles.mapTip}><strong>{center.label || 'Dirección buscada'}</strong></Tooltip>
          </CircleMarker>
        </>}
        {points.map(p => (
          <CircleMarker key={p.id} center={[p.lat, p.lng]}
            radius={p.homes && p.homes >= 500 ? 10 : p.precise ? 7 : 5}
            pathOptions={p.precise
              ? {color: '#fffdf8', weight: 2, fillColor: phaseTone(p.phase).ink, fillOpacity: .95}
              : {color: phaseTone(p.phase).ink, weight: 1.5, fillColor: '#fffdf8', fillOpacity: .85, dashArray: '2 2'}}
            eventHandlers={{click: () => onOpen(p.id)}}>
            <Tooltip direction="top" offset={[0, -6]} className={styles.mapTip}>
              <strong>{p.title}</strong>
              <span>{[licencias ? 'Licencia' : p.phase || recordTypeLabel(p.recordType), p.municipality].filter(Boolean).join(' · ')}{p.homes ? ` · ${formatNumber(p.homes)} viviendas` : ''}</span>
              {!p.precise && !licencias && <span>Ubicación aproximada: centro del municipio</span>}
            </Tooltip>
          </CircleMarker>
        ))}
      </MapContainer>
      {!licencias && <div className={styles.mapLegend} aria-hidden>
        {PHASE_ORDER.filter(phase => points.some(p => p.phase === phase)).map(phase =>
          <span key={phase}><i style={{background: phaseTone(phase).ink}} />{phase}</span>)}
        {licencePoints.length > 0 && <span><i style={{background: '#4f7339', borderRadius: 2}} />Licencias</span>}
        {!center && <span><i className={styles.legendApprox} />Ubicación aproximada</span>}
      </div>}
    </div>
  );
}
