import React from 'react'
import { useQuery } from '@tanstack/react-query'
import { dashboardApi } from '@/api'
import { KpiCard } from '@/components/shared/KpiCard'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { formatCurrency, formatNumber, formatPercent } from '@/lib/utils'
import { Users, DollarSign, Database, Target, Mail, TrendingUp, AlertTriangle, ShoppingCart } from 'lucide-react'
import { LineChart, Line, BarChart, Bar, PieChart, Pie, Cell, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend } from 'recharts'

const COLORS = ['#3b82f6', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6', '#ec4899']

export default function Dashboard() {
  const { data: kpis, isLoading: kpisLoading } = useQuery({
    queryKey: ['dashboard-kpis'],
    queryFn: dashboardApi.getKpis,
  })

  const { data: charts, isLoading: chartsLoading } = useQuery({
    queryKey: ['dashboard-charts'],
    queryFn: dashboardApi.getCharts,
  })

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Executive Dashboard</h1>
        <p className="text-muted-foreground mt-1">Real-time overview of your customer intelligence platform</p>
      </div>

      {/* KPIs */}
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
        <KpiCard
          title="Total Customers"
          value={kpisLoading ? '—' : formatNumber(kpis?.total_customers ?? 0)}
          icon={Users}
          iconColor="text-blue-600"
          loading={kpisLoading}
        />
        <KpiCard
          title="Total Revenue"
          value={kpisLoading ? '—' : formatCurrency(kpis?.total_revenue ?? 0)}
          icon={DollarSign}
          iconColor="text-green-600"
          loading={kpisLoading}
        />
        <KpiCard
          title="Unified Profiles"
          value={kpisLoading ? '—' : formatNumber(kpis?.unified_profiles ?? 0)}
          subtitle={kpis?.data_processed ? 'Data processed' : 'Run processing'}
          icon={Database}
          iconColor="text-purple-600"
          loading={kpisLoading}
        />
        <KpiCard
          title="Active Segments"
          value={kpisLoading ? '—' : formatNumber(kpis?.active_segments ?? 0)}
          icon={Target}
          iconColor="text-orange-600"
          loading={kpisLoading}
        />
        <KpiCard
          title="Emails Sent"
          value={kpisLoading ? '—' : formatNumber(kpis?.emails_sent ?? 0)}
          icon={Mail}
          iconColor="text-indigo-600"
          loading={kpisLoading}
        />
        <KpiCard
          title="Avg Lifetime Value"
          value={kpisLoading ? '—' : formatCurrency(kpis?.avg_ltv ?? 0)}
          icon={TrendingUp}
          iconColor="text-teal-600"
          loading={kpisLoading}
        />
        <KpiCard
          title="High Churn Risk"
          value={kpisLoading ? '—' : formatNumber(kpis?.high_churn_customers ?? 0)}
          subtitle="Customers at risk"
          icon={AlertTriangle}
          iconColor="text-red-600"
          loading={kpisLoading}
        />
        <KpiCard
          title="Avg Order Value"
          value={kpisLoading ? '—' : formatCurrency(kpis?.avg_order_value ?? 0)}
          icon={ShoppingCart}
          iconColor="text-cyan-600"
          loading={kpisLoading}
        />
      </div>

      {/* Charts Row 1 */}
      <div className="grid gap-4 md:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Customer Growth (Last 12 Months)</CardTitle>
          </CardHeader>
          <CardContent>
            {chartsLoading ? (
              <div className="h-72 flex items-center justify-center">
                <div className="animate-pulse text-muted-foreground">Loading...</div>
              </div>
            ) : (
              <ResponsiveContainer width="100%" height={280}>
                <LineChart data={charts?.customer_growth ?? []}>
                  <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
                  <XAxis dataKey="label" fontSize={12} stroke="hsl(var(--muted-foreground))" />
                  <YAxis fontSize={12} stroke="hsl(var(--muted-foreground))" />
                  <Tooltip contentStyle={{ backgroundColor: 'hsl(var(--card))', border: '1px solid hsl(var(--border))' }} />
                  <Line type="monotone" dataKey="value" stroke="#3b82f6" strokeWidth={2} dot={{ r: 3 }} />
                </LineChart>
              </ResponsiveContainer>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-base">Revenue Trend (Last 12 Months)</CardTitle>
          </CardHeader>
          <CardContent>
            {chartsLoading ? (
              <div className="h-72 flex items-center justify-center">
                <div className="animate-pulse text-muted-foreground">Loading...</div>
              </div>
            ) : (
              <ResponsiveContainer width="100%" height={280}>
                <LineChart data={charts?.revenue_trend ?? []}>
                  <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
                  <XAxis dataKey="label" fontSize={12} stroke="hsl(var(--muted-foreground))" />
                  <YAxis fontSize={12} stroke="hsl(var(--muted-foreground))" />
                  <Tooltip
                    contentStyle={{ backgroundColor: 'hsl(var(--card))', border: '1px solid hsl(var(--border))' }}
                    formatter={(value: number) => formatCurrency(value)}
                  />
                  <Line type="monotone" dataKey="value" stroke="#10b981" strokeWidth={2} dot={{ r: 3 }} />
                </LineChart>
              </ResponsiveContainer>
            )}
          </CardContent>
        </Card>
      </div>

      {/* Charts Row 2 */}
      <div className="grid gap-4 md:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Churn Risk Distribution</CardTitle>
          </CardHeader>
          <CardContent>
            {chartsLoading ? (
              <div className="h-72 flex items-center justify-center">
                <div className="animate-pulse text-muted-foreground">Loading...</div>
              </div>
            ) : (
              <ResponsiveContainer width="100%" height={280}>
                <PieChart>
                  <Pie
                    data={charts?.churn_distribution ?? []}
                    cx="50%"
                    cy="50%"
                    labelLine={false}
                    label={({ label, value }) => `${label}: ${value}`}
                    outerRadius={100}
                    fill="#8884d8"
                    dataKey="value"
                  >
                    {(charts?.churn_distribution ?? []).map((_: unknown, index: number) => (
                      <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip contentStyle={{ backgroundColor: 'hsl(var(--card))', border: '1px solid hsl(var(--border))' }} />
                </PieChart>
              </ResponsiveContainer>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-base">Top Product Categories by Revenue</CardTitle>
          </CardHeader>
          <CardContent>
            {chartsLoading ? (
              <div className="h-72 flex items-center justify-center">
                <div className="animate-pulse text-muted-foreground">Loading...</div>
              </div>
            ) : (
              <ResponsiveContainer width="100%" height={280}>
                <BarChart data={charts?.top_categories ?? []}>
                  <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
                  <XAxis dataKey="label" fontSize={11} stroke="hsl(var(--muted-foreground))" />
                  <YAxis fontSize={12} stroke="hsl(var(--muted-foreground))" />
                  <Tooltip
                    contentStyle={{ backgroundColor: 'hsl(var(--card))', border: '1px solid hsl(var(--border))' }}
                    formatter={(value: number) => formatCurrency(value)}
                  />
                  <Bar dataKey="value" fill="#8b5cf6" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  )
}
