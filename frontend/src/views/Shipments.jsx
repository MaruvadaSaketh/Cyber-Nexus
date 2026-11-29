import { useEffect, useState } from 'react'
import { Activity, Boxes, SlidersHorizontal, Truck } from 'lucide-react'

import { endpoints } from '../api'
import {
  EmptyRow,
  ErrorState,
  KpiCard,
  LoadingState,
  PageHeading,
  Pagination,
} from '../components'
import { formatEta, formatMoney, formatNumber, statusClass } from '../format'
import { useApi } from '../useApi'

const PAGE_SIZE = 15

export default function Shipments({ filters, search }) {
  const [page, setPage] = useState(1)
  const [delayedOnly, setDelayedOnly] = useState(false)

  useEffect(() => {
    setPage(1)
  }, [search, delayedOnly, filters])

  const { data, loading, error, reload } = useApi(endpoints.shipments, {
    ...filters,
    search,
    status: delayedOnly ? 'Delayed' : '',
    page,
    page_size: PAGE_SIZE,
    sort: 'order_date',
    order: 'desc',
  })

  if (loading && !data) return <LoadingState label="Loading shipments" />
  if (error) return <ErrorState message={error} onRetry={reload} />

  const kpis = data.kpis

  return (
    <>
      <PageHeading eyebrow="LOGISTICS" title="Shipments" />

      <section className="kpi-grid">
        <KpiCard icon={Truck} label="Matching shipments" value={formatNumber(kpis.matching)} />
        <KpiCard icon={Activity} label="In transit" value={formatNumber(kpis.in_transit)} />
        <KpiCard icon={SlidersHorizontal} label="Delayed" value={formatNumber(kpis.delayed)} />
        <KpiCard icon={Boxes} label="On schedule" value={formatNumber(kpis.on_schedule)} />
      </section>

      <section className="panel table-panel" id="shipments">
        <div className="panel-header">
          <div>
            <h2>All shipments</h2>
            <p>One row per order, newest first</p>
          </div>
          <div className="table-actions">
            <button
              aria-pressed={delayedOnly}
              className={delayedOnly ? 'filter-button selected' : 'filter-button'}
              onClick={() => setDelayedOnly((active) => !active)}
              title="Filter shipments"
              type="button"
            >
              <SlidersHorizontal size={16} /> {delayedOnly ? 'Delayed only' : 'Filters'}
            </button>
          </div>
        </div>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Shipment</th>
                <th>Route</th>
                <th>Mode</th>
                <th>Status</th>
                <th>ETA</th>
                <th>Value</th>
                <th>Progress</th>
              </tr>
            </thead>
            <tbody>
              {data.items.map((shipment) => (
                <tr key={shipment.shipment_id}>
                  <td>
                    <strong>{shipment.shipment_id}</strong>
                  </td>
                  <td>
                    <span className="route">{shipment.origin}</span>
                    <b>→</b>
                    <span>{shipment.destination}</span>
                  </td>
                  <td>{shipment.mode}</td>
                  <td>
                    <span className={`status ${statusClass(shipment.status)}`}>{shipment.status}</span>
                  </td>
                  <td>{formatEta(shipment.eta_days)}</td>
                  <td>{formatMoney(shipment.sales)}</td>
                  <td>
                    <div className="progress">
                      <i style={{ width: `${shipment.progress_pct}%` }} />
                    </div>
                    <span className="progress-value">{shipment.progress_pct}%</span>
                  </td>
                </tr>
              ))}
              {data.items.length === 0 ? (
                <EmptyRow colSpan={7} message="No shipments match the current search or filter." />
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
