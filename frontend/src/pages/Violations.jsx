import { useState, useEffect } from 'react';
import { AlertTriangle, Clock, HardHat, Shirt, UserX, Trash2 } from 'lucide-react';
import { violationsAPI } from '../services/api';
import './Violations.css';

const typeIcons = {
    PPE: AlertTriangle,
    FALL: UserX,
};

const severityClass = {
    LOW: 'badge-info',
    MEDIUM: 'badge-warning',
    HIGH: 'badge-danger',
    CRITICAL: 'badge-danger',
};

export default function Violations() {
    const [violations, setViolations] = useState([]);
    const [filter, setFilter] = useState('ALL');
    const [loading, setLoading] = useState(true);
    const [totalCount, setTotalCount] = useState(0);

    const fetchViolations = async () => {
        setLoading(true);
        try {
            const typeParam = filter === 'ALL' ? null : filter;
            const [res, countRes] = await Promise.all([
                violationsAPI.getAll(0, 100, typeParam),
                violationsAPI.getCount(typeParam),
            ]);
            setViolations(res.data);
            setTotalCount(countRes.data.count);
        } catch (err) {
            console.error('Failed to fetch violations:', err);
        }
        setLoading(false);
    };

    useEffect(() => {
        fetchViolations();
        // Poll every 10 seconds
        const interval = setInterval(fetchViolations, 10000);
        return () => clearInterval(interval);
    }, [filter]);

    const handleDelete = async (id) => {
        try {
            await violationsAPI.delete(id);
            setViolations(prev => prev.filter(v => v.id !== id));
            setTotalCount(prev => prev - 1);
        } catch (err) {
            console.error('Failed to delete violation:', err);
        }
    };

    const formatDate = (dateStr) => {
        const d = new Date(dateStr);
        return d.toLocaleDateString('en-US', {
            month: 'short', day: 'numeric', year: 'numeric',
            hour: '2-digit', minute: '2-digit',
        });
    };

    return (
        <div className="violations-page animate-fade-in">
            <div className="page-header">
                <div>
                    <h1 className="page-title">Violations</h1>
                    <p className="page-subtitle">{totalCount} total violations recorded</p>
                </div>
            </div>

            {/* Filters */}
            <div className="filter-bar glass-card">
                {['ALL', 'PPE', 'FALL'].map(f => (
                    <button
                        key={f}
                        className={`filter-btn ${filter === f ? 'filter-active' : ''}`}
                        onClick={() => setFilter(f)}
                    >
                        {f === 'ALL' ? 'All Types' : f === 'PPE' ? 'PPE Violations' : 'Fall Events'}
                    </button>
                ))}
            </div>

            {/* Table */}
            <div className="violations-table-wrapper glass-card">
                {loading ? (
                    <div className="loading-state">
                        <div className="loading-spinner"></div>
                        <p>Loading violations...</p>
                    </div>
                ) : violations.length === 0 ? (
                    <div className="empty-state">
                        <ShieldCheck size={48} />
                        <p>No violations found</p>
                        <span>The zone is fully compliant!</span>
                    </div>
                ) : (
                    <table className="data-table">
                        <thead>
                            <tr>
                                <th>Type</th>
                                <th>Description</th>
                                <th>Severity</th>
                                <th>Track ID</th>
                                <th>Timestamp</th>
                                <th>Evidence</th>
                                <th></th>
                            </tr>
                        </thead>
                        <tbody>
                            {violations.map((v) => {
                                const Icon = typeIcons[v.type] || AlertTriangle;
                                return (
                                    <tr key={v.id} className="violation-row">
                                        <td>
                                            <div className="type-cell">
                                                <Icon size={16} />
                                                <span>{v.type}</span>
                                            </div>
                                        </td>
                                        <td>{v.description}</td>
                                        <td>
                                            <span className={`badge ${severityClass[v.severity] || 'badge-info'}`}>
                                                {v.severity}
                                            </span>
                                        </td>
                                        <td className="mono">{v.track_id ?? '—'}</td>
                                        <td>{formatDate(v.created_at)}</td>
                                        <td>
                                            {v.snapshot_path ? (
                                                <span className="badge badge-safe">📷 Captured</span>
                                            ) : (
                                                <span className="text-muted">—</span>
                                            )}
                                        </td>
                                        <td>
                                            <button
                                                className="icon-btn"
                                                onClick={() => handleDelete(v.id)}
                                                title="Delete violation"
                                            >
                                                <Trash2 size={14} />
                                            </button>
                                        </td>
                                    </tr>
                                );
                            })}
                        </tbody>
                    </table>
                )}
            </div>
        </div>
    );
}

function ShieldCheck(props) {
    return (
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"
            strokeLinecap="round" strokeLinejoin="round" width={props.size} height={props.size}>
            <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" />
            <path d="m9 12 2 2 4-4" />
        </svg>
    );
}
