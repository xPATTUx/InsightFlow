import axios from 'axios'

// In development Vite proxies /api → http://localhost:8000
// In production (or when VITE_API_BASE_URL is set) use the full URL
const isDev = import.meta.env.DEV
const BASE_URL = isDev
  ? ''   // use Vite proxy: /api → http://localhost:8000
  : (import.meta.env.VITE_API_BASE_URL as string) || 'http://localhost:8000'

export const apiClient = axios.create({
  baseURL: `${BASE_URL}/api`,
  headers: { 'Content-Type': 'application/json' },
  timeout: 120_000,
})

apiClient.interceptors.response.use(
  (res) => res,
  (err) => {
    const message =
      err.response?.data?.detail ||
      err.response?.data?.message ||
      err.message ||
      'An unexpected error occurred'
    return Promise.reject(new Error(message))
  }
)
