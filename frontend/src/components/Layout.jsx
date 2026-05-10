import { NavLink, Outlet } from 'react-router-dom';
import {
    LayoutDashboard,
    AlertTriangle,
    BarChart3,
    Camera,
    Settings,
    ShieldCheck,
    Activity,
} from 'lucide-react';
import './Layout.css';

const navItems = [
    { path: '/', icon: LayoutDashboard, label: 'Dashboard' },
    { path: '/violations', icon: AlertTriangle, label: 'Violations' },
    { path: '/analytics', icon: BarChart3, label: 'Analytics' },
    { path: '/evidence', icon: Camera, label: 'Evidence' },
    { path: '/settings', icon: Settings, label: 'Settings' },
];

export default function Layout() {
    return (
        <div className="app-layout">
            {/* ── Sidebar ── */}
            <aside className="sidebar">
                <div className="sidebar-header">
                    <div className="logo-icon">
                        <ShieldCheck size={28} />
                    </div>
                    <div className="logo-text">
                        <h1>SafeGuard</h1>
                        <span>AI Monitor</span>
                    </div>
                </div>

                <nav className="sidebar-nav">
                    {navItems.map(({ path, icon: Icon, label }) => (
                        <NavLink
                            key={path}
                            to={path}
                            end={path === '/'}
                            className={({ isActive }) =>
                                `nav-item ${isActive ? 'nav-active' : ''}`
                            }
                        >
                            <Icon size={20} />
                            <span>{label}</span>
                        </NavLink>
                    ))}
                </nav>

                <div className="sidebar-footer">
                    <div className="system-status">
                        <Activity size={14} className="status-pulse" />
                        <span>System Active</span>
                    </div>
                </div>
            </aside>

            {/* ── Main Content ── */}
            <main className="main-content">
                <Outlet />
            </main>
        </div>
    );
}
