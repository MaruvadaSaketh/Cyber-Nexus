import { Activity, Boxes, SlidersHorizontal, Users } from 'lucide-react'

import { endpoints } from '../api'
import { EmptyRow, ErrorState, KpiCard, LoadingState, PageHeading } from '../components'
import { formatMoney, formatNumber, statusClass } from '../format'
import { useApi } from '../useApi'

export default function Suppliers({ filters, search }) {
  const { data, loading, error, reload } = useApi(endpoints.suppliers, { ...filters, search })

  if (loading && !data) return <LoadingState label="Loading suppliers" />
  if (error) return <ErrorState message={error} onRetry={reload} />

  const kpis = data.kpis

  return (
    <>
      <PageHeading eyebrow="SUPPLY NETWORK" title="Suppliers" />

      <section className="kpi-grid">
        <KpiCard icon={Users} label="Supplier groups" value={formatNumber(kpis.suppliers)} />
        <KpiCard icon={Activity} label="Avg reliability" value={`${kpis.avg_reliability}%`} />
        <KpiCard icon={Boxes} label="Preferred" value={formatNumber(kpis.preferred)} />
        <KpiCard icon={SlidersHorizontal} label="At risk" value={formatNumber(kpis.at_risk)} />
      </section>

      <section className="panel table-panel" id="suppliers">
        <div className="panel-header">
          <div>
            <h2>Supplier scorecard</h2>
            <p>Department rollup: reliability, lead time and open orders</p>
          </div>
        </div>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Supplier</th>
                <th>Top market</th>
                <th>Reliability</th>
                <th>Lead time</th>
                <th>Open orders</th>
                <th>Sales</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {data.items.map((supplier) => (
                <tr key={supplier.supplier}>
                  <td>
                    <strong>{supplier.supplier}</strong>
                  </td>
                  <td>{supplier.region}</td>
                  <td>
                    <div className="progress">
                      <i style={{ width: `${supplier.reliability}%` }} />
                    </div>
                    <span className="progress-value">{supplier.reliability}%</span>
                  </td>
                  <td>{supplier.lead_time_days}d</td>
                  <td>{formatNumber(supplier.open_orders)}</td>
                  <td>{formatMoney(supplier.sales)}</td>
                  <td>
                    <span className={`status ${statusClass(supplier.status)}`}>{supplier.status}</span>
                  </td>
                </tr>
              ))}
              {data.items.length === 0 ? (
                <EmptyRow colSpan={7} message="No suppliers match the current search or filter." />
              ) : null}
            </tbody>
          </table>
        </div>
      </section>
    </>
  )
}
