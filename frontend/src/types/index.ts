export interface DashboardKPIs {
  total_customers: number
  total_revenue: number
  unified_profiles: number
  active_segments: number
  emails_sent: number
  avg_ltv: number
  avg_engagement_score: number
  high_churn_customers: number
  total_transactions: number
  avg_order_value: number
  total_products: number
  data_processed: boolean
}

export interface ChartDataPoint {
  label: string
  value: number
  value2?: number
}

export interface DashboardCharts {
  customer_growth: ChartDataPoint[]
  revenue_trend: ChartDataPoint[]
  segment_distribution: ChartDataPoint[]
  churn_distribution: ChartDataPoint[]
  email_performance: ChartDataPoint[]
  top_categories: ChartDataPoint[]
  channel_distribution: ChartDataPoint[]
}

export interface CustomerProfile {
  id: number
  customer_id: number
  recency_days: number | null
  frequency: number | null
  monetary_value: number | null
  rfm_score: number | null
  rfm_segment: string | null
  total_revenue: number
  average_order_value: number
  lifetime_value: number
  predicted_ltv: number
  purchase_frequency: number
  engagement_score: number
  email_open_rate: number
  email_click_rate: number
  website_sessions: number
  churn_score: number
  churn_risk: string | null
  sentiment_score: number
  sentiment_label: string | null
  preferred_category: string | null
  preferred_channel: string | null
  top_products: number[] | null
  loyalty_tier: string | null
  loyalty_points: number
  first_purchase_date: string | null
  last_purchase_date: string | null
  last_activity_date: string | null
  is_golden: boolean
  processed_at: string | null
}

export interface Customer {
  id: number
  external_id: string
  first_name: string
  last_name: string
  email: string
  phone: string | null
  gender: string | null
  age: number | null
  city: string | null
  state: string | null
  country: string | null
  company: string | null
  job_title: string | null
  industry: string | null
  annual_income: number | null
  source: string | null
  is_active: boolean
  is_duplicate: boolean
  created_at: string
}

export interface CustomerDetail {
  customer: Customer
  profile: CustomerProfile | null
  identities: unknown[]
  recent_transactions: unknown[]
  recent_events: unknown[]
  recent_reviews: unknown[]
  email_engagements: unknown[]
  predictions: unknown[]
  recommendations: unknown[]
}

export interface Segment {
  id: number
  name: string
  description: string | null
  filter_logic: string
  customer_count: number
  is_active: boolean
  last_computed_at: string | null
  created_at: string
  rules: SegmentRule[]
}

export interface SegmentRule {
  id: number
  field: string
  operator: string
  value: string
  value2: string | null
  data_type: string
}

export interface MLModel {
  id: number
  name: string
  model_type: string
  version: string
  algorithm: string | null
  metrics: Record<string, number> | null
  feature_importance: Record<string, number> | null
  is_active: boolean
  is_trained: boolean
  training_samples: number | null
  training_duration_seconds: number | null
  trained_at: string | null
}

export interface ProcessingLog {
  id: number
  operation: string
  stage: string | null
  status: string
  message: string | null
  details: unknown
  records_input: number | null
  records_output: number | null
  records_failed: number
  duration_seconds: number | null
  started_at: string
  completed_at: string | null
}

export interface EmailLog {
  id: number
  customer_id: number
  customer_name: string
  recipient_email: string
  subject: string | null
  template_type: string | null
  status: string
  sent_at: string | null
  created_at: string
}

export interface AnalyticsOverview {
  emails_sent: number
  emails_delivered: number
  emails_failed: number
  emails_opened: number
  emails_clicked: number
  emails_converted: number
  emails_bounced: number
  emails_unsubscribed: number
  revenue_attributed: number
  open_rate: number
  click_rate: number
  conversion_rate: number
  bounce_rate: number
}
