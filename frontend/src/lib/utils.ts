import { type ClassValue, clsx } from 'clsx'
import { twMerge } from 'tailwind-merge'

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs))
}

export function formatCurrency(value: number): string {
  return new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency: 'USD',
    minimumFractionDigits: 0,
    maximumFractionDigits: 0,
  }).format(value)
}

export function formatNumber(value: number): string {
  return new Intl.NumberFormat('en-US').format(value)
}

export function formatPercent(value: number, decimals = 1): string {
  return `${value.toFixed(decimals)}%`
}

export function formatDate(dateStr: string | null | undefined): string {
  if (!dateStr) return '—'
  return new Date(dateStr).toLocaleDateString('en-US', {
    year: 'numeric', month: 'short', day: 'numeric',
  })
}

export function formatDateTime(dateStr: string | null | undefined): string {
  if (!dateStr) return '—'
  return new Date(dateStr).toLocaleString('en-US', {
    year: 'numeric', month: 'short', day: 'numeric',
    hour: '2-digit', minute: '2-digit',
  })
}

export function getRiskColor(risk: string | null | undefined): string {
  switch (risk?.toLowerCase()) {
    case 'high': return 'text-red-600 bg-red-50 dark:bg-red-900/20 dark:text-red-400'
    case 'medium': return 'text-yellow-600 bg-yellow-50 dark:bg-yellow-900/20 dark:text-yellow-400'
    case 'low': return 'text-green-600 bg-green-50 dark:bg-green-900/20 dark:text-green-400'
    default: return 'text-gray-600 bg-gray-50'
  }
}

export function getTierColor(tier: string | null | undefined): string {
  switch (tier) {
    case 'Platinum': return 'text-purple-600 bg-purple-50 dark:bg-purple-900/20'
    case 'Gold': return 'text-yellow-600 bg-yellow-50 dark:bg-yellow-900/20'
    case 'Silver': return 'text-slate-600 bg-slate-100 dark:bg-slate-800'
    case 'Bronze': return 'text-orange-600 bg-orange-50 dark:bg-orange-900/20'
    default: return 'text-gray-600 bg-gray-50'
  }
}

export function getSentimentColor(label: string | null | undefined): string {
  switch (label?.toLowerCase()) {
    case 'positive': return 'text-green-600 bg-green-50 dark:bg-green-900/20'
    case 'negative': return 'text-red-600 bg-red-50 dark:bg-red-900/20'
    default: return 'text-gray-600 bg-gray-50'
  }
}
