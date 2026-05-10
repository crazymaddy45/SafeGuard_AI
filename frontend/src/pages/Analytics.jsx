import { useState, useEffect } from 'react';
import {
    LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip,
    ResponsiveContainer, PieChart, Pie, Cell, AreaChart, Area
} from 'recharts';
import { TrendingUp, PieChart as PieIcon, BarChart3 } from 'lucide-react';
import { complianceAPI, violationsAPI } from '../services/api';
import './Analytics.css';

const COLORS = ['#ef4444', '#f59e0b', '#3b82f6', '#10b981'];

export default function Analytics() {
    const [complianceHistory, setComplianceHistory] = useState([]);
    const [violationStats, setViolationStats] = useState([]);
    const [currentScore, setCurrentScore] = useState(null);
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        fetchData();
        const interval = setInterval(fetchData, 15000);
        return () => clearInterval(interval);
    }, []);

    const fetchData = async () => {
        try {
            const [compRes, currentRes, ppeCountRes, fallCountRes] = await Promise.all([
                complianceAPI.getHistory(0, 50),
                complianceAPI.getCurrent(),
                violationsAPI.getCount('PPE'),
                violationsAPI.getCount('FALL'),
            ]);

            // Format compliance history for chart
            const history = compRes.data.reverse().map((item, idx) => ({
                name: `T-${compRes.data.length - idx}`,
                score: item.score,
                workers: item.worker_count,
                safe: item.safe_time,
                violation: item.violation_time,
            }));
            setComplianceHistory(history);
            setCurrentScore(currentRes.data);

            // Violation breakdown
            setViolationStats([
                { name: 'PPE Violations', value: ppeCountRes.data.count, color: '#ef4444' },
                { name: 'Fall Events', value: fallCountRes.data.count, color: '#f59e0b' },
            ]);
        } catch (err) {
            console.error('Failed to fetch analytics:', err);
        }
        setLoading(false);
    };

    const handleSaveSnapshot = async () => {
        try {
            await complianceAPI.saveSnapshot();
            fetchData();
        } catch (err) {
            console.error('Failed to save snapshot:', err);
        }
    };

    const totalViolations = violationStats.reduce((sum, v) => sum + v.value, 0);

    return (
        <div className="analytics-page animate-fade-in">
            <div className="page-header">
                <div>
                    <h1 className="page-title">Analytics</h1>
                    <p className="page-subtitle">Safety compliance trends and insights</p>
                </div>
                <button className="btn btn-primary" onClick={handleSaveSnapshot}>
                    <BarChart3 size={16} /> Save Snapshot
                </button>
            </div>

            {/* Summary Cards */}
            {currentScore && (
                <div className="analytics-summary">
                    <div className="summary-card glass-card">
                        <span className="summary-label">Current Score</span>
                        <span className={`summary-value ${currentScore.score >= 90 ? 'text-green' :
                                currentScore.score >= 70 ? 'text-orange' : 'text-red'
                            }`}>
                            {currentScore.score}%
                        </span>
                    </div>
                    <div className="summary-card glass-card">
                        <span className="summary-label">Safe Time</span>
                        <span className="summary-value text-green">
                            {Math.round(currentScore.safe_time)}s
                        </span>
                    </div>
                    <div className="summary-card glass-card">
                        <span className="summary-label">Violation Time</span>
                        <span className="summary-value text-red">
                            {Math.round(currentScore.violation_time)}s
                        </span>
                    </div>
                    <div className="summary-card glass-card">
                        <span className="summary-label">Total Violations</span>
                        <span className="summary-value text-orange">{totalViolations}</span>
                    </div>
                </div>
            )}

            {/* Charts Grid */}
            <div className="charts-grid">
                {/* Compliance Trend */}
                <div className="chart-card glass-card">
                    <div className="chart-header">
                        <TrendingUp size={18} />
                        <h3>Compliance Score Trend</h3>
                    </div>
                    <div className="chart-body">
                        {complianceHistory.length > 0 ? (
                            <ResponsiveContainer width="100%" height={280}>
                                <AreaChart data={complianceHistory}>
                                    <defs>
                                        <linearGradient id="scoreGrad" x1="0" y1="0" x2="0" y2="1">
                                            <stop offset="0%" stopColor="#3b82f6" stopOpacity={0.3} />
                                            <stop offset="100%" stopColor="#3b82f6" stopOpacity={0} />
                                        </linearGradient>
                                    </defs>
                                    <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
                                    <XAxis dataKey="name" stroke="#5a6577" fontSize={12} />
                                    <YAxis domain={[0, 100]} stroke="#5a6577" fontSize={12} />
                                    <Tooltip
                                        contentStyle={{
                                            background: '#1a1f2e',
                                            border: '1px solid rgba(255,255,255,0.1)',
                                            borderRadius: '8px',
                                            color: '#f0f4f8',
                                        }}
                                    />
                                    <Area
                                        type="monotone"
                                        dataKey="score"
                                        stroke="#3b82f6"
                                        strokeWidth={2}
                                        fill="url(#scoreGrad)"
                                    />
                                </AreaChart>
                            </ResponsiveContainer>
                        ) : (
                            <div className="chart-empty">
                                <p>No data yet. Save compliance snapshots to build the trend.</p>
                            </div>
                        )}
                    </div>
                </div>

                {/* Violation Distribution */}
                <div className="chart-card glass-card">
                    <div className="chart-header">
                        <PieIcon size={18} />
                        <h3>Violation Distribution</h3>
                    </div>
                    <div className="chart-body">
                        {totalViolations > 0 ? (
                            <ResponsiveContainer width="100%" height={280}>
                                <PieChart>
                                    <Pie
                                        data={violationStats}
                                        cx="50%"
                                        cy="50%"
                                        innerRadius={60}
                                        outerRadius={100}
                                        paddingAngle={5}
                                        dataKey="value"
                                    >
                                        {violationStats.map((entry, idx) => (
                                            <Cell key={idx} fill={entry.color} />
                                        ))}
                                    </Pie>
                                    <Tooltip
                                        contentStyle={{
                                            background: '#1a1f2e',
                                            border: '1px solid rgba(255,255,255,0.1)',
                                            borderRadius: '8px',
                                            color: '#f0f4f8',
                                        }}
                                    />
                                </PieChart>
                            </ResponsiveContainer>
                        ) : (
                            <div className="chart-empty">
                                <p>No violations recorded yet.</p>
                            </div>
                        )}
                        <div className="pie-legend">
                            {violationStats.map((item, idx) => (
                                <div key={idx} className="legend-item">
                                    <span className="legend-dot" style={{ background: item.color }}></span>
                                    <span>{item.name}</span>
                                    <span className="legend-count">{item.value}</span>
                                </div>
                            ))}
                        </div>
                    </div>
                </div>
            </div>
        </div>
    );
}
