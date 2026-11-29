import { Activity, Boxes, Truck, Users, Zap } from 'lucide-react'

import { endpoints } from '../api'
import { ActivityChart, ErrorState, KpiCard, LiveStatus, LoadingState, PageHeading, EmptyRow } from '../components'
import { formatEta, formatMoney, formatNumber, statusClass } from '../format'
import { LIVE_REFRESH_MS, useApi } from '../useApi'
import StrategyAdvisor from './StrategyAdvisor'

export default function Overview({ filters, onOpenShipments, onRunAnalysis }) {
  const { data, loading, error, reload, lastUpdated, refreshing, stale } = useApi(
    endpoints.overview,
    filters,
    { refreshMs: LIVE_REFRESH_MS },
  )

  if (loading && !data) return <LoadingState label="Loading operations overview" />
  if (error) return <ErrorState message={error} onRetry={reload} />

  const kpis = data.kpis
  const recent = data.recent_shipments

  return (
    <>
      <PageHeading
        eyebrow={`AS OF ${data.as_of}`}
        title="Operations overview"
        action={
          <div className="heading-actions">
            <LiveStatus
              lastUpdated={lastUpdated}
              onRefresh={reload}
              refreshing={refreshing}
              stale={stale}
            />
            <button className="primary-button" onClick={onRunAnalysis} type="button">
              <Zap size={17} /> Run analysis
            </button>
          </div>
        }
      />

      <section className="kpi-grid">
        <KpiCard
          changePct={kpis.active_shipments.change_pct}
          icon={Truck}
          label="Active shipments"
          note={`last ${kpis.window_days}d`}
          value={formatNumber(kpis.active_shipments.value)}
        />
        <KpiCard
          changePp={kpis.on_time_rate.change_pp}
          icon={Activity}
          label="On-time delivery"
          note="vs prior window"
          value={`${kpis.on_time_rate.value}%`}
        />
        <KpiCard
          changePct={kpis.order_value.change_pct}
          icon={Boxes}
          label="Order value"
          note={`last ${kpis.window_days}d`}
          value={formatMoney(kpis.order_value.value)}
        />
        <KpiCard
          changePct={kpis.late_risk_orders.change_pct}
          icon={Users}
          invert
          label="Late-risk orders"
          note="flagged by dataset"
          value={formatNumber(kpis.late_risk_orders.value)}
        />
      </section>

      <section className="dashboard-grid">
        <article className="panel shipment-panel">
          <div className="panel-header">
            <div>
              <h2>Shipment activity</h2>
              <p>Orders per day over the last {kpis.window_days} days</p>
            </div>
          </div>
          <ActivityChart points={data.activity.points} />
        </article>

        <StrategyAdvisor />
      </section>

      <section className="panel table-panel" id="shipments">
        <div className="panel-header">
          <div>
            <h2>Recent shipments</h2>
            <p>Latest orders with live progress</p>
          </div>
          <div className="table-actions">
            <button className="text-button" onClick={onOpenShipments} type="button">
              View all <span>→</span>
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
                <th>Progress</th>
              </tr>
            </thead>
            <tbody>
              {recent.map((shipment) => (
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
                  <td>
                    <div className="progress">
                      <i style={{ width: `${shipment.progress_pct}%` }} />
                    </div>
                    <span className="progress-value">{shipment.progress_pct}%</span>
                  </td>
                </tr>
              ))}
              {recent.length === 0 ? <EmptyRow colSpan={6} message="No shipments in this window." /> : null}
            </tbody>
          </table>
        </div>
      </section>
    </>
  )
}
