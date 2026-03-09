import { useQuery } from '@tanstack/react-query';
import { fetchDetections, type Detection } from '../api';
import { useState } from 'react';
import clsx from 'clsx';

const SEVERITY_BADGE: Record<string, string> = {
  critical: 'badge-critical',
  high: 'badge-high',
  medium: 'badge-medium',
  low: 'badge-low',
};

const DEMO_DETECTIONS: Detection[] = Array.from({ length: 20 }, (_, i) => ({
  id: `demo-${i}`,
  device_id: `dev-00${(i % 3) + 1}`,
  timestamp: new Date(Date.now() - i * 3600000).toISOString(),
  class_id: i % 6,
  class_name: ['pothole', 'crack_longitudinal', 'crack_transverse', 'crack_alligator', 'patch_deteriorated', 'marking_faded'][i % 6],
  confidence: 0.55 + Math.random() * 0.4,
  severity: ['critical', 'high', 'medium', 'low'][i % 4],
  lat: 55.7558 + (Math.random() - 0.5) * 0.05,
  lon: 37.6173 + (Math.random() - 0.5) * 0.05,
  speed_kmh: 20 + Math.random() * 40,
  verified: i % 5 === 0,
  fixed: i % 8 === 0,
  observation_count: Math.ceil(Math.random() * 5),
  created_at: new Date(Date.now() - i * 3600000).toISOString(),
}));

export default function DetectionsPage() {
  const [page, setPage] = useState(1);
  const [filterClass, setFilterClass] = useState('');

  const { data, isLoading } = useQuery({
    queryKey: ['detections', page, filterClass],
    queryFn: () => fetchDetections({ page, page_size: 20, class_name: filterClass || undefined }),
    placeholderData: { items: DEMO_DETECTIONS, total: 100, page: 1, page_size: 20 },
  });

  const detections = data?.items || DEMO_DETECTIONS;
  const total = data?.total || 100;

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold">Детекции</h2>
          <p className="text-sm text-gray-500">{total} записей</p>
        </div>
        <select
          className="input w-48"
          value={filterClass}
          onChange={(e) => { setFilterClass(e.target.value); setPage(1); }}
        >
          <option value="">Все типы</option>
          <option value="pothole">Яма</option>
          <option value="crack_longitudinal">Прод. трещина</option>
          <option value="crack_transverse">Попер. трещина</option>
          <option value="crack_alligator">Сетка трещин</option>
          <option value="patch_deteriorated">Заплатка</option>
          <option value="marking_faded">Разметка</option>
        </select>
      </div>

      {/* Table */}
      <div className="card p-0 overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-surface-700/50">
              <th className="text-left px-4 py-3 text-gray-500 font-medium">Тип</th>
              <th className="text-left px-4 py-3 text-gray-500 font-medium">Критичность</th>
              <th className="text-left px-4 py-3 text-gray-500 font-medium">Уверенность</th>
              <th className="text-left px-4 py-3 text-gray-500 font-medium">Устройство</th>
              <th className="text-left px-4 py-3 text-gray-500 font-medium">Координаты</th>
              <th className="text-left px-4 py-3 text-gray-500 font-medium">Время</th>
              <th className="text-left px-4 py-3 text-gray-500 font-medium">Статус</th>
            </tr>
          </thead>
          <tbody>
            {detections.map((det) => (
              <tr
                key={det.id}
                className="border-b border-surface-800/50 hover:bg-surface-800/50 transition-colors"
              >
                <td className="px-4 py-3">
                  <span className="font-mono text-xs">{det.class_name}</span>
                </td>
                <td className="px-4 py-3">
                  <span className={SEVERITY_BADGE[det.severity] || 'badge bg-gray-500/20 text-gray-400'}>
                    {det.severity}
                  </span>
                </td>
                <td className="px-4 py-3">
                  <div className="flex items-center gap-2">
                    <div className="w-16 h-1.5 bg-surface-700 rounded-full overflow-hidden">
                      <div
                        className="h-full bg-primary-500 rounded-full"
                        style={{ width: `${det.confidence * 100}%` }}
                      />
                    </div>
                    <span className="text-xs text-gray-400">{(det.confidence * 100).toFixed(0)}%</span>
                  </div>
                </td>
                <td className="px-4 py-3 text-xs text-gray-400">{det.device_id}</td>
                <td className="px-4 py-3 text-xs font-mono text-gray-500">
                  {det.lat ? `${det.lat.toFixed(4)}, ${det.lon?.toFixed(4)}` : '—'}
                </td>
                <td className="px-4 py-3 text-xs text-gray-400">
                  {new Date(det.timestamp).toLocaleString('ru-RU')}
                </td>
                <td className="px-4 py-3">
                  <div className="flex gap-1.5">
                    {det.verified && (
                      <span className="badge bg-blue-500/20 text-blue-400 border border-blue-500/30">✓</span>
                    )}
                    {det.fixed && (
                      <span className="badge bg-green-500/20 text-green-400 border border-green-500/30">✓ Исправлено</span>
                    )}
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Pagination */}
      <div className="flex items-center justify-between">
        <p className="text-xs text-gray-500">
          Страница {page} из {Math.ceil(total / 20)}
        </p>
        <div className="flex gap-2">
          <button
            className="btn-outline text-xs"
            disabled={page <= 1}
            onClick={() => setPage(page - 1)}
          >
            ← Назад
          </button>
          <button
            className="btn-outline text-xs"
            disabled={page >= Math.ceil(total / 20)}
            onClick={() => setPage(page + 1)}
          >
            Далее →
          </button>
        </div>
      </div>
    </div>
  );
}
