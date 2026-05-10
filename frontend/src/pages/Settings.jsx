import { useState, useEffect } from 'react';
import { Settings as SettingsIcon, Save, RotateCcw, Eye, EyeOff, Gauge, Clock, Video } from 'lucide-react';
import { settingsAPI, streamAPI } from '../services/api';
import './Settings.css';

export default function Settings() {
    const [settings, setSettings] = useState({
        privacy_mode: true,
        confidence_threshold: 0.5,
        fall_ratio_threshold: 1.2,
        violation_persistence: 3.0,
        camera_source: '0',
    });
    const [saving, setSaving] = useState(false);
    const [saved, setSaved] = useState(false);

    useEffect(() => {
        fetchSettings();
    }, []);

    const fetchSettings = async () => {
        try {
            const res = await settingsAPI.get();
            setSettings(res.data);
        } catch (err) {
            console.error('Failed to fetch settings:', err);
        }
    };

    const handleSave = async () => {
        setSaving(true);
        try {
            await settingsAPI.update(settings);
            setSaved(true);
            setTimeout(() => setSaved(false), 2000);
        } catch (err) {
            console.error('Failed to save settings:', err);
        }
        setSaving(false);
    };

    const handleReset = () => {
        setSettings({
            privacy_mode: true,
            confidence_threshold: 0.5,
            fall_ratio_threshold: 1.2,
            violation_persistence: 3.0,
            camera_source: '0',
        });
    };

    const handleChange = (key, value) => {
        setSettings(prev => ({ ...prev, [key]: value }));
    };

    return (
        <div className="settings-page animate-fade-in">
            <div className="page-header">
                <div>
                    <h1 className="page-title">Settings</h1>
                    <p className="page-subtitle">Configure system parameters and privacy</p>
                </div>
                <div className="header-actions">
                    <button className="btn btn-ghost" onClick={handleReset}>
                        <RotateCcw size={16} /> Reset Defaults
                    </button>
                    <button className="btn btn-primary" onClick={handleSave} disabled={saving}>
                        <Save size={16} /> {saving ? 'Saving...' : saved ? '✓ Saved!' : 'Save Changes'}
                    </button>
                </div>
            </div>

            <div className="settings-grid">
                {/* Privacy Section */}
                <div className="settings-section glass-card">
                    <div className="section-header">
                        {settings.privacy_mode ? <EyeOff size={20} /> : <Eye size={20} />}
                        <h3>Privacy & Compliance</h3>
                    </div>
                    <div className="setting-item">
                        <div className="setting-info">
                            <span className="setting-label">Privacy Mode (GDPR)</span>
                            <span className="setting-desc">
                                Apply Gaussian blur to detected faces in the video feed.
                                Ensures the system monitors safety behavior, not individuals.
                            </span>
                        </div>
                        <label className="toggle-switch">
                            <input
                                type="checkbox"
                                checked={settings.privacy_mode}
                                onChange={(e) => handleChange('privacy_mode', e.target.checked)}
                            />
                            <span className="toggle-slider"></span>
                        </label>
                    </div>
                </div>

                {/* Detection Section */}
                <div className="settings-section glass-card">
                    <div className="section-header">
                        <Gauge size={20} />
                        <h3>Detection Parameters</h3>
                    </div>
                    <div className="setting-item">
                        <div className="setting-info">
                            <span className="setting-label">Confidence Threshold</span>
                            <span className="setting-desc">
                                Minimum confidence score for YOLO detections (0.0 - 1.0).
                                Higher values reduce false positives but may miss some detections.
                            </span>
                        </div>
                        <div className="setting-control">
                            <input
                                type="range"
                                min="0.1"
                                max="0.95"
                                step="0.05"
                                value={settings.confidence_threshold}
                                onChange={(e) => handleChange('confidence_threshold', parseFloat(e.target.value))}
                                className="range-input"
                            />
                            <span className="range-value">{settings.confidence_threshold.toFixed(2)}</span>
                        </div>
                    </div>

                    <div className="setting-item">
                        <div className="setting-info">
                            <span className="setting-label">Fall Detection Ratio</span>
                            <span className="setting-desc">
                                Width/Height aspect ratio threshold for fall detection.
                                A person is flagged as "fallen" when their bounding box ratio exceeds this value.
                            </span>
                        </div>
                        <div className="setting-control">
                            <input
                                type="range"
                                min="0.8"
                                max="2.0"
                                step="0.1"
                                value={settings.fall_ratio_threshold}
                                onChange={(e) => handleChange('fall_ratio_threshold', parseFloat(e.target.value))}
                                className="range-input"
                            />
                            <span className="range-value">{settings.fall_ratio_threshold.toFixed(1)}</span>
                        </div>
                    </div>
                </div>

                {/* Alert Timing */}
                <div className="settings-section glass-card">
                    <div className="section-header">
                        <Clock size={20} />
                        <h3>Alert Timing</h3>
                    </div>
                    <div className="setting-item">
                        <div className="setting-info">
                            <span className="setting-label">Violation Persistence (seconds)</span>
                            <span className="setting-desc">
                                How long a violation must persist before triggering an alert.
                                This filters out camera glitches and momentary detection errors.
                            </span>
                        </div>
                        <div className="setting-control">
                            <input
                                type="range"
                                min="1"
                                max="10"
                                step="0.5"
                                value={settings.violation_persistence}
                                onChange={(e) => handleChange('violation_persistence', parseFloat(e.target.value))}
                                className="range-input"
                            />
                            <span className="range-value">{settings.violation_persistence.toFixed(1)}s</span>
                        </div>
                    </div>
                </div>

                {/* Camera Source */}
                <div className="settings-section glass-card">
                    <div className="section-header">
                        <Video size={20} />
                        <h3>Camera Configuration</h3>
                    </div>
                    <div className="setting-item">
                        <div className="setting-info">
                            <span className="setting-label">Camera Source</span>
                            <span className="setting-desc">
                                Set to "0" for default webcam, or enter an RTSP URL for IP camera
                                (e.g., rtsp://192.168.1.100:554/stream).
                            </span>
                        </div>
                        <input
                            type="text"
                            value={settings.camera_source}
                            onChange={(e) => handleChange('camera_source', e.target.value)}
                            placeholder="0 or rtsp://..."
                            className="camera-input"
                        />
                    </div>
                </div>
            </div>
        </div>
    );
}
