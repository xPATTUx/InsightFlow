import React, { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { dataApi } from '@/api'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { DataTable } from '@/components/shared/DataTable'
import { StatusBadge } from '@/components/shared/StatusBadge'
import { formatCurrency, formatDateTime, formatNumber } from '@/lib/utils'
import toast from 'react-hot-toast'
import { Database, Play, Loader2, CheckCircle2, Users, ShoppingCart, Globe, Star, Mail } from 'lucide-react'

type DataTab = 'customers' | 'products' | 'transactions' | 'events' | 'reviews' | 'engagements' | 'logs'

export default function DataProcessing() {
  const qc = useQueryClient()
  const [activeTab, setActiveTab] = useState<DataTab>('customers')
  const [pages, setPages] = useState<Record<DataTab, number>>({
    customers: 1, products: 1, transactions: 1,
    events: 1, reviews: 1, engagements: 1, logs: 1,
  })
  const [customerCount, setCustomerCount] = useState(500)

  const { data: stats, isLoading: statsLoading } = useQuery({
    queryKey: ['data-stats'],
    queryFn: dataApi.getStats,
    refetchInterval: 5000,
  })

  const { data: logs } = useQuery({
    queryKey: ['processing-logs'],
    queryFn: () => dataApi.getLogs(),
    refetchInterval: 5000,
  })

  const generateMutation = useMutation({
    mutationFn: () => dataApi.generate(customerCount),
    onSuccess: () => {
      toast.success('Data generation started. Logs will update shortly.')
      setTimeout(() => qc.invalidateQueries({ queryKey: ['data-stats'] }), 3000)
    },
    onError: (e: Error) => toast.error(e.message),
  })

  const processMutation = useMutation({
    mutationFn: dataApi.process,
    onSuccess: () => {
      toast.success('Data processing pipeline started.')
      setTimeout(() => qc.invalidateQueries({ queryKey: ['data-stats'] }), 3000)
    },
    onError: (e: Error) => toast.error(e.message),
  })

  const p = pages[activeTab]
  const setPage = (tab: DataTab, page: number) => setPages(prev => ({ ...prev, [tab]: page }))

  const { data: tableData, isLoading: tableLoading } = useQuery({
    queryKey: ['data-table', activeTab, p],
    queryFn: () => {
      switch (activeTab) {
        case 'customers': return dataApi.getCustomers(p)
        case 'products': return dataApi.getProducts(p)
        case 'transactions': return dataApi.getTransactions(p)
        case 'events': return dataApi.getEvents(p)
        case 'reviews': return dataApi.getReviews(p)
        case 'engagements': return dataApi.getEmailEngagements(p)
        default: return Promise.resolve({ items: [], total: 0 })
      }
    },
    enabled: activeTab !== 'logs',
  })

  const TABS = [
    { id: 'customers', label: 'Customers', icon: Users },
    { id: 'products', label: 'Products', icon: ShoppingCart },
    { id: 'transactions', label: 'Transactions', icon: ShoppingCart },
    { id: 'events', label: 'Web Events', icon: Globe },
    { id: 'reviews', label: 'Reviews', icon: Star },
    { id: 'engagements', label: 'Email Eng.', icon: Mail },
    { id: 'logs', label: 'Process Logs', icon: Database },
  ] as const

  const COLUMNS: Record<DataTab, { key: string; header: string; cell?: (row: Record<string, unknown>) => React.ReactNode }[]> = {
    customers: [
      { key: 'external_id', header: 'ID' },
      { key: 'name', header: 'Name' },
      { key: 'email', header: 'Email' },
      { key: 'city', header: 'City' },
      { key: 'country', header: 'Country' },
      { key: 'source', header: 'Source' },
      { key: 'is_duplicate', header: 'Duplicate', cell: (r) => r.is_duplicate ? <StatusBadge status="failed" /> : <StatusBadge status="normal" /> },
    ],
    products: [
      { key: 'sku', header: 'SKU' },
      { key: 'name', header: 'Name' },
      { key: 'category', header: 'Category' },
      { key: 'brand', header: 'Brand' },
      { key: 'price', header: 'Price', cell: (r) => formatCurrency(Number(r.price)) },
      { key: 'stock_quantity', header: 'Stock' },
      { key: 'rating', header: 'Rating' },
    ],
    transactions: [
      { key: 'transaction_id', header: 'TXN ID' },
      { key: 'customer_name', header: 'Customer' },
      { key: 'product_name', header: 'Product' },
      { key: 'category', header: 'Category' },
      { key: 'total_amount', header: 'Amount', cell: (r) => formatCurrency(Number(r.total_amount)) },
      { key: 'channel', header: 'Channel' },
      { key: 'status', header: 'Status', cell: (r) => <StatusBadge status={String(r.status)} /> },
    ],
    events: [
      { key: 'event_id', header: 'Event ID' },
      { key: 'event_type', header: 'Type', cell: (r) => <StatusBadge status={String(r.event_type)} /> },
      { key: 'page_title', header: 'Page' },
      { key: 'category', header: 'Category' },
      { key: 'device_type', header: 'Device' },
      { key: 'country', header: 'Country' },
      { key: 'event_timestamp', header: 'Time', cell: (r) => formatDateTime(String(r.event_timestamp)) },
    ],
    reviews: [
      { key: 'customer_name', header: 'Customer' },
      { key: 'product_name', header: 'Product' },
      { key: 'category', header: 'Category' },
      { key: 'rating', header: 'Rating', cell: (r) => `${'⭐'.repeat(Number(r.rating))}` },
      { key: 'title', header: 'Title' },
      { key: 'sentiment_label', header: 'Sentiment', cell: (r) => <StatusBadge status={String(r.sentiment_label)} /> },
    ],
    engagements: [
      { key: 'customer_name', header: 'Customer' },
      { key: 'subject', header: 'Subject' },
      { key: 'template_type', header: 'Template' },
      { key: 'is_delivered', header: 'Delivered', cell: (r) => r.is_delivered ? '✅' : '❌' },
      { key: 'is_opened', header: 'Opened', cell: (r) => r.is_opened ? '✅' : '❌' },
      { key: 'is_clicked', header: 'Clicked', cell: (r) => r.is_clicked ? '✅' : '❌' },
    ],
    logs: [
      { key: 'operation', header: 'Operation' },
      { key: 'stage', header: 'Stage' },
      { key: 'status', header: 'Status', cell: (r) => <StatusBadge status={String(r.status)} /> },
      { key: 'message', header: 'Message' },
      { key: 'records_output', header: 'Records Out' },
      { key: 'duration_seconds', header: 'Duration', cell: (r) => r.duration_seconds ? `${Number(r.duration_seconds).toFixed(1)}s` : '—' },
      { key: 'started_at', header: 'Started', cell: (r) => formatDateTime(String(r.started_at)) },
    ],
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Data & Processing</h1>
          <p className="text-muted-foreground mt-1">Generate enterprise data and run the full processing pipeline</p>
        </div>
      </div>

      {/* Action Panel */}
      <div className="grid gap-4 md:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-base">
              <Database className="h-5 w-5 text-blue-600" />
              Generate Enterprise Dataset
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="flex items-center gap-3">
              <label className="text-sm font-medium w-36">Customer Count:</label>
              <input
                type="range" min={100} max={2000} step={100}
                value={customerCount}
                onChange={e => setCustomerCount(Number(e.target.value))}
                className="flex-1"
              />
              <span className="text-sm font-bold w-12 text-right">{customerCount}</span>
            </div>
            <p className="text-xs text-muted-foreground">
              Will generate customers, products, transactions, website events, reviews, and email engagement history.
            </p>
            <Button
              onClick={() => generateMutation.mutate()}
              loading={generateMutation.isPending}
              className="w-full"
            >
              <Database className="h-4 w-4" />
              Generate Dataset
            </Button>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-base">
              <Play className="h-5 w-5 text-green-600" />
              Run Data Processing Pipeline
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="text-sm text-muted-foreground space-y-1">
              {['Data Validation', 'Duplicate Removal', 'Identity Resolution',
                'Golden Profile Creation', 'RFM Scoring', 'LTV Calculation', 'Engagement Scoring'].map(step => (
                <div key={step} className="flex items-center gap-2">
                  <CheckCircle2 className="h-3.5 w-3.5 text-green-500" />
                  <span>{step}</span>
                </div>
              ))}
            </div>
            <Button
              onClick={() => processMutation.mutate()}
              loading={processMutation.isPending}
              className="w-full"
              variant="outline"
            >
              <Play className="h-4 w-4" />
              Run Data Processing
            </Button>
          </CardContent>
        </Card>
      </div>

      {/* Stats */}
      {!statsLoading && stats && (
        <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-8 gap-3">
          {[
            { label: 'Customers', value: stats.customers },
            { label: 'Products', value: stats.products },
            { label: 'Transactions', value: stats.transactions },
            { label: 'Web Events', value: stats.website_events },
            { label: 'Reviews', value: stats.reviews },
            { label: 'Engagements', value: stats.email_engagements },
            { label: 'Duplicates', value: stats.duplicates_found },
            { label: 'Golden Profiles', value: stats.golden_profiles },
          ].map(({ label, value }) => (
            <div key={label} className="rounded-lg border bg-card p-3 text-center">
              <p className="text-xl font-bold">{formatNumber(value)}</p>
              <p className="text-xs text-muted-foreground mt-0.5">{label}</p>
            </div>
          ))}
        </div>
      )}

      {/* Data Tables */}
      <Card>
        <CardHeader>
          <div className="flex flex-wrap gap-1">
            {TABS.map(({ id, label }) => (
              <button
                key={id}
                onClick={() => setActiveTab(id as DataTab)}
                className={`px-3 py-1.5 text-sm rounded-md font-medium transition-colors ${activeTab === id ? 'bg-primary text-primary-foreground' : 'text-muted-foreground hover:bg-muted hover:text-foreground'}`}
              >
                {label}
              </button>
            ))}
          </div>
        </CardHeader>
        <CardContent>
          {activeTab === 'logs' ? (
            <DataTable
              columns={COLUMNS.logs as { key: string; header: string; cell?: (row: Record<string, unknown>) => React.ReactNode }[]}
              data={(logs ?? []) as Record<string, unknown>[]}
              loading={false}
            />
          ) : (
            <DataTable
              columns={COLUMNS[activeTab] as { key: string; header: string; cell?: (row: Record<string, unknown>) => React.ReactNode }[]}
              data={(tableData?.items ?? []) as Record<string, unknown>[]}
              total={tableData?.total ?? 0}
              page={p}
              pageSize={50}
              onPageChange={(page) => setPage(activeTab, page)}
              loading={tableLoading}
            />
          )}
        </CardContent>
      </Card>
    </div>
  )
}
