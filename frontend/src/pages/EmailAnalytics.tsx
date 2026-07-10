import React, { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { analyticsApi, segmentsApi } from '@/api'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { KpiCard } from '@/components/shared/KpiCard'
import { Select } from '@/components/ui/select'
import { formatCurrency, formatPercent } from '@/lib/utils'
import { Mail, MousePointer, TrendingUp, AlertCircle, Send, CheckCheck, XCircle, BarChart3 } from 'lucide-react'
import {
  LineChart, Line, BarChart, Bar, XAxis, YAxis, CartesianGrid,
  Tooltip, ResponsiveContainer, Legend,
} from 'recharts'

const COLORS = ['#3b82f6', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6', '#ec4899']

export default function EmailAnalytics() {
  const [days, setDays] = useState(30)
  const [templateFilter, setTemplateFilter] = useState('')

  const { data: overview, isLoading: overviewLoading } = useQuery({
    queryKey: ['analytics-overview', days, templateFilter],
    queryFn: () => analyticsApi.getOverview({
      days,
      template_type: templateFilter || undefined,
    }),
    refetchInterval: 10000,
  })

  const { data: trends, isLoading: trendsLoading } = useQuery({
    queryKey: ['analytics-trends', days, templateFilter],
    queryFn: () => analyticsApi.getTrends(days, templateFilter || undefined),
    refetchInterval: 10000,
  })

  const { data: bySegment } = useQuery({
    queryKey: ['analytics-by-segment'],
    queryFn: analyticsApi.getBySegment,
    refetchInterval: 10000,
  })

  const { data: byTemplate } = useQuery({
    queryKey: ['analytics-by-template'],
    queryFn: analyticsApi.getByTemplate,
    refetchInterval: 10000,
  })

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between flex-wrap gap-3">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Email Analytics</h1>
          <p className="text-muted-foreground mt-1">Track delivery, engagement, and revenue performance</p>
        </div>
        <div className="flex items-center gap-3">
          <Select value={days.toString()} onChange={e => setDays(Number(e.target.value))} className="w-32">
            <option value="7">Last 7 days</option>
            <option value="14">Last 14 days</option>
            <option value="30">Last 30 days</option>
            <option value="60">Last 60 days</option>
            <option value="90">Last 90 days</option>
          </Select>
          <Select value={templateFilter} onChange={e => setTemplateFilter(e.target.value)} className="w-40">
            <option value="">All Templates</option>
            <option value="recommendation">Recommendation</option>
            <option value="retention">Retention</option>
            <option value="loyalty">Loyalty</option>
          </Select>
        </div>
      </div>

      {/* KPI Row */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <KpiCard
          title="Emails Sent"
          value={overview?.emails_sent?.toLocaleString() ?? '—'}
          icon={Send}
          iconColor="text-blue-600"
          loading={overviewLoading}
        />
        <KpiCard
          title="Delivered"
          value={overview?.emails_delivered?.toLocaleString() ?? '—'}
          icon={CheckCheck}
          iconColor="text-green-600"
          loading={overviewLoading}
        />
        <KpiCard
          title="Failed / Bounced"
          value={`${overview?.emails_failed?.toLocaleString() ?? '—'} / ${overview?.emails_bounced?.toLocaleString() ?? '—'}`}
          icon={XCircle}
          iconColor="text-red-600"
          loading={overviewLoading}
        />
        <KpiCard
          title="Revenue Attributed"
          value={overview?.revenue_attributed != null ? formatCurrency(overview.revenue_attributed) : '—'}
          icon={TrendingUp}
          iconColor="text-purple-600"
          loading={overviewLoading}
        />
      </div>

      {/* Rate KPIs */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <KpiCard
          title="Open Rate"
          value={overview?.open_rate != null ? formatPercent(overview.open_rate) : '—'}
          subtitle={`${overview?.emails_opened ?? 0} opens`}
          icon={Mail}
          iconColor="text-indigo-600"
          loading={overviewLoading}
        />
        <KpiCard
          title="Click-Through Rate"
          value={overview?.click_rate != null ? formatPercent(overview.click_rate) : '—'}
          subtitle={`${overview?.emails_clicked ?? 0} clicks`}
          icon={MousePointer}
          iconColor="text-teal-600"
          loading={overviewLoading}
        />
        <KpiCard
          title="Conversion Rate"
          value={overview?.conversion_rate != null ? formatPercent(overview.conversion_rate) : '—'}
          subtitle={`${overview?.emails_converted ?? 0} conversions`}
          icon={TrendingUp}
          iconColor="text-orange-600"
          loading={overviewLoading}
        />
        <KpiCard
          title="Bounce Rate"
          value={overview?.bounce_rate != null ? formatPercent(overview.bounce_rate) : '—'}
          subtitle={`${overview?.emails_unsubscribed ?? 0} unsubscribed`}
          icon={AlertCircle}
          iconColor="text-red-600"
          loading={overviewLoading}
        />
      </div>

      {/* Trends Charts */}
      <div className="grid gap-4 md:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Open Rate Over Time</CardTitle>
          </CardHeader>
          <CardContent>
            {trendsLoading ? (
              <div className="h-64 flex items-center justify-center text-muted-foreground animate-pulse">Loading...</div>
            ) : (
              <ResponsiveContainer width="100%" height={260}>
                <LineChart data={trends?.trends ?? []}>
                  <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
                  <XAxis dataKey="date" fontSize={11} stroke="hsl(var(--muted-foreground))"
                    tickFormatter={(val) => val.slice(5)} />
                  <YAxis fontSize={11} stroke="hsl(var(--muted-foreground))"
                    tickFormatter={(v) => `${v}%`} />
                  <Tooltip formatter={(v: number) => `${v}%`}
                    contentStyle={{ backgroundColor: 'hsl(var(--card))', border: '1px solid hsl(var(--border))' }} />
                  <Line type="monotone" dataKey="open_rate" stroke="#3b82f6" strokeWidth={2}
                    name="Open Rate" dot={false} />
                  <Line type="monotone" dataKey="click_rate" stroke="#10b981" strokeWidth={2}
                    name="CTR" dot={false} />
                  <Legend />
                </LineChart>
              </ResponsiveContainer>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-base">Daily Send Volume</CardTitle>
          </CardHeader>
          <CardContent>
            {trendsLoading ? (
              <div className="h-64 flex items-center justify-center text-muted-foreground animate-pulse">Loading...</div>
            ) : (
              <ResponsiveContainer width="100%" height={260}>
                <BarChart data={trends?.trends ?? []}>
                  <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
                  <XAxis dataKey="date" fontSize={11} stroke="hsl(var(--muted-foreground))"
                    tickFormatter={(val) => val.slice(5)} />
                  <YAxis fontSize={11} stroke="hsl(var(--muted-foreground))" />
                  <Tooltip contentStyle={{ backgroundColor: 'hsl(var(--card))', border: '1px solid hsl(var(--border))' }} />
                  <Bar dataKey="sent" fill="#3b82f6" name="Sent" radius={[3, 3, 0, 0]} />
                  <Bar dataKey="opened" fill="#10b981" name="Opened" radius={[3, 3, 0, 0]} />
                  <Legend />
                </BarChart>
              </ResponsiveContainer>
            )}
          </CardContent>
        </Card>
      </div>

      {/* By Template & By Segment */}
      <div className="grid gap-4 md:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-base">
              <BarChart3 className="h-4 w-4 text-primary" />Performance by Template
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-3">
              {(byTemplate?.templates ?? []).map((t: Record<string, unknown>, i: number) => (
                <div key={i} className="space-y-1">
                  <div className="flex items-center justify-between text-sm">
                    <div className="flex items-center gap-2">
                      <span className="capitalize font-medium">{String(t.template_type)}</span>
                      <span className="text-xs text-muted-foreground">({String(t.emails_sent)} sent)</span>
                    </div>
                    <div className="flex gap-4 text-xs">
                      <span className="text-blue-600">Open: {formatPercent(Number(t.open_rate))}</span>
                      <span className="text-green-600">CTR: {formatPercent(Number(t.click_rate))}</span>
                      <span className="text-purple-600">{formatCurrency(Number(t.revenue))}</span>
                    </div>
                  </div>
                  <div className="flex gap-1 h-2">
                    <div className="bg-blue-400 rounded-l" style={{ width: `${Math.min(100, Number(t.open_rate))}%` }} />
                    <div className="bg-green-400 rounded-r flex-1" />
                  </div>
                </div>
              ))}
              {(byTemplate?.templates ?? []).length === 0 && (
                <p className="text-sm text-muted-foreground">No template data yet. Send some emails first.</p>
              )}
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-base">
              <BarChart3 className="h-4 w-4 text-primary" />Performance by Segment
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-3">
              {(bySegment?.segments ?? []).map((s: Record<string, unknown>, i: number) => (
                <div key={i} className="space-y-1">
                  <div className="flex items-center justify-between text-sm">
                    <div className="flex items-center gap-2">
                      <span className="font-medium">{String(s.segment_name)}</span>
                      <span className="text-xs text-muted-foreground">({String(s.emails_sent)} sent)</span>
                    </div>
                    <div className="flex gap-4 text-xs">
                      <span className="text-blue-600">Open: {formatPercent(Number(s.open_rate))}</span>
                      <span className="text-green-600">CTR: {formatPercent(Number(s.click_rate))}</span>
                      <span className="text-purple-600">{formatCurrency(Number(s.revenue))}</span>
                    </div>
                  </div>
                  <div className="h-1.5 rounded-full bg-muted overflow-hidden">
                    <div
                      className="h-full rounded-full"
                      style={{
                        width: `${Math.min(100, Number(s.open_rate))}%`,
                        background: COLORS[i % COLORS.length],
                      }}
                    />
                  </div>
                </div>
              ))}
              {(bySegment?.segments ?? []).length === 0 && (
                <p className="text-sm text-muted-foreground">No segment data yet. Create segments and send campaigns.</p>
              )}
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  )
}
