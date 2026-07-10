import React, { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { mlApi } from '@/api'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { DataTable } from '@/components/shared/DataTable'
import { StatusBadge } from '@/components/shared/StatusBadge'
import { formatCurrency, formatDateTime, formatPercent } from '@/lib/utils'
import toast from 'react-hot-toast'
import { Brain, Play, CheckCircle2, Clock, BarChart3, Zap } from 'lucide-react'
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Cell, PieChart, Pie } from 'recharts'

const MODEL_INFO: Record<string, { description: string; icon: string; color: string }> = {
  churn: { description: 'XGBoost classifier that predicts customer churn probability using RFM, engagement, and behavioural signals.', icon: '⚠️', color: 'text-red-600' },
  recommendation: { description: 'Implicit ALS collaborative filtering that generates personalised product recommendations.', icon: '🎯', color: 'text-blue-600' },
  sentiment: { description: 'TF-IDF + Logistic Regression that classifies review sentiment as positive, neutral, or negative.', icon: '💬', color: 'text-green-600' },
  anomaly: { description: 'Isolation Forest that detects anomalous spending and engagement patterns.', icon: '🔍', color: 'text-orange-600' },
  ltv: { description: 'XGBoost regressor that predicts 24-month Customer Lifetime Value based on customer behaviour.', icon: '💰', color: 'text-purple-600' },
}

const COLORS = ['#3b82f6', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6']

export default function MLIntelligence() {
  const qc = useQueryClient()
  const [predTab, setPredTab] = useState<'churn' | 'ltv' | 'sentiment' | 'anomaly'>('churn')
  const [config, setConfig] = useState({
    run_churn: true, run_recommendations: true, run_sentiment: true,
    run_anomaly: true, run_ltv: true,
    churn_threshold: 0.5, recommendation_count: 5,
  })

  const { data: models, isLoading: modelsLoading } = useQuery({
    queryKey: ['ml-models'],
    queryFn: mlApi.getModels,
    refetchInterval: 8000,
  })

  const { data: stats } = useQuery({
    queryKey: ['ml-stats'],
    queryFn: mlApi.getStats,
    refetchInterval: 8000,
  })

  const { data: predictions, isLoading: predsLoading } = useQuery({
    queryKey: ['ml-predictions', predTab],
    queryFn: () => mlApi.getPredictions(predTab),
    refetchInterval: 8000,
  })

  const runMutation = useMutation({
    mutationFn: () => mlApi.runPipeline(config),
    onSuccess: () => {
      toast.success('ML pipeline started. Results will appear when complete (usually 1–2 min).')
      setTimeout(() => {
        qc.invalidateQueries({ queryKey: ['ml-models'] })
        qc.invalidateQueries({ queryKey: ['ml-stats'] })
        qc.invalidateQueries({ queryKey: ['ml-predictions'] })
      }, 5000)
    },
    onError: (e: Error) => toast.error(e.message),
  })

  const predColumns = [
    { key: 'customer_name', header: 'Customer' },
    {
      key: 'prediction_value', header: predTab === 'ltv' ? 'Predicted LTV' : predTab === 'churn' ? 'Churn Score' : 'Score',
      cell: (r: Record<string, unknown>) => predTab === 'ltv'
        ? formatCurrency(Number(r.prediction_value))
        : predTab === 'churn'
        ? formatPercent(Number(r.prediction_value) * 100)
        : Number(r.prediction_value)?.toFixed(3),
    },
    { key: 'prediction_label', header: 'Label', cell: (r: Record<string, unknown>) => <StatusBadge status={String(r.prediction_label)} /> },
    { key: 'confidence', header: 'Confidence', cell: (r: Record<string, unknown>) => formatPercent(Number(r.confidence) * 100) },
    { key: 'predicted_at', header: 'Predicted At', cell: (r: Record<string, unknown>) => formatDateTime(String(r.predicted_at)) },
  ]

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">ML Intelligence</h1>
          <p className="text-muted-foreground mt-1">Train models, generate predictions, and explore AI-powered insights</p>
        </div>
      </div>

      <div className="grid gap-4 lg:grid-cols-3">
        {/* Pipeline Config */}
        <div className="lg:col-span-1 space-y-4">
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2 text-sm">
                <Zap className="h-4 w-4 text-yellow-500" />AI Pipeline Configuration
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-3">
              {Object.entries({
                run_churn: '🔴 Churn Prediction',
                run_recommendations: '🎯 Recommendations',
                run_sentiment: '💬 Sentiment Analysis',
                run_anomaly: '🔍 Anomaly Detection',
                run_ltv: '💰 LTV Prediction',
              }).map(([key, label]) => (
                <label key={key} className="flex items-center justify-between text-sm cursor-pointer">
                  <span>{label}</span>
                  <input
                    type="checkbox"
                    checked={config[key as keyof typeof config] as boolean}
                    onChange={e => setConfig(prev => ({ ...prev, [key]: e.target.checked }))}
                    className="h-4 w-4 rounded"
                  />
                </label>
              ))}

              <div className="pt-2 space-y-2">
                <div>
                  <label className="text-xs font-medium text-muted-foreground">Churn Threshold ({config.churn_threshold})</label>
                  <input
                    type="range" min={0.1} max={0.9} step={0.05}
                    value={config.churn_threshold}
                    onChange={e => setConfig(prev => ({ ...prev, churn_threshold: Number(e.target.value) }))}
                    className="w-full mt-1"
                  />
                </div>
                <div>
                  <label className="text-xs font-medium text-muted-foreground">Recommendations per Customer ({config.recommendation_count})</label>
                  <input
                    type="range" min={3} max={10} step={1}
                    value={config.recommendation_count}
                    onChange={e => setConfig(prev => ({ ...prev, recommendation_count: Number(e.target.value) }))}
                    className="w-full mt-1"
                  />
                </div>
              </div>

              <Button className="w-full mt-2" onClick={() => runMutation.mutate()} loading={runMutation.isPending}>
                <Play className="h-4 w-4" />Run AI Pipeline
              </Button>
            </CardContent>
          </Card>

          {/* Stats */}
          {stats && (
            <Card>
              <CardHeader><CardTitle className="text-sm">Pipeline Stats</CardTitle></CardHeader>
              <CardContent className="space-y-2 text-sm">
                <div className="flex justify-between">
                  <span className="text-muted-foreground">Total Predictions</span>
                  <strong>{stats.total_predictions?.toLocaleString()}</strong>
                </div>
                <div className="flex justify-between">
                  <span className="text-muted-foreground">Recommendations</span>
                  <strong>{stats.total_recommendations?.toLocaleString()}</strong>
                </div>
                <div className="flex justify-between">
                  <span className="text-muted-foreground">High Churn Risk</span>
                  <strong className="text-red-600">{stats.churn_high_risk?.toLocaleString()}</strong>
                </div>
              </CardContent>
            </Card>
          )}
        </div>

        {/* Models Grid */}
        <div className="lg:col-span-2">
          <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">
            {modelsLoading
              ? Array.from({ length: 5 }).map((_, i) => (
                <div key={i} className="h-40 rounded-xl border animate-pulse bg-muted" />
              ))
              : (models ?? []).map((m: Record<string, unknown>) => {
                const info = MODEL_INFO[String(m.model_type)] ?? {}
                return (
                  <Card key={String(m.id)} className={m.is_trained ? 'border-green-200 dark:border-green-900' : ''}>
                    <CardContent className="pt-4 space-y-2">
                      <div className="flex items-center justify-between">
                        <span className="text-2xl">{info.icon ?? '🤖'}</span>
                        {m.is_trained
                          ? <span className="flex items-center gap-1 text-xs font-medium text-green-600"><CheckCircle2 className="h-3.5 w-3.5" />Trained</span>
                          : <span className="flex items-center gap-1 text-xs font-medium text-muted-foreground"><Clock className="h-3.5 w-3.5" />Not trained</span>
                        }
                      </div>
                      <p className="font-semibold text-sm">{String(m.name)}</p>
                      <p className="text-xs text-muted-foreground leading-relaxed">{info.description}</p>
                      {m.metrics != null && (
                        <div className="flex flex-wrap gap-1 pt-1">
                          {Object.entries(m.metrics as Record<string, number>).map(([k, v]) => (
                            <span key={k} className="rounded bg-muted px-2 py-0.5 text-xs">
                              {k}: <strong>{typeof v === 'number' && v < 2 ? formatPercent(v * 100) : String(v)}</strong>
                            </span>
                          ))}
                        </div>
                      )}
                      {m.trained_at != null && (
                        <p className="text-xs text-muted-foreground">Trained {formatDateTime(String(m.trained_at))}</p>
                      )}
                    </CardContent>
                  </Card>
                )
              })
            }
          </div>

          {/* Charts */}
          {stats && (
            <div className="mt-4 grid gap-4 md:grid-cols-2">
              <Card>
                <CardHeader><CardTitle className="text-sm">Churn Risk Distribution</CardTitle></CardHeader>
                <CardContent>
                  <ResponsiveContainer width="100%" height={180}>
                    <PieChart>
                      <Pie data={stats.churn_distribution} dataKey="count" nameKey="label" cx="50%" cy="50%" outerRadius={70}
                        label={({ label, count }) => `${label}: ${count}`}>
                        {(stats.churn_distribution ?? []).map((_: unknown, i: number) => (
                          <Cell key={i} fill={COLORS[i % COLORS.length]} />
                        ))}
                      </Pie>
                      <Tooltip />
                    </PieChart>
                  </ResponsiveContainer>
                </CardContent>
              </Card>
              <Card>
                <CardHeader><CardTitle className="text-sm">Sentiment Distribution</CardTitle></CardHeader>
                <CardContent>
                  <ResponsiveContainer width="100%" height={180}>
                    <BarChart data={stats.sentiment_distribution}>
                      <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
                      <XAxis dataKey="label" fontSize={12} />
                      <YAxis fontSize={12} />
                      <Tooltip />
                      <Bar dataKey="count" fill="#8b5cf6" radius={[4, 4, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </CardContent>
              </Card>
            </div>
          )}
        </div>
      </div>

      {/* Predictions Table */}
      <Card>
        <CardHeader>
          <div className="flex items-center justify-between">
            <CardTitle className="flex items-center gap-2 text-sm">
              <BarChart3 className="h-4 w-4 text-primary" />Prediction Results
            </CardTitle>
            <div className="flex gap-1">
              {(['churn', 'ltv', 'sentiment', 'anomaly'] as const).map(t => (
                <button key={t} onClick={() => setPredTab(t)}
                  className={`px-3 py-1 text-xs rounded-md capitalize font-medium ${predTab === t ? 'bg-primary text-primary-foreground' : 'bg-muted hover:bg-accent'}`}>
                  {t}
                </button>
              ))}
            </div>
          </div>
        </CardHeader>
        <CardContent>
          <DataTable
            columns={predColumns}
            data={(predictions?.items ?? []) as Record<string, unknown>[]}
            total={predictions?.total ?? 0}
            loading={predsLoading}
            emptyMessage="No predictions yet. Run the AI pipeline first."
          />
        </CardContent>
      </Card>
    </div>
  )
}
