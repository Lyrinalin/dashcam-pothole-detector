import { Routes, Route, Navigate } from 'react-router-dom';
import Layout from './components/Layout';
import DashboardPage from './pages/DashboardPage';
import MapPage from './pages/MapPage';
import DetectionsPage from './pages/DetectionsPage';
import DevicesPage from './pages/DevicesPage';

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Layout />}>
        <Route index element={<Navigate to="/dashboard" replace />} />
        <Route path="dashboard" element={<DashboardPage />} />
        <Route path="map" element={<MapPage />} />
        <Route path="detections" element={<DetectionsPage />} />
        <Route path="devices" element={<DevicesPage />} />
      </Route>
    </Routes>
  );
}
