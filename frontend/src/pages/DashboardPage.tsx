import { useQuery } from '@tanstack/react-query';
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
  PieChart, Pie, Cell, AreaChart, Area,
} from 'recharts';
import { AlertTriangle, Cpu, TrendingUp, Calendar } from 'lucide-react';
import { fetchAnalytics, type Analytics } from '../api';

const SEVERITY_COLORS: Record<string, string> = {
  critical: '#ef4444',
  high: '#f97316',
  medium: '#eab308',
  low: '#22c55e',
};

const CLASS_COLORS = ['#3b82f6', '#8b5cf6', '#ec4899', '#06b6d4', '#f97316', '#22c55e'];

// Demo data for when API is not available
const DEMO_DATA: Analytics = {
  total_detections: 1847,
  total_devices: 12,
  active_devices: 5,
  detections_today: 43,
  class_distribution: [
    { class_name: 'pothole', count: 682, percentage: 36.9 },
    { class_name: 'crack_longitudinal', count: 425, percentage: 23.0 },
    { class_name: 'crack_alligator', count: 318, percentage: 17.2 },
    { class_name: 'crack_transverse', count: 211, percentage: 11.4 },
    { class_name: 'patch_deteriorated', count: 134, percentage: 7.3 },
    { class_name: 'marking_faded', count: 77, percentage: 4.2 },
  ],
  severity_distribution: [
    { severity: 'critical', count: 245 },
    { severity: 'high', count: 487 },
    { severity: 'medium', count: 721 },
    { severity: 'low', count: 394 },
  ],
  daily_trend: Array.from({ length: 30 }, (_, i) => ({
    date: new Date(Date.now() - (29 - i) * 86400000).toISOString().slice(0, 10),
    count: Math.floor(Math.random() * 80 + 20),
  })),
};

function StatCard({ icon: Icon, label, value, sub, color }: {
  icon: any; label: string; value: string | number; sub?: string; color: string;
}) {
  return (
    <div className="card-hover">
      <div className="flex items-start justify-between">
        <div>
          <p className="text-xs text-gray-500 uppercase tracking-wider">{label}</p>
          <p className="stat-value mt-1">{value}</p>
          {sub && <p className="text-xs text-gray-500 mt-1">{sub}</p>}
        </div>
        <div className={`p-2.5 rounded-lg bg-gradient-to-br ${color}`}>
          <Icon className="w-5 h-5 text-white" />
        </div>
      </div>
    </div>
  );
}

export default function DashboardPage() {
  const { data, isLoading } = useQuery({
    queryKey: ['analytics'],
    queryFn: () => fetchAnalytics(30),
    placeholderData: DEMO_DATA,
  });

  const analytics = data || DEMO_DATA;

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold">Панель мониторинга</h2>
        <p className="text-sm text-gray-500 mt-1">Состояние дорожного покрытия за последние 30 дней</p>
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard
          icon={AlertTriangle}
          label="Всего детекций"
          value={analytics.total_detections.toLocaleString()}
          color="from-red-500 to-orange-500"
        />
        <StatCard
          icon={Calendar}
          label="Сегодня"
          value={analytics.detections_today}
          color="from-blue-500 to-cyan-500"
        />
        <StatCard
          icon={Cpu}
          label="Устройства"
          value={`${analytics.active_devices} / ${analytics.total_devices}`}
          sub="активные / всего"
          color="from-violet-500 to-purple-500"
        />
        <StatCard
          icon={TrendingUp}
          label="Средний тренд"
          value={`~${Math.round(analytics.daily_trend.reduce((s, d) => s + d.count, 0) / analytics.daily_trend.length)}`}
          sub="детекций/день"
          color="from-green-500 to-emerald-500"
        />
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Daily Trend */}
        <div className="card">
          <h3 className="text-sm font-semibold text-gray-300 mb-4">Ежедневный тренд</h3>
          <ResponsiveContainer width="100%" height={240}>
            <AreaChart data={analytics.daily_trend}>
              <defs>
                <linearGradient id="colorCount" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#3b82f6" stopOpacity={0.3} />
                  <stop offset="95%" stopColor="#3b82f6" stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
              <XAxis dataKey="date" tick={{ fill: '#64748b', fontSize: 10 }} tickFormatter={(v) => v.slice(5)} />
              <YAxis tick={{ fill: '#64748b', fontSize: 10 }} />
              <Tooltip
                contentStyle={{ backgroundColor: '#1e293b', border: '1px solid #334155', borderRadius: 8 }}
                labelStyle={{ color: '#94a3b8' }}
              />
              <Area type="monotone" dataKey="count" stroke="#3b82f6" fillOpacity={1} fill="url(#colorCount)" />
            </AreaChart>
          </ResponsiveContainer>
        </div>

        {/* Class Distribution */}
        <div className="card">
          <h3 className="text-sm font-semibold text-gray-300 mb-4">Типы дефектов</h3>
          <ResponsiveContainer width="100%" height={240}>
            <PieChart>
              <Pie
                data={analytics.class_distribution}
                dataKey="count"
                nameKey="class_name"
                cx="50%" cy="50%"
                outerRadius={90}
                innerRadius={50}
                paddingAngle={2}
              >
                {analytics.class_distribution.map((_, i) => (
                  <Cell key={i} fill={CLASS_COLORS[i % CLASS_COLORS.length]} />
                ))}
              </Pie>
              <Tooltip
                contentStyle={{ backgroundColor: '#1e293b', border: '1px solid #334155', borderRadius: 8 }}
              />
            </PieChart>
          </ResponsiveContainer>
          <div className="flex flex-wrap gap-3 mt-2 justify-center">
            {analytics.class_distribution.map((c, i) => (
              <div key={c.class_name} className="flex items-center gap-1.5 text-xs text-gray-400">
                <span className="w-2.5 h-2.5 rounded-full" style={{ backgroundColor: CLASS_COLORS[i] }} />
                {c.class_name} ({c.percentage}%)
              </div>
            ))}
          </div>
        </div>

        {/* Severity Bar Chart */}
        <div className="card lg:col-span-2">
          <h3 className="text-sm font-semibold text-gray-300 mb-4">Распределение по критичности</h3>
          <ResponsiveContainer width="100%" height={200}>
            <BarChart data={analytics.severity_distribution} layout="vertical">
              <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
              <XAxis type="number" tick={{ fill: '#64748b', fontSize: 10 }} />
              <YAxis dataKey="severity" type="category" tick={{ fill: '#94a3b8', fontSize: 12 }} width={80} />
              <Tooltip
                contentStyle={{ backgroundColor: '#1e293b', border: '1px solid #334155', borderRadius: 8 }}
              />
              <Bar dataKey="count" radius={[0, 6, 6, 0]}>
                {analytics.severity_distribution.map((entry) => (
                  <Cell key={entry.severity} fill={SEVERITY_COLORS[entry.severity] || '#64748b'} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  );
}
