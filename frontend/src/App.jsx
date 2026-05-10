import { Routes, Route } from 'react-router-dom';
import Layout from './components/Layout';
import Dashboard from './pages/Dashboard';
import Violations from './pages/Violations';
import Analytics from './pages/Analytics';
import Evidence from './pages/Evidence';
import Settings from './pages/Settings';

export default function App() {
    return (
        <Routes>
            <Route path="/" element={<Layout />}>
                <Route index element={<Dashboard />} />
                <Route path="violations" element={<Violations />} />
                <Route path="analytics" element={<Analytics />} />
                <Route path="evidence" element={<Evidence />} />
                <Route path="settings" element={<Settings />} />
            </Route>
        </Routes>
    );
}
