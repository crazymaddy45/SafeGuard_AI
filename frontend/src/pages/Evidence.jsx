import { useState, useEffect } from 'react';
import { Camera, Trash2, X, Download, Image } from 'lucide-react';
import { snapshotsAPI } from '../services/api';
import './Evidence.css';

export default function Evidence() {
    const [snapshots, setSnapshots] = useState([]);
    const [loading, setLoading] = useState(true);
    const [selectedImage, setSelectedImage] = useState(null);

    const fetchSnapshots = async () => {
        try {
            const res = await snapshotsAPI.getAll();
            setSnapshots(res.data);
        } catch (err) {
            console.error('Failed to fetch snapshots:', err);
        }
        setLoading(false);
    };

    useEffect(() => {
        fetchSnapshots();
        const interval = setInterval(fetchSnapshots, 15000);
        return () => clearInterval(interval);
    }, []);

    const handleDelete = async (filename) => {
        try {
            await snapshotsAPI.delete(filename);
            setSnapshots(prev => prev.filter(s => s.filename !== filename));
            if (selectedImage?.filename === filename) setSelectedImage(null);
        } catch (err) {
            console.error('Failed to delete snapshot:', err);
        }
    };

    return (
        <div className="evidence-page animate-fade-in">
            <div className="page-header">
                <div>
                    <h1 className="page-title">Evidence Locker</h1>
                    <p className="page-subtitle">{snapshots.length} snapshots captured</p>
                </div>
            </div>

            {loading ? (
                <div className="loading-state">
                    <div className="loading-spinner"></div>
                    <p>Loading evidence...</p>
                </div>
            ) : snapshots.length === 0 ? (
                <div className="empty-state-full glass-card">
                    <Camera size={56} />
                    <h3>No Evidence Captured Yet</h3>
                    <p>When sustained violations are detected (lasting {'>'}3 seconds), annotated snapshots will be automatically saved here as evidence.</p>
                </div>
            ) : (
                <div className="evidence-grid">
                    {snapshots.map((snap) => (
                        <div key={snap.filename} className="evidence-card glass-card">
                            <div
                                className="evidence-thumbnail"
                                onClick={() => setSelectedImage(snap)}
                            >
                                <img
                                    src={snapshotsAPI.getImageURL(snap.filename)}
                                    alt={snap.violation_type}
                                    loading="lazy"
                                />
                                <div className="thumbnail-overlay">
                                    <Image size={20} />
                                    <span>View</span>
                                </div>
                            </div>
                            <div className="evidence-info">
                                <span className="badge badge-danger">{snap.violation_type}</span>
                                <span className="evidence-time">{snap.timestamp || 'Unknown'}</span>
                            </div>
                            <div className="evidence-actions">
                                <button
                                    className="icon-btn"
                                    onClick={() => handleDelete(snap.filename)}
                                    title="Delete"
                                >
                                    <Trash2 size={14} />
                                </button>
                            </div>
                        </div>
                    ))}
                </div>
            )}

            {/* Lightbox Modal */}
            {selectedImage && (
                <div className="lightbox-overlay" onClick={() => setSelectedImage(null)}>
                    <div className="lightbox-content" onClick={(e) => e.stopPropagation()}>
                        <div className="lightbox-header">
                            <span className="badge badge-danger">{selectedImage.violation_type}</span>
                            <button className="icon-btn" onClick={() => setSelectedImage(null)}>
                                <X size={20} />
                            </button>
                        </div>
                        <img
                            src={snapshotsAPI.getImageURL(selectedImage.filename)}
                            alt={selectedImage.violation_type}
                            className="lightbox-image"
                        />
                        <div className="lightbox-footer">
                            <span>{selectedImage.filename}</span>
                            <span>{selectedImage.timestamp}</span>
                        </div>
                    </div>
                </div>
            )}
        </div>
    );
}
