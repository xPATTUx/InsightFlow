# ICIP - Intelligent Customer Intelligence Platform

A full-stack enterprise application inspired by **Salesforce Data Cloud** and **Salesforce Marketing Cloud**.

This is **not** a mockup. Every feature is backed by a complete end-to-end pipeline:

**Customer Data Generation → Data Processing → Identity Resolution → Unified Golden Profiles → Customer Segmentation → ML Predictions → Personalized Email Campaigns → Analytics**

---

## Architecture

### Backend
- **Framework**: FastAPI (Python 3.11)
- **Database**: PostgreSQL
- **ORM**: SQLAlchemy
- **ML/AI**: XGBoost, scikit-learn, Implicit ALS, SHAP
- **Email**: SMTP (supports Mailtrap, SendGrid, etc.)

### Frontend
- **Framework**: React 18 + TypeScript
- **Build Tool**: Vite
- **UI**: Tailwind CSS + ShadCN UI
- **State**: React Query (TanStack Query)
- **Tables**: TanStack Table
- **Charts**: Recharts
- **Routing**: React Router v6

---

## Features

### 1. Executive Dashboard
Real-time KPIs and charts:
- Total customers, revenue, unified profiles, segments, emails
- Customer growth, revenue trends, churn distribution
- Segment distribution, email performance

### 2. Data & Processing
- Generate realistic enterprise data (customers, products, transactions, events, reviews, engagement)
- Run full data processing pipeline:
  - Data cleaning and validation
  - Identity resolution (merge duplicates)
  - Golden profile creation
  - RFM scoring (Recency, Frequency, Monetary)
  - Lifetime Value (LTV) calculation
  - Engagement scoring
- View all raw tables with pagination

### 3. Unified Customer Profiles
- Search and view complete 360° customer view
- Personal info, purchase history, browsing history, reviews, email engagement
- Calculated insights (RFM, LTV, engagement, churn risk, sentiment)
- AI predictions and product recommendations

### 4. Customer Segmentation
- Create dynamic segments with advanced rule builder
- Filters: age, gender, location, revenue, LTV, churn score, engagement, sentiment, category preference, etc.
- AND/OR logic
- Real-time preview
- Segment size calculation

### 5. ML Intelligence
Five production-ready ML models:

1. **Churn Prediction** (XGBoost Classifier with SHAP explanations)
2. **Product Recommendation Engine** (Implicit ALS Collaborative Filtering)
3. **Sentiment Analysis** (TF-IDF + Logistic Regression)
4. **Anomaly Detection** (Isolation Forest)
5. **Customer Lifetime Value Prediction** (XGBoost Regressor)

All models train on live DB data and store predictions back.

### 6. AI Personalized Email Studio
- **3 responsive HTML email templates**:
  1. Product Recommendation
  2. Customer Retention Offer
  3. Loyalty Reward

- **Smart template selection** based on customer behavior:
  - High churn → Retention
  - Gold/Platinum → Loyalty
  - Otherwise → Recommendation

- **Personalization engine**:
  - Customer name
  - Recommended products (from ML engine)
  - Discount codes
  - Loyalty points and tier
  - Preferred categories
  - Dynamic CTAs

- **SMTP delivery** to actual customer emails
- Preview before sending

### 7. Email Analytics
- Overview: sent, delivered, opened, clicked, converted, bounced, unsubscribed
- Open rate, CTR, conversion rate, bounce rate
- Revenue attribution
- Performance by segment
- Performance by template
- Daily trends

---

## Database Schema

20 tables with proper relationships:

- `customers`, `customer_identities`, `customer_profiles`
- `products`
- `transactions`
- `website_events`
- `customer_reviews`
- `email_engagements`, `email_templates`, `email_logs`, `email_analytics`
- `customer_segments`, `segment_rules`, `segment_customers`
- `ml_models`, `ml_predictions`, `recommendations`
- `processing_logs`

---

## Setup & Installation

### Prerequisites
- Python 3.11+
- Node.js 18+
- PostgreSQL 15+
- Docker & Docker Compose (optional)

### Option 1: Docker (Recommended)

```bash
cd icip
docker-compose up --build
```

Access:
- **Frontend**: http://localhost:5173
- **Backend**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs

### Option 2: Local Development

**Backend:**
```bash
cd backend
python -m venv venv
venv\Scripts\activate  # Windows
# source venv/bin/activate  # Linux/Mac
pip install -r requirements.txt

# Set up .env (see root .env file)
# Update DATABASE_URL, SMTP credentials

# Run
uvicorn app.main:app --reload
```

**Frontend:**
```bash
cd frontend
npm install
npm run dev
```

---

## Configuration

Edit `.env` file:

```env
# Database
POSTGRES_USER=icip_user
POSTGRES_PASSWORD=icip_password
POSTGRES_DB=icip_db

# Backend
SECRET_KEY=your-secret-key-here
ENVIRONMENT=development

# SMTP (use Mailtrap for testing)
SMTP_HOST=smtp.mailtrap.io
SMTP_PORT=2525
SMTP_USER=your_mailtrap_username
SMTP_PASSWORD=your_mailtrap_password
SMTP_FROM=noreply@icip.ai

# Frontend
VITE_API_BASE_URL=http://localhost:8000
```

---

## Usage Workflow

1. **Start the application**
2. **Go to "Data & Processing" page**
3. **Click "Generate Dataset"** (generates ~500 customers + all related data)
4. **Click "Run Data Processing"** (cleans, resolves identities, creates golden profiles, calculates RFM/LTV/engagement)
5. **Go to "ML Intelligence"**
6. **Click "Run AI Pipeline"** (trains all 5 models, generates predictions and recommendations)
7. **Go to "Customer Segmentation"**
8. **Create segments** (e.g., "High Value Customers", "At Risk", "New Buyers")
9. **Go to "Email Studio"**
10. **Select a segment → Generate Emails → Send**
11. **Go to "Email Analytics"** to view performance

---

## API Endpoints

### Dashboard
- `GET /api/dashboard/kpis`
- `GET /api/dashboard/charts`

### Data
- `POST /api/data/generate` - Generate synthetic data
- `POST /api/data/process` - Run processing pipeline
- `GET /api/data/stats` - Data statistics
- `GET /api/data/customers` - View customers table
- `GET /api/data/products` - View products table
- `GET /api/data/transactions` - View transactions table
- `GET /api/data/events` - View website events
- `GET /api/data/reviews` - View reviews
- `GET /api/data/logs` - Processing logs

### Customers
- `GET /api/customers` - List customers with search/filters
- `GET /api/customers/{id}` - Full customer detail

### Segmentation
- `GET /api/segments` - List segments
- `POST /api/segments` - Create segment
- `PUT /api/segments/{id}` - Update segment
- `DELETE /api/segments/{id}` - Delete segment
- `POST /api/segments/{id}/compute` - Compute members
- `GET /api/segments/{id}/preview` - Preview segment
- `GET /api/segments/{id}/customers` - Get segment members

### ML
- `GET /api/ml/models` - List all models
- `POST /api/ml/run` - Run ML pipeline
- `GET /api/ml/predictions` - View predictions
- `GET /api/ml/recommendations` - View recommendations
- `GET /api/ml/stats` - ML statistics

### Email Studio
- `GET /api/email/templates` - List templates
- `POST /api/email/generate` - Generate personalized emails
- `POST /api/email/send` - Generate and send emails
- `GET /api/email/preview/{log_id}` - Preview email
- `GET /api/email/logs` - Email logs

### Analytics
- `GET /api/analytics/overview` - Email analytics overview
- `GET /api/analytics/trends` - Daily trends
- `GET /api/analytics/by-segment` - Performance by segment
- `GET /api/analytics/by-template` - Performance by template

---

## Tech Stack Details

### Backend Dependencies
- `fastapi` - Modern web framework
- `sqlalchemy` - ORM
- `psycopg2-binary` - PostgreSQL driver
- `pydantic` - Data validation
- `pandas`, `numpy` - Data processing
- `scikit-learn` - ML models
- `xgboost` - Gradient boosting
- `implicit` - Collaborative filtering
- `shap` - Model explanations
- `faker` - Synthetic data generation

### Frontend Dependencies
- `react` - UI library
- `typescript` - Type safety
- `@tanstack/react-query` - Server state
- `@tanstack/react-table` - Data tables
- `react-router-dom` - Routing
- `recharts` - Charts
- `tailwindcss` - Styling
- `shadcn/ui` - Component library
- `lucide-react` - Icons
- `axios` - HTTP client

---

## Extensibility

This application is designed to be **extended with real Salesforce APIs** in the future:

- Replace synthetic data generation with **Salesforce Data Cloud Ingestion API**
- Replace rule-based segmentation with **Salesforce CDP Segmentation API**
- Replace SMTP with **Salesforce Marketing Cloud Email Studio API**
- Connect to **Salesforce Einstein AI** for predictions

The architecture is modular and follows enterprise patterns to make this transition seamless.

---

## License

MIT

---

## Author

Built as a demonstration of enterprise full-stack development skills.
