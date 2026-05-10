import { useState, useEffect, useRef } from 'react';
import {
    Users, ShieldCheck, AlertTriangle, Eye, EyeOff,
    Play, Square, VideoOff, Flame, UserX
} from 'lucide-react';
import { streamAPI } from '../services/api';
import './Dashboard.css';

export default function Dashboard() {
    const [metrics, setMetrics] = useState({
        worker_count: 0,
        safety_score: 100,
        active_violations: 0,
        helmet_violations: 0,
        vest_violations: 0,
        glove_violations: 0,
        shoe_violations: 0,
        fall_detected: false,
        privacy_mode: true,
        is_streaming: false,
    });
    const [isStreaming, setIsStreaming] = useState(false);
    const [streamError, setStreamError] = useState(false);
    const eventSourceRef = useRef(null);

    // Connect to SSE for real-time metrics
    useEffect(() => {
        const connectSSE = () => {
            const es = new EventSource('/api/stream/metrics');
            eventSourceRef.current = es;

            es.onmessage = (event) => {
                try {
                    const data = JSON.parse(event.data);
                    setMetrics(data);
                    setIsStreaming(data.is_streaming);
                } catch (e) {
                    console.error('SSE parse error:', e);
                }
            };

            es.onerror = () => {
                es.close();
                // Reconnect after 3 seconds
                setTimeout(connectSSE, 3000);
            };
        };

        connectSSE();
        return () => eventSourceRef.current?.close();
    }, []);

    const handleStart = async () => {
        try {
            await streamAPI.startStream();
            setIsStreaming(true);
            setStreamError(false);
        } catch (err) {
            console.error('Failed to start stream:', err);
        }
    };

    const handleStop = async () => {
        try {
            await streamAPI.stopStream();
            setIsStreaming(false);
        } catch (err) {
            console.error('Failed to stop stream:', err);
        }
    };

    const scoreColor = metrics.safety_score >= 90 ? 'green'
        : metrics.safety_score >= 70 ? 'orange' : 'red';

    return (
        <div className="dashboard">
            {/* ── Header ── */}
            <div className="page-header">
                <div>
                    <h1 className="page-title">Live Monitor</h1>
                    <p className="page-subtitle">Real-time HSE monitoring dashboard</p>
                </div>
                <div className="header-actions">
                    {isStreaming ? (
                        <button className="btn btn-danger" onClick={handleStop}>
                            <Square size={16} /> Stop Stream
                        </button>
                    ) : (
                        <button className="btn btn-primary" onClick={handleStart}>
                            <Play size={16} /> Start Stream
                        </button>
                    )}
                </div>
            </div>

            {/* ── Fall Alert Banner ── */}
            {metrics.fall_detected && (
                <div className="alert-banner alert-critical animate-fade-in">
                    <div className="alert-icon">
                        <UserX size={24} />
                    </div>
                    <div className="alert-content">
                        <h3>⚠️ MAN DOWN DETECTED</h3>
                        <p>A fallen worker has been detected in the camera zone. Immediate assistance required.</p>
                    </div>
                </div>
            )}

            {/* ── Metrics Row ── */}
            <div className="metrics-grid">
                <div className="metric-card glass-card">
                    <div className="metric-icon" style={{ background: 'var(--accent-blue-glow)', color: 'var(--accent-blue)' }}>
                        <Users size={22} />
                    </div>
                    <div className="metric-data">
                        <span className="metric-value">{metrics.worker_count}</span>
                        <span className="metric-label">Active Workers</span>
                    </div>
                </div>

                <div className={`metric-card glass-card metric-${scoreColor}`}>
                    <div className="metric-icon" style={{
                        background: `var(--accent-${scoreColor}-glow)`,
                        color: `var(--accent-${scoreColor})`
                    }}>
                        <ShieldCheck size={22} />
                    </div>
                    <div className="metric-data">
                        <span className="metric-value">{metrics.safety_score}%</span>
                        <span className="metric-label">Safety Score</span>
                    </div>
                    <div className={`score-ring score-${scoreColor}`}>
                        <svg viewBox="0 0 36 36">
                            <path
                                className="score-ring-bg"
                                d="M18 2.0845a 15.9155 15.9155 0 0 1 0 31.831a 15.9155 15.9155 0 0 1 0 -31.831"
                            />
                            <path
                                className="score-ring-fill"
                                strokeDasharray={`${metrics.safety_score}, 100`}
                                d="M18 2.0845a 15.9155 15.9155 0 0 1 0 31.831a 15.9155 15.9155 0 0 1 0 -31.831"
                            />
                        </svg>
                    </div>
                </div>

                <div className="metric-card glass-card">
                    <div className="metric-icon" style={{ background: 'var(--accent-red-glow)', color: 'var(--accent-red)' }}>
                        <AlertTriangle size={22} />
                    </div>
                    <div className="metric-data">
                        <span className="metric-value">{metrics.active_violations}</span>
                        <span className="metric-label">Active Violations</span>
                    </div>
                </div>

                <div className="metric-card glass-card">
                    <div className="metric-icon" style={{ background: 'var(--accent-orange-glow)', color: 'var(--accent-orange)' }}>
                        {metrics.privacy_mode ? <EyeOff size={22} /> : <Eye size={22} />}
                    </div>
                    <div className="metric-data">
                        <span className="metric-value">{metrics.privacy_mode ? 'ON' : 'OFF'}</span>
                        <span className="metric-label">Privacy Mode</span>
                    </div>
                </div>
            </div>

            {/* ── Main Content: Video + Details ── */}
            <div className="dashboard-grid">
                {/* Video Feed */}
                <div className="video-container glass-card">
                    <div className="video-header">
                        <h3>
                            <span className={`live-dot ${isStreaming ? 'live' : ''}`}></span>
                            Live Feed
                        </h3>
                        {isStreaming && <span className="badge badge-safe">STREAMING</span>}
                    </div>
                    <div className="video-wrapper">
                        {isStreaming ? (
                            <img
                                src={streamAPI.getVideoURL()}
                                alt="Live HSE Monitor Feed"
                                className="video-feed"
                                onError={() => setStreamError(true)}
                            />
                        ) : (
                            <div className="video-placeholder">
                                <VideoOff size={48} />
                                <p>Stream is offline</p>
                                <span>Click "Start Stream" to begin monitoring</span>
                            </div>
                        )}
                        {streamError && isStreaming && (
                            <div className="video-placeholder">
                                <VideoOff size={48} />
                                <p>Connection lost</p>
                                <span>Attempting to reconnect...</span>
                            </div>
                        )}
                    </div>
                </div>

                {/* Details Panel */}
                <div className="details-panel">
                    {/* Violation Breakdown */}
                    <div className="detail-card glass-card">
                        <h3>Violation Breakdown</h3>
                        <div className="violation-bars">
                            <div className="vbar-item">
                                <div className="vbar-label">
                                    <span>Missing Hardhat</span>
                                    <span className="vbar-count">{metrics.helmet_violations}</span>
                                </div>
                                <div className="vbar-track">
                                    <div
                                        className="vbar-fill vbar-red"
                                        style={{ width: `${Math.min(metrics.helmet_violations * 20, 100)}%` }}
                                    ></div>
                                </div>
                            </div>
                            <div className="vbar-item">
                                <div className="vbar-label">
                                    <span>Missing Vest</span>
                                    <span className="vbar-count">{metrics.vest_violations}</span>
                                </div>
                                <div className="vbar-track">
                                    <div
                                        className="vbar-fill vbar-orange"
                                        style={{ width: `${Math.min(metrics.vest_violations * 20, 100)}%` }}
                                    ></div>
                                </div>
                            </div>
                            <div className="vbar-item">
                                <div className="vbar-label">
                                    <span>Missing Gloves</span>
                                    <span className="vbar-count">{metrics.glove_violations}</span>
                                </div>
                                <div className="vbar-track">
                                    <div
                                        className="vbar-fill vbar-yellow"
                                        style={{ width: `${Math.min(metrics.glove_violations * 20, 100)}%`, backgroundColor: '#eab308' }}
                                    ></div>
                                </div>
                            </div>
                            <div className="vbar-item">
                                <div className="vbar-label">
                                    <span>Missing Shoes</span>
                                    <span className="vbar-count">{metrics.shoe_violations}</span>
                                </div>
                                <div className="vbar-track">
                                    <div
                                        className="vbar-fill vbar-blue"
                                        style={{ width: `${Math.min(metrics.shoe_violations * 20, 100)}%`, backgroundColor: '#3b82f6' }}
                                    ></div>
                                </div>
                            </div>
                            <div className="vbar-item">
                                <div className="vbar-label">
                                    <span>Fall Detected</span>
                                    <span className="vbar-count">{metrics.fall_detected ? 1 : 0}</span>
                                </div>
                                <div className="vbar-track">
                                    <div
                                        className="vbar-fill vbar-critical"
                                        style={{ width: metrics.fall_detected ? '100%' : '0%' }}
                                    ></div>
                                </div>
                            </div>
                        </div>
                    </div>

                    {/* System Info */}
                    <div className="detail-card glass-card">
                        <h3>System Status</h3>
                        <div className="sysinfo-list">
                            <div className="sysinfo-row">
                                <span>Stream Status</span>
                                <span className={`badge ${isStreaming ? 'badge-safe' : 'badge-warning'}`}>
                                    {isStreaming ? 'LIVE' : 'OFFLINE'}
                                </span>
                            </div>
                            <div className="sysinfo-row">
                                <span>Privacy Mode</span>
                                <span className={`badge ${metrics.privacy_mode ? 'badge-safe' : 'badge-danger'}`}>
                                    {metrics.privacy_mode ? 'ENABLED' : 'DISABLED'}
                                </span>
                            </div>
                            <div className="sysinfo-row">
                                <span>Detection Model</span>
                                <span className="badge badge-info">YOLOv8n</span>
                            </div>
                            <div className="sysinfo-row">
                                <span>Tracker</span>
                                <span className="badge badge-info">ByteTrack</span>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    );
}
