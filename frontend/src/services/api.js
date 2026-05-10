import axios from 'axios';

const API_BASE = '/api';

const api = axios.create({
    baseURL: API_BASE,
    timeout: 10000,
});

// ────────────────────── Stream ──────────────────────
export const streamAPI = {
    getVideoURL: () => `${API_BASE}/stream/video`,
    startStream: (cameraSource = '0', privacyMode = true) =>
        api.post(`/stream/start?camera_source=${cameraSource}&privacy_mode=${privacyMode}`),
    stopStream: () => api.post('/stream/stop'),
    getStatus: () => api.get('/stream/status'),
};

// ────────────────────── Violations ──────────────────
export const violationsAPI = {
    getAll: (skip = 0, limit = 50, type = null) => {
        const params = { skip, limit };
        if (type) params.type = type;
        return api.get('/violations/', { params });
    },
    getRecent: (limit = 10) => api.get('/violations/recent', { params: { limit } }),
    getCount: (type = null) => {
        const params = type ? { type } : {};
        return api.get('/violations/count', { params });
    },
    getById: (id) => api.get(`/violations/${id}`),
    delete: (id) => api.delete(`/violations/${id}`),
};

// ────────────────────── Compliance ──────────────────
export const complianceAPI = {
    getCurrent: () => api.get('/compliance/current'),
    getHistory: (skip = 0, limit = 100) =>
        api.get('/compliance/history', { params: { skip, limit } }),
    saveSnapshot: () => api.post('/compliance/snapshot'),
    reset: () => api.post('/compliance/reset'),
};

// ────────────────────── Snapshots ────────────────────
export const snapshotsAPI = {
    getAll: () => api.get('/snapshots/'),
    getImageURL: (filename) => `${API_BASE}/snapshots/file/${filename}`,
    getCount: () => api.get('/snapshots/count'),
    delete: (filename) => api.delete(`/snapshots/${filename}`),
};

// ────────────────────── Settings ─────────────────────
export const settingsAPI = {
    get: () => api.get('/settings/'),
    update: (data) => api.put('/settings/', data),
};

// ────────────────────── Health ───────────────────────
export const healthAPI = {
    check: () => api.get('/health'),
};

export default api;
