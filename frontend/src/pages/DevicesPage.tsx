import { useQuery } from '@tanstack/react-query';
import { fetchDevices, type Device } from '../api';
import { Cpu, Wifi, WifiOff, MapPin } from 'lucide-react';
import clsx from 'clsx';

const DEMO_DEVICES: Device[] = [
  {
    id: '1', device_id: 'dev-001', name: 'Камера #1 (МАЗ-544)',
    is_active: true, last_seen: new Date().toISOString(),
    last_lat: 55.7558, last_lon: 37.6173,
    total_detections: 682, total_distance_km: 234.5,
    model_version: 'yolov8m-v1.2', created_at: '2024-12-01',
  },
  {
    id: '2', device_id: 'dev-002', name: 'Камера #2 (ГАЗель)',
    is_active: true, last_seen: new Date(Date.now() - 3600000).toISOString(),
    last_lat: 55.7700, last_lon: 37.6400,
    total_detections: 425, total_distance_km: 178.2,
    model_version: 'yolov8m-v1.2', created_at: '2024-12-15',
  },
  {
    id: '3', device_id: 'dev-003', name: 'Камера #3 (Тест)',
    is_active: false, last_seen: new Date(Date.now() - 86400000 * 3).toISOString(),
    last_lat: null, last_lon: null,
    total_detections: 89, total_distance_km: 45.1,
    model_version: 'yolov8m-v1.0', created_at: '2025-01-10',
  },
];

export default function DevicesPage() {
  const { data } = useQuery({
    queryKey: ['devices'],
    queryFn: fetchDevices,
    placeholderData: { items: DEMO_DEVICES, total: 3 },
  });

  const devices = data?.items || DEMO_DEVICES;

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold">Устройства</h2>
        <p className="text-sm text-gray-500">{devices.length} зарегистрировано</p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
        {devices.map((device) => (
          <div key={device.id} className="card-hover">
            <div className="flex items-start justify-between">
              <div className="flex items-center gap-3">
                <div className={clsx(
                  'p-2.5 rounded-lg',
                  device.is_active
                    ? 'bg-green-500/20 text-green-400'
                    : 'bg-gray-500/20 text-gray-500'
                )}>
                  <Cpu className="w-5 h-5" />
                </div>
                <div>
                  <h3 className="font-semibold text-white text-sm">{device.name || device.device_id}</h3>
                  <p className="text-xs font-mono text-gray-500">{device.device_id}</p>
                </div>
              </div>
              <div className={clsx(
                'flex items-center gap-1 text-xs',
                device.is_active ? 'text-green-400' : 'text-gray-500'
              )}>
                {device.is_active ? <Wifi className="w-3.5 h-3.5" /> : <WifiOff className="w-3.5 h-3.5" />}
                {device.is_active ? 'Онлайн' : 'Оффлайн'}
              </div>
            </div>

            <div className="mt-4 grid grid-cols-2 gap-3">
              <div>
                <p className="text-xs text-gray-500">Детекции</p>
                <p className="text-lg font-bold text-white">{device.total_detections.toLocaleString()}</p>
              </div>
              <div>
                <p className="text-xs text-gray-500">Пробег</p>
                <p className="text-lg font-bold text-white">{device.total_distance_km.toFixed(1)} км</p>
              </div>
            </div>

            <div className="mt-3 pt-3 border-t border-surface-700/50 space-y-1.5">
              <div className="flex items-center justify-between text-xs">
                <span className="text-gray-500">Модель</span>
                <span className="font-mono text-gray-400">{device.model_version || '—'}</span>
              </div>
              {device.last_lat && (
                <div className="flex items-center justify-between text-xs">
                  <span className="text-gray-500 flex items-center gap-1">
                    <MapPin className="w-3 h-3" /> Позиция
                  </span>
                  <span className="font-mono text-gray-400">
                    {device.last_lat.toFixed(4)}, {device.last_lon?.toFixed(4)}
                  </span>
                </div>
              )}
              <div className="flex items-center justify-between text-xs">
                <span className="text-gray-500">Последний раз</span>
                <span className="text-gray-400">
                  {device.last_seen ? new Date(device.last_seen).toLocaleString('ru-RU') : '—'}
                </span>
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
