'use client';

import {useEffect} from 'react';
import {CircleMarker, MapContainer, Tooltip, useMap} from 'react-leaflet';
import {HomesBasemapLayer} from '@/components/map/HomesBasemapLayer';
import {HOMES_MAP_MAX_ZOOM, HOMES_MAP_MIN_ZOOM} from '@/lib/map-tiles';
import type {RadarPoint} from '@/lib/radar';
import 'leaflet/dist/leaflet.css';
import {formatNumber} from './radarFormat';
import {PHASE_ORDER, phaseTone} from './radarTheme';
import styles from './RadarApp.module.css';

function FitResults({points}: {points: RadarPoint[]}) {
  const map = useMap();
  useEffect(() => {
    if (points.length) map.fitBounds(points.map(p => [p.lat, p.lng]), {padding: [30, 30], maxZoom: 15});
  }, [map, points]);
  return null;
}

export default function RadarMap({points, onOpen}: {points: RadarPoint[]; onOpen: (id: string) => void}) {
  return (
    <div className={`homes-map-shell ${styles.mapCanvas}`}>
      <MapContainer center={[40.2, -3.7]} zoom={6} minZoom={HOMES_MAP_MIN_ZOOM} maxZoom={HOMES_MAP_MAX_ZOOM} scrollWheelZoom={false}>
        <HomesBasemapLayer />
        <FitResults points={points} />
        {points.map(p => (
          <CircleMarker key={p.id} center={[p.lat, p.lng]}
            radius={p.homes && p.homes >= 500 ? 10 : p.precise ? 7 : 5}
            pathOptions={p.precise
              ? {color: '#fffdf8', weight: 2, fillColor: phaseTone(p.phase).ink, fillOpacity: .95}
              : {color: phaseTone(p.phase).ink, weight: 1.5, fillColor: '#fffdf8', fillOpacity: .85, dashArray: '2 2'}}
            eventHandlers={{click: () => onOpen(p.id)}}>
            <Tooltip direction="top" offset={[0, -6]} className={styles.mapTip}>
              <strong>{p.title}</strong>
              <span>{p.phase} · {p.municipality}{p.homes ? ` · ${formatNumber(p.homes)} viviendas` : ''}</span>
              {!p.precise && <span>Ubicación aproximada: centro del municipio</span>}
            </Tooltip>
          </CircleMarker>
        ))}
      </MapContainer>
      <div className={styles.mapLegend} aria-hidden>
        {PHASE_ORDER.filter(phase => points.some(p => p.phase === phase)).map(phase =>
          <span key={phase}><i style={{background: phaseTone(phase).ink}} />{phase}</span>)}
        <span><i className={styles.legendApprox} />Ubicación aproximada</span>
      </div>
    </div>
  );
}
