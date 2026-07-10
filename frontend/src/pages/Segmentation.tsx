import React, { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { segmentsApi } from '@/api'
import { Segment } from '@/types'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Select } from '@/components/ui/select'
import { DataTable } from '@/components/shared/DataTable'
import { StatusBadge } from '@/components/shared/StatusBadge'
import { formatDateTime } from '@/lib/utils'
import toast from 'react-hot-toast'
import { Plus, Trash2, RefreshCw, Eye, Users, X } from 'lucide-react'

const FILTERABLE_FIELDS = [
  { value: 'age', label: 'Age', type: 'number' },
  { value: 'annual_income', label: 'Annual Income', type: 'number' },
  { value: 'gender', label: 'Gender', type: 'string' },
  { value: 'city', label: 'City', type: 'string' },
  { value: 'country', label: 'Country', type: 'string' },
  { value: 'industry', label: 'Industry', type: 'string' },
  { value: 'total_revenue', label: 'Total Revenue', type: 'number' },
  { value: 'lifetime_value', label: 'Lifetime Value', type: 'number' },
  { value: 'predicted_ltv', label: 'Predicted LTV', type: 'number' },
  { value: 'rfm_score', label: 'RFM Score', type: 'number' },
  { value: 'rfm_segment', label: 'RFM Segment', type: 'string' },
  { value: 'churn_score', label: 'Churn Score', type: 'number' },
  { value: 'churn_risk', label: 'Churn Risk', type: 'string' },
  { value: 'engagement_score', label: 'Engagement Score', type: 'number' },
  { value: 'email_open_rate', label: 'Email Open Rate', type: 'number' },
  { value: 'email_click_rate', label: 'Email Click Rate', type: 'number' },
  { value: 'purchase_frequency', label: 'Purchase Frequency', type: 'number' },
  { value: 'loyalty_tier', label: 'Loyalty Tier', type: 'string' },
  { value: 'sentiment_label', label: 'Sentiment', type: 'string' },
  { value: 'preferred_category', label: 'Preferred Category', type: 'string' },
  { value: 'recency_days', label: 'Recency (days)', type: 'number' },
  { value: 'frequency', label: 'Purchase Count', type: 'number' },
  { value: 'monetary_value', label: 'Monetary Value', type: 'number' },
]

const OPERATORS = {
  number: [
    { value: 'eq', label: '= Equal' },
    { value: 'neq', label: '≠ Not Equal' },
    { value: 'gt', label: '> Greater Than' },
    { value: 'gte', label: '≥ Greater or Equal' },
    { value: 'lt', label: '< Less Than' },
    { value: 'lte', label: '≤ Less or Equal' },
    { value: 'between', label: 'Between' },
  ],
  string: [
    { value: 'eq', label: '= Equal' },
    { value: 'neq', label: '≠ Not Equal' },
    { value: 'contains', label: 'Contains' },
    { value: 'in', label: 'In (comma-separated)' },
  ],
}

interface Rule {
  field: string
  operator: string
  value: string
  value2: string
  data_type: string
}

export default function Segmentation() {
  const qc = useQueryClient()
  const [showForm, setShowForm] = useState(false)
  const [editingId, setEditingId] = useState<number | null>(null)
  const [name, setName] = useState('')
  const [description, setDescription] = useState('')
  const [filterLogic, setFilterLogic] = useState<'AND' | 'OR'>('AND')
  const [rules, setRules] = useState<Rule[]>([{ field: 'total_revenue', operator: 'gt', value: '100', value2: '', data_type: 'number' }])
  const [previewSegId, setPreviewSegId] = useState<number | null>(null)
  const [previewPage, setPreviewPage] = useState(1)

  const { data: segments, isLoading } = useQuery<Segment[]>({
    queryKey: ['segments'],
    queryFn: segmentsApi.list,
  })

  const { data: previewData, isLoading: previewLoading } = useQuery({
    queryKey: ['segment-customers', previewSegId, previewPage],
    queryFn: () => segmentsApi.getCustomers(previewSegId!, previewPage, 20),
    enabled: !!previewSegId,
  })

  const saveMutation = useMutation({
    mutationFn: () => {
      const payload = {
        name, description, filter_logic: filterLogic,
        rules: rules.map(r => ({ ...r })),
      }
      return editingId ? segmentsApi.update(editingId, payload) : segmentsApi.create(payload)
    },
    onSuccess: () => {
      toast.success(editingId ? 'Segment updated' : 'Segment created')
      qc.invalidateQueries({ queryKey: ['segments'] })
      resetForm()
    },
    onError: (e: Error) => toast.error(e.message),
  })

  const deleteMutation = useMutation({
    mutationFn: (id: number) => segmentsApi.delete(id),
    onSuccess: () => {
      toast.success('Segment deleted')
      qc.invalidateQueries({ queryKey: ['segments'] })
    },
  })

  const computeMutation = useMutation({
    mutationFn: (id: number) => segmentsApi.compute(id),
    onSuccess: (data) => {
      toast.success(`Segment computed: ${data.customer_count} customers`)
      qc.invalidateQueries({ queryKey: ['segments'] })
    },
  })

  const resetForm = () => {
    setShowForm(false)
    setEditingId(null)
    setName('')
    setDescription('')
    setFilterLogic('AND')
    setRules([{ field: 'total_revenue', operator: 'gt', value: '100', value2: '', data_type: 'number' }])
  }

  const openEdit = (seg: Segment) => {
    setEditingId(seg.id)
    setName(seg.name)
    setDescription(seg.description ?? '')
    setFilterLogic(seg.filter_logic as 'AND' | 'OR')
    setRules(seg.rules.map(r => ({
      field: r.field, operator: r.operator, value: r.value,
      value2: r.value2 ?? '', data_type: r.data_type,
    })))
    setShowForm(true)
  }

  const addRule = () => setRules(prev => [...prev, { field: 'total_revenue', operator: 'gt', value: '0', value2: '', data_type: 'number' }])
  const removeRule = (i: number) => setRules(prev => prev.filter((_, idx) => idx !== i))
  const updateRule = (i: number, updates: Partial<Rule>) => {
    setRules(prev => prev.map((r, idx) => {
      if (idx !== i) return r
      const next = { ...r, ...updates }
      if (updates.field) {
        const fieldDef = FILTERABLE_FIELDS.find(f => f.value === updates.field)
        next.data_type = fieldDef?.type ?? 'string'
        next.operator = fieldDef?.type === 'number' ? 'gt' : 'eq'
      }
      return next
    }))
  }

  const previewColumns = [
    { key: 'name', header: 'Name' },
    { key: 'email', header: 'Email' },
    { key: 'city', header: 'City' },
    { key: 'country', header: 'Country' },
    { key: 'total_revenue', header: 'Revenue', cell: (r: Record<string, unknown>) => `$${Number(r.total_revenue ?? 0).toFixed(0)}` },
    { key: 'churn_risk', header: 'Churn Risk', cell: (r: Record<string, unknown>) => <StatusBadge status={String(r.churn_risk ?? '')} /> },
    { key: 'loyalty_tier', header: 'Tier', cell: (r: Record<string, unknown>) => <StatusBadge status={String(r.loyalty_tier ?? '')} /> },
  ]

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Customer Segmentation</h1>
          <p className="text-muted-foreground mt-1">Create dynamic segments with rule-based filters</p>
        </div>
        <Button onClick={() => { resetForm(); setShowForm(true) }}>
          <Plus className="h-4 w-4" />
          New Segment
        </Button>
      </div>

      {/* Segment Form */}
      {showForm && (
        <Card className="border-primary/30 shadow-md">
          <CardHeader>
            <div className="flex items-center justify-between">
              <CardTitle>{editingId ? 'Edit' : 'Create'} Customer Segment</CardTitle>
              <Button variant="ghost" size="icon" onClick={resetForm}><X className="h-4 w-4" /></Button>
            </div>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="text-sm font-medium">Segment Name *</label>
                <Input value={name} onChange={e => setName(e.target.value)} placeholder="e.g. High Value Customers" className="mt-1" />
              </div>
              <div>
                <label className="text-sm font-medium">Description</label>
                <Input value={description} onChange={e => setDescription(e.target.value)} placeholder="Optional description" className="mt-1" />
              </div>
            </div>

            <div className="flex items-center gap-4">
              <span className="text-sm font-medium">Match rules using:</span>
              <div className="flex rounded-md border border-border overflow-hidden">
                {(['AND', 'OR'] as const).map(logic => (
                  <button
                    key={logic}
                    onClick={() => setFilterLogic(logic)}
                    className={`px-4 py-1.5 text-sm font-medium transition-colors ${filterLogic === logic ? 'bg-primary text-primary-foreground' : 'bg-background hover:bg-muted'}`}
                  >
                    {logic}
                  </button>
                ))}
              </div>
            </div>

            <div className="space-y-3">
              <div className="flex items-center justify-between">
                <span className="text-sm font-medium">Filter Rules</span>
                <Button variant="outline" size="sm" onClick={addRule}><Plus className="h-3 w-3" />Add Rule</Button>
              </div>
              {rules.map((rule, i) => {
                const fieldDef = FILTERABLE_FIELDS.find(f => f.value === rule.field)
                const ops = OPERATORS[rule.data_type as keyof typeof OPERATORS] ?? OPERATORS.string
                return (
                  <div key={i} className="flex items-center gap-2 rounded-lg bg-muted/50 p-3">
                    {i > 0 && (
                      <span className="text-xs font-bold text-muted-foreground w-8 text-center">{filterLogic}</span>
                    )}
                    {i === 0 && <span className="w-8" />}
                    <Select value={rule.field} onChange={e => updateRule(i, { field: e.target.value })} className="w-44">
                      {FILTERABLE_FIELDS.map(f => <option key={f.value} value={f.value}>{f.label}</option>)}
                    </Select>
                    <Select value={rule.operator} onChange={e => updateRule(i, { operator: e.target.value })} className="w-36">
                      {ops.map(o => <option key={o.value} value={o.value}>{o.label}</option>)}
                    </Select>
                    <Input
                      value={rule.value}
                      onChange={e => updateRule(i, { value: e.target.value })}
                      placeholder="Value"
                      className="w-32"
                    />
                    {rule.operator === 'between' && (
                      <>
                        <span className="text-xs text-muted-foreground">and</span>
                        <Input
                          value={rule.value2}
                          onChange={e => updateRule(i, { value2: e.target.value })}
                          placeholder="Max value"
                          className="w-32"
                        />
                      </>
                    )}
                    <Button variant="ghost" size="icon" onClick={() => removeRule(i)} className="text-destructive hover:text-destructive">
                      <Trash2 className="h-3.5 w-3.5" />
                    </Button>
                  </div>
                )
              })}
            </div>

            <div className="flex justify-end gap-2 pt-2">
              <Button variant="outline" onClick={resetForm}>Cancel</Button>
              <Button onClick={() => saveMutation.mutate()} loading={saveMutation.isPending} disabled={!name}>
                {editingId ? 'Update' : 'Create'} Segment
              </Button>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Segments List */}
      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
        {isLoading ? (
          Array.from({ length: 3 }).map((_, i) => (
            <div key={i} className="rounded-xl border border-border h-40 animate-pulse bg-muted" />
          ))
        ) : (segments ?? []).length === 0 ? (
          <div className="col-span-3 flex flex-col items-center justify-center h-40 text-muted-foreground rounded-xl border border-dashed">
            <Users className="h-10 w-10 mb-2 opacity-30" />
            <p>No segments yet. Create your first segment.</p>
          </div>
        ) : (
          (segments ?? []).map(seg => (
            <Card key={seg.id} className={previewSegId === seg.id ? 'border-primary' : ''}>
              <CardContent className="pt-5 space-y-3">
                <div className="flex items-start justify-between">
                  <div>
                    <h3 className="font-semibold">{seg.name}</h3>
                    {seg.description && <p className="text-xs text-muted-foreground mt-0.5">{seg.description}</p>}
                  </div>
                  <div className="flex items-center gap-1 text-2xl font-bold text-primary">{seg.customer_count.toLocaleString()}</div>
                </div>

                <div className="flex flex-wrap gap-1">
                  {seg.rules.slice(0, 3).map((r, i) => (
                    <span key={i} className="inline-flex items-center gap-1 rounded-full bg-muted px-2 py-0.5 text-xs">
                      <span className="font-medium">{r.field}</span>
                      <span className="text-muted-foreground">{r.operator}</span>
                      <span>{r.value}</span>
                    </span>
                  ))}
                  {seg.rules.length > 3 && (
                    <span className="rounded-full bg-muted px-2 py-0.5 text-xs text-muted-foreground">+{seg.rules.length - 3} more</span>
                  )}
                </div>

                <p className="text-xs text-muted-foreground">
                  Logic: <strong>{seg.filter_logic}</strong> ·
                  Last computed: {seg.last_computed_at ? formatDateTime(seg.last_computed_at) : 'Never'}
                </p>

                <div className="flex gap-2 pt-1">
                  <Button variant="outline" size="sm" onClick={() => computeMutation.mutate(seg.id)} loading={computeMutation.isPending}>
                    <RefreshCw className="h-3 w-3" />Recompute
                  </Button>
                  <Button variant="outline" size="sm" onClick={() => { setPreviewSegId(previewSegId === seg.id ? null : seg.id); setPreviewPage(1) }}>
                    <Eye className="h-3 w-3" />{previewSegId === seg.id ? 'Hide' : 'Preview'}
                  </Button>
                  <Button variant="ghost" size="sm" onClick={() => openEdit(seg)}>Edit</Button>
                  <Button variant="ghost" size="sm" className="text-destructive hover:text-destructive ml-auto"
                    onClick={() => deleteMutation.mutate(seg.id)}>
                    <Trash2 className="h-3 w-3" />
                  </Button>
                </div>
              </CardContent>
            </Card>
          ))
        )}
      </div>

      {/* Preview Table */}
      {previewSegId && (
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-sm">
              <Users className="h-4 w-4" />
              Segment Members Preview
            </CardTitle>
          </CardHeader>
          <CardContent>
            <DataTable
              columns={previewColumns}
              data={(previewData?.items ?? []) as Record<string, unknown>[]}
              total={previewData?.total ?? 0}
              page={previewPage}
              pageSize={20}
              onPageChange={setPreviewPage}
              loading={previewLoading}
            />
          </CardContent>
        </Card>
      )}
    </div>
  )
}
