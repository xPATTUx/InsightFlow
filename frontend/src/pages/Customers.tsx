import React, { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { useNavigate } from 'react-router-dom'
import { customersApi } from '@/api'
import { DataTable } from '@/components/shared/DataTable'
import { StatusBadge } from '@/components/shared/StatusBadge'
import { Input } from '@/components/ui/input'
import { Select } from '@/components/ui/select'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { formatCurrency } from '@/lib/utils'
import { Search, Users } from 'lucide-react'

export default function Customers() {
  const navigate = useNavigate()
  const [page, setPage] = useState(1)
  const [search, setSearch] = useState('')
  const [debouncedSearch, setDebouncedSearch] = useState('')
  const [churnRisk, setChurnRisk] = useState('')

  const handleSearch = (val: string) => {
    setSearch(val)
    clearTimeout((window as unknown as Record<string, unknown>)._searchTimeout as ReturnType<typeof setTimeout>)
    ;(window as unknown as Record<string, unknown>)._searchTimeout = setTimeout(() => {
      setDebouncedSearch(val)
      setPage(1)
    }, 400)
  }

  const { data, isLoading } = useQuery({
    queryKey: ['customers', page, debouncedSearch, churnRisk],
    queryFn: () => customersApi.list({
      page,
      page_size: 50,
      search: debouncedSearch || undefined,
      churn_risk: churnRisk || undefined,
    }),
  })

  const columns = [
    { key: 'external_id', header: 'Customer ID' },
    { key: 'first_name', header: 'First Name' },
    { key: 'last_name', header: 'Last Name' },
    { key: 'email', header: 'Email' },
    { key: 'city', header: 'City' },
    { key: 'country', header: 'Country' },
    { key: 'industry', header: 'Industry' },
    { key: 'source', header: 'Source' },
    {
      key: 'is_active', header: 'Status',
      cell: (r: Record<string, unknown>) => <StatusBadge status={r.is_active ? 'completed' : 'failed'} />,
    },
  ]

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Customer Profiles</h1>
        <p className="text-muted-foreground mt-1">Search and explore unified customer profiles</p>
      </div>

      <Card>
        <CardHeader>
          <div className="flex flex-wrap items-center gap-3">
            <div className="relative flex-1 min-w-[200px]">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
              <Input
                placeholder="Search name, email, company..."
                value={search}
                onChange={e => handleSearch(e.target.value)}
                className="pl-9"
              />
            </div>
            <Select
              value={churnRisk}
              onChange={e => { setChurnRisk(e.target.value); setPage(1) }}
              className="w-44"
            >
              <option value="">All Churn Risk</option>
              <option value="low">Low Risk</option>
              <option value="medium">Medium Risk</option>
              <option value="high">High Risk</option>
            </Select>
            <div className="flex items-center gap-2 text-sm text-muted-foreground">
              <Users className="h-4 w-4" />
              <span>{(data?.total ?? 0).toLocaleString()} customers</span>
            </div>
          </div>
        </CardHeader>
        <CardContent>
          <DataTable
            columns={columns}
            data={(data?.items ?? []) as Record<string, unknown>[]}
            total={data?.total ?? 0}
            page={page}
            pageSize={50}
            onPageChange={setPage}
            loading={isLoading}
            onRowClick={(row) => navigate(`/customers/${row.id}`)}
            emptyMessage="No customers found. Generate data first."
          />
        </CardContent>
      </Card>
    </div>
  )
}
