import React from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { customersApi } from '@/api'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { StatusBadge } from '@/components/shared/StatusBadge'
import { formatCurrency, formatDate, formatDateTime, formatPercent } from '@/lib/utils'
import { ArrowLeft, User, ShoppingCart, Globe, Star, Mail, Brain, Package } from 'lucide-react'
import { CustomerDetail as CustomerDetailType } from '@/types'

function InfoRow({ label, value }: { label: string; value: React.ReactNode }) {
  return (
    <div className="flex items-start justify-between py-2 border-b border-border last:border-0">
      <span className="text-sm text-muted-foreground w-40 flex-shrink-0">{label}</span>
      <span className="text-sm font-medium text-right">{value ?? '—'}</span>
    </div>
  )
}

export default function CustomerDetail() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()

  const { data, isLoading } = useQuery<CustomerDetailType>({
    queryKey: ['customer-detail', id],
    queryFn: () => customersApi.getDetail(Number(id)),
    enabled: !!id,
  })

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-pulse text-muted-foreground">Loading customer profile...</div>
      </div>
    )
  }

  if (!data) return null

  const { customer, profile, identities, recent_transactions, recent_events,
    recent_reviews, email_engagements, predictions, recommendations } = data

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center gap-4">
        <Button variant="ghost" size="icon" onClick={() => navigate(-1)}>
          <ArrowLeft className="h-5 w-5" />
        </Button>
        <div>
          <h1 className="text-3xl font-bold">{customer.first_name} {customer.last_name}</h1>
          <p className="text-muted-foreground">{customer.email} · {customer.external_id}</p>
        </div>
        {profile?.loyalty_tier && <StatusBadge status={profile.loyalty_tier} />}
        {profile?.churn_risk && <StatusBadge status={profile.churn_risk} />}
      </div>

      <div className="grid gap-4 lg:grid-cols-3">
        {/* Personal Info */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-sm">
              <User className="h-4 w-4 text-blue-500" />Personal Information
            </CardTitle>
          </CardHeader>
          <CardContent>
            <InfoRow label="Full Name" value={`${customer.first_name} ${customer.last_name}`} />
            <InfoRow label="Email" value={customer.email} />
            <InfoRow label="Phone" value={customer.phone} />
            <InfoRow label="Age" value={customer.age} />
            <InfoRow label="Gender" value={customer.gender} />
            <InfoRow label="City" value={customer.city} />
            <InfoRow label="Country" value={customer.country} />
            <InfoRow label="Company" value={customer.company} />
            <InfoRow label="Job Title" value={customer.job_title} />
            <InfoRow label="Industry" value={customer.industry} />
            <InfoRow label="Annual Income" value={customer.annual_income ? formatCurrency(customer.annual_income) : '—'} />
            <InfoRow label="Source" value={customer.source} />
            <InfoRow label="Member Since" value={formatDate(customer.created_at)} />
          </CardContent>
        </Card>

        {/* Calculated Insights */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-sm">
              <Brain className="h-4 w-4 text-purple-500" />Calculated Insights
            </CardTitle>
          </CardHeader>
          <CardContent>
            {profile ? (
              <>
                <InfoRow label="Total Revenue" value={formatCurrency(profile.total_revenue)} />
                <InfoRow label="Lifetime Value" value={formatCurrency(profile.lifetime_value)} />
                <InfoRow label="Predicted LTV" value={formatCurrency(profile.predicted_ltv)} />
                <InfoRow label="Avg Order Value" value={formatCurrency(profile.average_order_value)} />
                <InfoRow label="Purchase Frequency" value={`${profile.purchase_frequency?.toFixed(1)}/mo`} />
                <InfoRow label="Total Purchases" value={profile.frequency} />
                <InfoRow label="Last Purchase" value={formatDate(profile.last_purchase_date)} />
                <InfoRow label="Recency" value={`${profile.recency_days ?? '—'} days ago`} />
                <InfoRow label="RFM Score" value={profile.rfm_score?.toFixed(2)} />
                <InfoRow label="RFM Segment" value={profile.rfm_segment} />
                <InfoRow label="Engagement Score" value={profile.engagement_score?.toFixed(1)} />
                <InfoRow label="Churn Score" value={profile.churn_score ? formatPercent(profile.churn_score * 100) : '—'} />
                <InfoRow label="Churn Risk" value={<StatusBadge status={profile.churn_risk ?? ''} />} />
                <InfoRow label="Sentiment" value={<StatusBadge status={profile.sentiment_label ?? ''} />} />
                <InfoRow label="Loyalty Tier" value={<StatusBadge status={profile.loyalty_tier ?? ''} />} />
                <InfoRow label="Loyalty Points" value={profile.loyalty_points?.toLocaleString()} />
                <InfoRow label="Preferred Category" value={profile.preferred_category} />
              </>
            ) : (
              <p className="text-sm text-muted-foreground">Run data processing to generate insights</p>
            )}
          </CardContent>
        </Card>

        {/* Identities */}
        <Card>
          <CardHeader>
            <CardTitle className="text-sm">Identity Graphs</CardTitle>
          </CardHeader>
          <CardContent className="space-y-2">
            {identities.length === 0 ? (
              <p className="text-sm text-muted-foreground">No identities resolved</p>
            ) : (
              (identities as Record<string, unknown>[]).map((ident, i) => (
                <div key={i} className="flex items-center gap-2 rounded-lg bg-muted/50 p-2 text-xs">
                  <span className="capitalize font-medium">{String(ident.identity_type)}</span>
                  <span className="text-muted-foreground truncate">{String(ident.identity_value)}</span>
                  {Boolean(ident.is_primary) && <span className="ml-auto text-primary font-semibold">Primary</span>}
                </div>
              ))
            )}
          </CardContent>
        </Card>
      </div>

      {/* Recommendations */}
      {recommendations.length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-sm">
              <Package className="h-4 w-4 text-orange-500" />AI Product Recommendations
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid gap-4 grid-cols-2 md:grid-cols-5">
              {(recommendations as Record<string, unknown>[]).map((rec, i) => (
                <div key={i} className="rounded-lg border border-border overflow-hidden text-sm">
                  <img
                    src={String(rec.product_image_url || 'https://picsum.photos/200/150')}
                    alt={String(rec.product_name)}
                    className="w-full h-28 object-cover"
                  />
                  <div className="p-2">
                    <p className="font-medium text-xs leading-tight truncate">{String(rec.product_name)}</p>
                    <p className="text-muted-foreground text-xs">{String(rec.product_category)}</p>
                    <p className="text-primary font-bold text-xs mt-1">{formatCurrency(Number(rec.product_price))}</p>
                    <p className="text-xs text-muted-foreground capitalize mt-0.5">{String(rec.reason).replace('_', ' ')}</p>
                  </div>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      )}

      <div className="grid gap-4 lg:grid-cols-2">
        {/* Recent Transactions */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-sm">
              <ShoppingCart className="h-4 w-4 text-green-500" />Recent Transactions
            </CardTitle>
          </CardHeader>
          <CardContent>
            {recent_transactions.length === 0 ? (
              <p className="text-sm text-muted-foreground">No transactions yet</p>
            ) : (
              <div className="space-y-2">
                {(recent_transactions as Record<string, unknown>[]).map((t, i) => (
                  <div key={i} className="flex items-center justify-between text-sm py-1.5 border-b border-border last:border-0">
                    <div>
                      <p className="font-medium">{String(t.product_name)}</p>
                      <p className="text-xs text-muted-foreground">{formatDate(String(t.transaction_date))} · {String(t.channel)}</p>
                    </div>
                    <div className="text-right">
                      <p className="font-bold">{formatCurrency(Number(t.total_amount))}</p>
                      <StatusBadge status={String(t.status)} />
                    </div>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>

        {/* Recent Reviews */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-sm">
              <Star className="h-4 w-4 text-yellow-500" />Reviews
            </CardTitle>
          </CardHeader>
          <CardContent>
            {recent_reviews.length === 0 ? (
              <p className="text-sm text-muted-foreground">No reviews yet</p>
            ) : (
              <div className="space-y-3">
                {(recent_reviews as Record<string, unknown>[]).map((r, i) => (
                  <div key={i} className="text-sm border-b border-border pb-2 last:border-0">
                    <div className="flex items-center justify-between">
                      <p className="font-medium">{String(r.product_name)}</p>
                      <div className="flex items-center gap-2">
                        <span className="text-yellow-500">{'⭐'.repeat(Number(r.rating))}</span>
                        <StatusBadge status={String(r.sentiment_label)} />
                      </div>
                    </div>
                    <p className="text-xs text-muted-foreground mt-1 italic">"{String(r.review_text)?.slice(0, 100)}..."</p>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>
      </div>

      {/* AI Predictions */}
      {predictions.length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-sm">
              <Brain className="h-4 w-4 text-purple-500" />AI Predictions
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid gap-3 md:grid-cols-3">
              {(predictions as Record<string, unknown>[]).map((p, i) => (
                <div key={i} className="rounded-lg border border-border p-3">
                  <p className="text-xs text-muted-foreground capitalize">{String(p.prediction_type)} Prediction</p>
                  <p className="text-xl font-bold mt-1">
                    {p.prediction_type === 'ltv'
                      ? formatCurrency(Number(p.prediction_value))
                      : String(p.prediction_type) === 'churn'
                      ? formatPercent(Number(p.prediction_value) * 100)
                      : Number(p.prediction_value)?.toFixed(3)}
                  </p>
                  <StatusBadge status={String(p.prediction_label)} />
                  <p className="text-xs text-muted-foreground mt-1">Confidence: {formatPercent(Number(p.confidence) * 100)}</p>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  )
}
