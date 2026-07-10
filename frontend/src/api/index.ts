import { apiClient } from './client'

// ── Dashboard ──────────────────────────────────────────────────
export const dashboardApi = {
  getKpis: () => apiClient.get('/dashboard/kpis').then(r => r.data),
  getCharts: () => apiClient.get('/dashboard/charts').then(r => r.data),
}

// ── Data ───────────────────────────────────────────────────────
export const dataApi = {
  generate: (customerCount = 500) =>
    apiClient.post(`/data/generate?customer_count=${customerCount}`).then(r => r.data),
  process: () => apiClient.post('/data/process').then(r => r.data),
  getStats: () => apiClient.get('/data/stats').then(r => r.data),
  getCustomers: (page = 1, pageSize = 50) =>
    apiClient.get(`/data/customers?page=${page}&page_size=${pageSize}`).then(r => r.data),
  getProducts: (page = 1, pageSize = 50) =>
    apiClient.get(`/data/products?page=${page}&page_size=${pageSize}`).then(r => r.data),
  getTransactions: (page = 1, pageSize = 50) =>
    apiClient.get(`/data/transactions?page=${page}&page_size=${pageSize}`).then(r => r.data),
  getEvents: (page = 1, pageSize = 50) =>
    apiClient.get(`/data/events?page=${page}&page_size=${pageSize}`).then(r => r.data),
  getReviews: (page = 1, pageSize = 50) =>
    apiClient.get(`/data/reviews?page=${page}&page_size=${pageSize}`).then(r => r.data),
  getEmailEngagements: (page = 1, pageSize = 50) =>
    apiClient.get(`/data/email-engagements?page=${page}&page_size=${pageSize}`).then(r => r.data),
  getLogs: (stage?: string) =>
    apiClient.get(`/data/logs${stage ? `?stage=${stage}` : ''}`).then(r => r.data),
}

// ── Customers ──────────────────────────────────────────────────
export const customersApi = {
  list: (params: Record<string, string | number | boolean | undefined>) =>
    apiClient.get('/customers', { params }).then(r => r.data),
  getDetail: (id: number) =>
    apiClient.get(`/customers/${id}`).then(r => r.data),
}

// ── Segments ───────────────────────────────────────────────────
export const segmentsApi = {
  list: () => apiClient.get('/segments').then(r => r.data),
  create: (data: unknown) => apiClient.post('/segments', data).then(r => r.data),
  update: (id: number, data: unknown) => apiClient.put(`/segments/${id}`, data).then(r => r.data),
  delete: (id: number) => apiClient.delete(`/segments/${id}`).then(r => r.data),
  compute: (id: number) => apiClient.post(`/segments/${id}/compute`).then(r => r.data),
  preview: (id: number, limit = 20) =>
    apiClient.get(`/segments/${id}/preview?limit=${limit}`).then(r => r.data),
  getCustomers: (id: number, page = 1, pageSize = 50) =>
    apiClient.get(`/segments/${id}/customers?page=${page}&page_size=${pageSize}`).then(r => r.data),
}

// ── ML ──────────────────────────────────────────────────────────
export const mlApi = {
  getModels: () => apiClient.get('/ml/models').then(r => r.data),
  runPipeline: (config: unknown) => apiClient.post('/ml/run', config).then(r => r.data),
  getPredictions: (type?: string, page = 1) =>
    apiClient.get(`/ml/predictions?page=${page}${type ? `&prediction_type=${type}` : ''}`).then(r => r.data),
  getRecommendations: (customerId?: number, page = 1) =>
    apiClient.get(`/ml/recommendations?page=${page}${customerId ? `&customer_id=${customerId}` : ''}`).then(r => r.data),
  getStats: () => apiClient.get('/ml/stats').then(r => r.data),
}

// ── Email Studio ───────────────────────────────────────────────
export const emailApi = {
  getTemplates: () => apiClient.get('/email/templates').then(r => r.data),
  generate: (data: unknown) => apiClient.post('/email/generate', data).then(r => r.data),
  send: (data: unknown) => apiClient.post('/email/send', data).then(r => r.data),
  preview: (logId: number) => apiClient.get(`/email/preview/${logId}`).then(r => r.data),
  getLogs: (params?: Record<string, string | number | undefined>) =>
    apiClient.get('/email/logs', { params }).then(r => r.data),
}

// ── Analytics ──────────────────────────────────────────────────
export const analyticsApi = {
  getOverview: (params?: Record<string, string | number | undefined>) =>
    apiClient.get('/analytics/overview', { params }).then(r => r.data),
  getTrends: (days = 30, templateType?: string) =>
    apiClient.get(`/analytics/trends?days=${days}${templateType ? `&template_type=${templateType}` : ''}`).then(r => r.data),
  getBySegment: () => apiClient.get('/analytics/by-segment').then(r => r.data),
  getByTemplate: () => apiClient.get('/analytics/by-template').then(r => r.data),
}
