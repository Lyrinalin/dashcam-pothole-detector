import { useEffect, useState, useMemo } from 'react';
import { MapContainer, TileLayer, CircleMarker, Popup, useMap } from 'react-leaflet';
import { useQuery } from '@tanstack/react-query';
import { fetchGeoPoints, type GeoPoint } from '../api';

const SEVERITY_COLOR: Record<string, string> = {
  critical: '#ef4444',
  high: '#f97316',
  medium: '#eab308',
  low: '#22c55e',
};

const DEMO_POINTS: GeoPoint[] = [
  { lat: 55.7558, lon: 37.6173, class_name: 'pothole', severity: 'critical', confidence: 0.92, id: '1' },
  { lat: 55.7601, lon: 37.6186, class_name: 'crack_longitudinal', severity: 'high', confidence: 0.85, id: '2' },
  { lat: 55.7634, lon: 37.6222, class_name: 'crack_alligator', severity: 'medium', confidence: 0.78, id: '3' },
  { lat: 55.7505, lon: 37.6255, class_name: 'pothole', severity: 'high', confidence: 0.88, id: '4' },
  { lat: 55.7480, lon: 37.6310, class_name: 'patch_deteriorated', severity: 'low', confidence: 0.65, id: '5' },
  { lat: 55.7530, lon: 37.6100, class_name: 'crack_transverse', severity: 'medium', confidence: 0.71, id: '6' },
  { lat: 55.7620, lon: 37.6350, class_name: 'pothole', severity: 'critical', confidence: 0.95, id: '7' },
  { lat: 55.7580, lon: 37.6050, class_name: 'marking_faded', severity: 'low', confidence: 0.62, id: '8' },
];

function MapCenterHandler({ center }: { center: [number, number] }) {
  const map = useMap();
  useEffect(() => { map.setView(center, 14); }, [center, map]);
  return null;
}

export default function MapPage() {
  const center: [number, number] = [55.7558, 37.6173]; // Moscow
  const [filterSeverity, setFilterSeverity] = useState<string>('all');

  const { data } = useQuery({
    queryKey: ['geoPoints', center[0], center[1]],
    queryFn: () => fetchGeoPoints(center[0], center[1], 10000),
    placeholderData: { points: DEMO_POINTS },
  });

  const points = data?.points || DEMO_POINTS;
  const filtered = useMemo(() =>
    filterSeverity === 'all' ? points : points.filter(p => p.severity === filterSeverity),
    [points, filterSeverity]
  );

  return (
    <div className="space-y-4 h-full">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold">Карта дефектов</h2>
          <p className="text-sm text-gray-500">{filtered.length} точек на карте</p>
        </div>
        <div className="flex gap-2">
          {['all', 'critical', 'high', 'medium', 'low'].map((s) => (
            <button
              key={s}
              onClick={() => setFilterSeverity(s)}
              className={`px-3 py-1.5 text-xs rounded-lg transition-colors ${
                filterSeverity === s
                  ? 'bg-primary-600 text-white'
                  : 'bg-surface-800 text-gray-400 hover:text-white'
              }`}
            >
              {s === 'all' ? 'Все' : s}
            </button>
          ))}
        </div>
      </div>

      <div className="card p-0 overflow-hidden" style={{ height: 'calc(100vh - 200px)' }}>
        <MapContainer
          center={center}
          zoom={14}
          style={{ width: '100%', height: '100%' }}
          zoomControl={true}
        >
          <TileLayer
            attribution='&copy; <a href="https://osm.org">OSM</a>'
            url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          />
          <MapCenterHandler center={center} />

          {filtered.map((point) => (
            <CircleMarker
              key={point.id}
              center={[point.lat, point.lon]}
              radius={8}
              pathOptions={{
                color: SEVERITY_COLOR[point.severity] || '#64748b',
                fillColor: SEVERITY_COLOR[point.severity] || '#64748b',
                fillOpacity: 0.7,
                weight: 2,
              }}
            >
              <Popup>
                <div className="text-sm">
                  <p className="font-semibold">{point.class_name}</p>
                  <p>Критичность: <span className="font-medium">{point.severity}</span></p>
                  <p>Уверенность: {(point.confidence * 100).toFixed(0)}%</p>
                  <p className="text-gray-400 text-xs mt-1">
                    {point.lat.toFixed(5)}, {point.lon.toFixed(5)}
                  </p>
                </div>
              </Popup>
            </CircleMarker>
          ))}
        </MapContainer>
      </div>
    </div>
  );
}
