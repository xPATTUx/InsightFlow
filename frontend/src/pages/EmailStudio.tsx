import React, { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { emailApi, segmentsApi, customersApi } from '@/api'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Select } from '@/components/ui/select'
import { DataTable } from '@/components/shared/DataTable'
import { StatusBadge } from '@/components/shared/StatusBadge'
import { formatDateTime } from '@/lib/utils'
import toast from 'react-hot-toast'
import { Mail, Send, Eye, Wand2, X, Users, User } from 'lucide-react'

const TEMPLATE_META: Record<string, { color: string; desc: string; icon: string }> = {
  recommendation: { color: 'bg-blue-100 text-blue-700 border-blue-200', desc: 'AI-powered product picks based on purchase and browsing history', icon: '✨' },
  retention: { color: 'bg-red-100 text-red-700 border-red-200', desc: 'Win-back offer with personalised discount code for at-risk customers', icon: '💝' },
  loyalty: { color: 'bg-purple-100 text-purple-700 border-purple-200', desc: 'Loyalty reward email for Gold and Platinum tier members', icon: '🏆' },
}

export default function EmailStudio() {
  const qc = useQueryClient()
  const [mode, setMode] = useState<'segment' | 'individual'>('segment')
  const [selectedSegmentId, setSelectedSegmentId] = useState<number | null>(null)
  const [selectedCustomerIds, setSelectedCustomerIds] = useState<number[]>([])
  const [templateType, setTemplateType] = useState<string>('')
  const [previewLogId, setPreviewLogId] = useState<number | null>(null)
  const [generatedIds, setGeneratedIds] = useState<number[]>([])
  const [logsPage, setLogsPage] = useState(1)
  const [customerSearch, setCustomerSearch] = useState('')
  const [debouncedCustomerSearch, setDebouncedCustomerSearch] = useState('')

  const { data: segments } = useQuery({ queryKey: ['segments'], queryFn: segmentsApi.list })
  const { data: templates } = useQuery({ queryKey: ['email-templates'], queryFn: emailApi.getTemplates })
  const { data: emailLogs, isLoading: logsLoading } = useQuery({
    queryKey: ['email-logs', logsPage],
    queryFn: () => emailApi.getLogs({ page: logsPage, page_size: 50 }),
    refetchInterval: 5000,
  })
  const { data: previewEmail } = useQuery({
    queryKey: ['email-preview', previewLogId],
    queryFn: () => emailApi.preview(previewLogId!),
    enabled: !!previewLogId,
  })
  const { data: customersData } = useQuery({
    queryKey: ['customers-search', debouncedCustomerSearch],
    queryFn: () => customersApi.list({ page: 1, page_size: 30, search: debouncedCustomerSearch || undefined }),
    enabled: mode === 'individual',
  })

  const handleCustomerSearch = (val: string) => {
    setCustomerSearch(val)
    clearTimeout((window as unknown as Record<string, unknown>)._csTimeout as ReturnType<typeof setTimeout>)
    ;(window as unknown as Record<string, unknown>)._csTimeout = setTimeout(() => setDebouncedCustomerSearch(val), 400)
  }

  const toggleCustomer = (id: number) =>
    setSelectedCustomerIds(prev => prev.includes(id) ? prev.filter(c => c !== id) : [...prev, id])

  const generateMutation = useMutation({
    mutationFn: () => emailApi.generate({
      segment_id: mode === 'segment' ? selectedSegmentId : undefined,
      customer_ids: mode === 'individual' ? selectedCustomerIds : undefined,
      template_type: templateType || undefined,
    }),
    onSuccess: (data) => {
      toast.success(`Generated ${data.total_generated} personalized emails.`)
      setGeneratedIds(data.email_log_ids ?? [])
      qc.invalidateQueries({ queryKey: ['email-logs'] })
    },
    onError: (e: Error) => toast.error(e.message),
  })

  const sendMutation = useMutation({
    mutationFn: () => emailApi.send({
      segment_id: mode === 'segment' ? selectedSegmentId : undefined,
      customer_ids: mode === 'individual' ? selectedCustomerIds : undefined,
      template_type: templateType || undefined,
    }),
    onSuccess: (data) => {
      toast.success(`Sending ${data.total_generated} emails in background!`)
      qc.invalidateQueries({ queryKey: ['email-logs'] })
    },
    onError: (e: Error) => toast.error(e.message),
  })

  const logColumns = [
    { key: 'customer_name', header: 'Customer' },
    { key: 'recipient_email', header: 'Email' },
    { key: 'subject', header: 'Subject' },
    { key: 'template_type', header: 'Template' },
    { key: 'status', header: 'Status', cell: (r: Record<string, unknown>) => <StatusBadge status={String(r.status)} /> },
    { key: 'sent_at', header: 'Sent At', cell: (r: Record<string, unknown>) => formatDateTime(String(r.sent_at ?? '')) },
    {
      key: 'preview', header: 'Preview',
      cell: (r: Record<string, unknown>) => (
        <Button variant="ghost" size="sm" onClick={() => setPreviewLogId(Number(r.id))}>
          <Eye className="h-3.5 w-3.5" />Preview
        </Button>
      ),
    },
  ]

  const canGenerate = mode === 'segment' ? !!selectedSegmentId : selectedCustomerIds.length > 0

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">AI Personalized Email Studio</h1>
        <p className="text-muted-foreground mt-1">Generate and send ML-personalized emails with smart template selection</p>
      </div>

      {/* Template Showcase */}
      <div className="grid gap-4 md:grid-cols-3">
        {(templates ?? []).map((t: Record<string, unknown>) => {
          const meta = TEMPLATE_META[String(t.template_type)] ?? {}
          return (
            <button
              key={String(t.id)}
              onClick={() => setTemplateType(templateType === String(t.template_type) ? '' : String(t.template_type))}
              className={`rounded-xl border-2 p-4 text-left transition-all ${templateType === String(t.template_type) ? 'border-primary shadow-md' : 'border-border hover:border-primary/40'}`}
            >
              <div className="flex items-center gap-2 mb-2">
                <span className="text-2xl">{meta.icon}</span>
                <span className="font-semibold text-sm">{String(t.name)}</span>
              </div>
              <span className={`inline-flex px-2 py-0.5 rounded-full text-xs font-medium border ${meta.color}`}>
                {String(t.template_type)}
              </span>
              <p className="text-xs text-muted-foreground mt-2">{meta.desc}</p>
            </button>
          )
        })}
      </div>
      {!templateType && (
        <p className="text-xs text-muted-foreground">
          💡 Leave template unselected for <strong>auto-selection</strong>: High churn → Retention · Gold/Platinum → Loyalty · Others → Recommendation
        </p>
      )}

      {/* Targeting */}
      <Card>
        <CardHeader>
          <CardTitle className="text-sm flex items-center gap-2">
            <Users className="h-4 w-4" />Select Target Audience
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          {/* Mode toggle */}
          <div className="flex rounded-lg border border-border overflow-hidden w-fit">
            {(['segment', 'individual'] as const).map(m => (
              <button
                key={m}
                onClick={() => setMode(m)}
                className={`flex items-center gap-2 px-4 py-2 text-sm font-medium transition-colors ${mode === m ? 'bg-primary text-primary-foreground' : 'bg-background hover:bg-muted'}`}
              >
                {m === 'segment' ? <><Users className="h-4 w-4" />By Segment</> : <><User className="h-4 w-4" />Individual</>}
              </button>
            ))}
          </div>

          {mode === 'segment' ? (
            <div>
              <label className="text-sm font-medium">Select Segment</label>
              <Select
                value={selectedSegmentId?.toString() ?? ''}
                onChange={e => setSelectedSegmentId(e.target.value ? Number(e.target.value) : null)}
                className="mt-1 max-w-xs"
              >
                <option value="">— Choose a segment —</option>
                {(segments ?? []).map((s: Record<string, unknown>) => (
                  <option key={String(s.id)} value={String(s.id)}>
                    {String(s.name)} ({String(s.customer_count)} customers)
                  </option>
                ))}
              </Select>
            </div>
          ) : (
            <div className="space-y-2">
              <label className="text-sm font-medium">Search & Select Customers</label>
              <Input
                placeholder="Search by name or email..."
                value={customerSearch}
                onChange={e => handleCustomerSearch(e.target.value)}
                className="max-w-xs"
              />
              {selectedCustomerIds.length > 0 && (
                <p className="text-sm font-medium text-primary">{selectedCustomerIds.length} customer(s) selected</p>
              )}
              <div className="max-h-48 overflow-y-auto border border-border rounded-lg divide-y divide-border">
                {(customersData?.items ?? []).map((c: Record<string, unknown>) => (
                  <label key={String(c.id)} className="flex items-center gap-3 px-3 py-2 hover:bg-muted cursor-pointer">
                    <input
                      type="checkbox"
                      checked={selectedCustomerIds.includes(Number(c.id))}
                      onChange={() => toggleCustomer(Number(c.id))}
                      className="h-4 w-4 rounded"
                    />
                    <div>
                      <p className="text-sm font-medium">{String(c.first_name)} {String(c.last_name)}</p>
                      <p className="text-xs text-muted-foreground">{String(c.email)}</p>
                    </div>
                  </label>
                ))}
              </div>
            </div>
          )}

          {/* Actions */}
          <div className="flex gap-3 pt-2">
            <Button
              variant="outline"
              onClick={() => generateMutation.mutate()}
              loading={generateMutation.isPending}
              disabled={!canGenerate}
            >
              <Wand2 className="h-4 w-4" />Generate Previews
            </Button>
            <Button
              onClick={() => sendMutation.mutate()}
              loading={sendMutation.isPending}
              disabled={!canGenerate}
            >
              <Send className="h-4 w-4" />Generate & Send
            </Button>
          </div>

          {generatedIds.length > 0 && (
            <div className="text-sm text-green-600 font-medium">
              ✅ {generatedIds.length} emails generated.
              Click a row below and use Preview to see the HTML.
            </div>
          )}
        </CardContent>
      </Card>

      {/* Email Logs */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2 text-sm">
            <Mail className="h-4 w-4" />Email Log
          </CardTitle>
        </CardHeader>
        <CardContent>
          <DataTable
            columns={logColumns}
            data={(emailLogs?.items ?? []) as Record<string, unknown>[]}
            total={emailLogs?.total ?? 0}
            page={logsPage}
            pageSize={50}
            onPageChange={setLogsPage}
            loading={logsLoading}
            emptyMessage="No emails yet. Generate and send emails above."
          />
        </CardContent>
      </Card>

      {/* Email Preview Modal */}
      {previewLogId && previewEmail && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 p-4">
          <div className="relative w-full max-w-2xl max-h-[90vh] flex flex-col bg-background rounded-2xl shadow-2xl overflow-hidden">
            <div className="flex items-center justify-between p-4 border-b border-border flex-shrink-0">
              <div>
                <p className="font-semibold">{previewEmail.subject}</p>
                <p className="text-xs text-muted-foreground">
                  To: {previewEmail.recipient_email} · Template: {previewEmail.template_type}
                </p>
              </div>
              <Button variant="ghost" size="icon" onClick={() => setPreviewLogId(null)}>
                <X className="h-5 w-5" />
              </Button>
            </div>
            <div className="flex-1 overflow-y-auto">
              <iframe
                srcDoc={previewEmail.html_body ?? ''}
                className="w-full min-h-[600px]"
                title="Email Preview"
                sandbox="allow-same-origin"
              />
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
