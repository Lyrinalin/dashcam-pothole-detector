import axios from 'axios';

const api = axios.create({
  baseURL: '/api/v1',
  timeout: 15_000,
});

// Types
export interface Detection {
  id: string;
  device_id: string;
  timestamp: string;
  class_id: number;
  class_name: string;
  confidence: number;
  severity: string;
  lat: number | null;
  lon: number | null;
  speed_kmh: number;
  verified: boolean;
  fixed: boolean;
  observation_count: number;
  created_at: string;
}

export interface DetectionList {
  items: Detection[];
  total: number;
  page: number;
  page_size: number;
}

export interface Device {
  id: string;
  device_id: string;
  name: string | null;
  is_active: boolean;
  last_seen: string | null;
  last_lat: number | null;
  last_lon: number | null;
  total_detections: number;
  total_distance_km: number;
  model_version: string | null;
  created_at: string;
}

export interface Analytics {
  total_detections: number;
  total_devices: number;
  active_devices: number;
  detections_today: number;
  class_distribution: { class_name: string; count: number; percentage: number }[];
  severity_distribution: { severity: string; count: number }[];
  daily_trend: { date: string; count: number }[];
}

export interface GeoPoint {
  lat: number;
  lon: number;
  class_name: string;
  severity: string;
  confidence: number;
  id: string;
}

// API functions
export const fetchDetections = async (params: Record<string, any> = {}): Promise<DetectionList> => {
  const { data } = await api.get('/detections', { params });
  return data;
};

export const fetchAnalytics = async (days = 30): Promise<Analytics> => {
  const { data } = await api.get('/analytics', { params: { days } });
  return data;
};

export const fetchDevices = async (): Promise<{ items: Device[]; total: number }> => {
  const { data } = await api.get('/devices');
  return data;
};

export const fetchGeoPoints = async (lat: number, lon: number, radius = 5000): Promise<{ points: GeoPoint[] }> => {
  const { data } = await api.get('/detections/geo/points', { params: { lat, lon, radius_m: radius } });
  return data;
};

export default api;
