import { useEffect, useState } from 'react'
import { Activity, Boxes, PackageSearch, SlidersHorizontal } from 'lucide-react'

import { endpoints } from '../api'
import {
  EmptyRow,
  ErrorState,
  KpiCard,
  LoadingState,
  PageHeading,
  Pagination,
} from '../components'
import { formatMoney, formatNumber, statusClass } from '../format'
import { useApi } from '../useApi'

const PAGE_SIZE = 15

export default function Inventory({ filters, search }) {
  const [page, setPage] = useState(1)
  const [status, setStatus] = useState('')

  useEffect(() => {
    setPage(1)
  }, [search, status, filters])

  const { data, loading, error, reload } = useApi(endpoints.inventory, {
    ...filters,
    search,
    status,
    page,
    page_size: PAGE_SIZE,
  })

  if (loading && !data) return <LoadingState label="Loading inventory" />
  if (error) return <ErrorState message={error} onRetry={reload} />

  const kpis = data.kpis

  return (
    <>
      <PageHeading eyebrow="PRODUCT CATALOG" title="Inventory" />

      <section className="kpi-grid">
        <KpiCard icon={Boxes} label="Tracked SKUs" value={formatNumber(kpis.tracked_skus)} />
        <KpiCard icon={PackageSearch} label="Units sold" value={formatNumber(kpis.units_sold)} />
        <KpiCard icon={SlidersHorizontal} label="Low margin" value={formatNumber(kpis.low)} />
        <KpiCard icon={Activity} label="Critical margin" value={formatNumber(kpis.critical)} />
      </section>

      <section className="panel table-panel" id="inventory">
        <div className="panel-header">
          <div>
            <h2>Stock positions</h2>
            <p>Product rollup with margin health</p>
          </div>
          <div className="table-actions">
            <button
              aria-pressed={status === 'Critical'}
              className={status === 'Critical' ? 'filter-button selected' : 'filter-button'}
              onClick={() => setStatus((current) => (current === 'Critical' ? '' : 'Critical'))}
              title="Filter inventory"
              type="button"
            >
              <SlidersHorizontal size={16} /> {status === 'Critical' ? 'Critical only' : 'Filters'}
            </button>
          </div>
        </div>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>SKU</th>
                <th>Product</th>
                <th>Department</th>
                <th>Hub</th>
                <th>Units sold</th>
                <th>Revenue</th>
                <th>Margin</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {data.items.map((item) => (
                <tr key={item.sku}>
                  <td>
                    <strong>{item.sku}</strong>
                  </td>
                  <td>{item.name}</td>
                  <td>{item.department}</td>
                  <td>{item.hub}</td>
                  <td>{formatNumber(item.units_sold)}</td>
                  <td>{formatMoney(item.revenue)}</td>
                  <td>{item.margin_pct}%</td>
                  <td>
                    <span className={`status ${statusClass(item.status)}`}>{item.status}</span>
                  </td>
                </tr>
              ))}
              {data.items.length === 0 ? (
                <EmptyRow colSpan={8} message="No products match the current search or filter." />
              ) : null}
            </tbody>
          </table>
        </div>
        <Pagination
          onPage={setPage}
          page={data.page}
          pageSize={data.page_size}
          pages={data.pages}
          total={data.total}
        />
      </section>
    </>
  )
}
