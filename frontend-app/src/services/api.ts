import axios from 'axios'

const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1'
export const WS_BASE = import.meta.env.VITE_WS_URL || 'ws://localhost:8000/api/v1'

export const api = axios.create({
  baseURL: API_BASE,
  timeout: 30000,
})

api.interceptors.response.use(
  (res) => res,
  (err) => {
    console.error('API Error:', err.response?.data || err.message)
    return Promise.reject(err)
  }
)

// Audit
export const auditApi = {
  submit: (data: any) => api.post('/audit/submit', data),
  upload: (formData: FormData) => api.post('/audit/upload', formData),
  list: (skip = 0, limit = 20) => api.get(`/audit/list?skip=${skip}&limit=${limit}`),
  getStatus: (id: string) => api.get(`/audit/${id}/status`),
  getReport: (id: string) => api.get(`/audit/${id}/report`),
}

// Knowledge
export const knowledgeApi = {
  listVulnerabilities: (skip = 0, limit = 50, category?: string) =>
    api.get(`/knowledge/vulnerabilities?skip=${skip}&limit=${limit}${category ? `&category=${category}` : ''}`),
  addVulnerability: (data: any) => api.post('/knowledge/vulnerabilities', data),
  search: (q: string, topK = 5) => api.get(`/knowledge/search?q=${encodeURIComponent(q)}&top_k=${topK}`),
  getChecklist: (projectType: string) => api.get(`/knowledge/checklists/${projectType}`),
}

// Benchmark
export const benchmarkApi = {
  getTrend: (days = 30) => api.get(`/benchmark/metrics/trend?days=${days}`),
  getReports: () => api.get('/benchmark/reports'),
}

// Review
export const reviewApi = {
  listTasks: (status?: string, skip = 0, limit = 50) =>
    api.get(`/review/tasks?skip=${skip}&limit=${limit}${status ? `&status=${status}` : ''}`),
  createTask: (data: any) => api.post('/review/tasks', data),
  annotate: (taskId: string, data: any) => api.post(`/review/tasks/${taskId}/annotate`, data),
  getStats: () => api.get('/review/stats'),
}
