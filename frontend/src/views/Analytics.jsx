import { Activity, Boxes, SlidersHorizontal, Truck } from 'lucide-react'

import { endpoints } from '../api'
import { ActivityChart, BarList, ErrorState, KpiCard, LiveStatus, LoadingState, PageHeading } from '../components'
import { formatMoney, formatNumber } from '../format'
import { LIVE_REFRESH_MS, useApi } from '../useApi'

export default function Analytics({ filters }) {
  const { data, loading, error, reload, lastUpdated, refreshing, stale } = useApi(
    endpoints.analytics,
    filters,
    { refreshMs: LIVE_REFRESH_MS },
  )

  if (loading && !data) return <LoadingState label="Loading analytics" />
  if (error) return <ErrorState message={error} onRetry={reload} />

  const kpis = data.kpis

  return (
    <>
      <PageHeading
        eyebrow={`INSIGHTS · AS OF ${data.as_of}`}
        title="Analytics"
        action={
          <LiveStatus
            lastUpdated={lastUpdated}
            onRefresh={reload}
            refreshing={refreshing}
            stale={stale}
          />
        }
      />

      <section className="kpi-grid">
        <KpiCard
          changePp={kpis.on_time_rate.change_pp}
          icon={Activity}
          label="On-time rate"
          note="vs prior window"
          value={`${kpis.on_time_rate.value}%`}
        />
        <KpiCard icon={Truck} label="Avg transit time" value={`${kpis.avg_transit_days}d`} />
        <KpiCard icon={Boxes} label="Avg order value" value={formatMoney(kpis.avg_order_value)} />
        <KpiCard icon={SlidersHorizontal} label="Exceptions" value={formatNumber(kpis.late_orders)} />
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

        <article className="panel">
          <div className="panel-header">
            <div>
              <h2>Mode split</h2>
              <p>Share of orders by shipping mode</p>
            </div>
          </div>
          <BarList items={data.mode_split} labelKey="mode" valueKey="orders" />
        </article>
      </section>

      <section className="dashboard-grid">
        <article className="panel table-panel">
          <div className="panel-header">
            <div>
              <h2>Regional performance</h2>
              <p>Orders, on-time rate and transit time by region</p>
            </div>
          </div>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Region</th>
                  <th>Orders</th>
                  <th>Sales</th>
                  <th>On time</th>
                  <th>Late</th>
                  <th>Transit</th>
                </tr>
              </thead>
              <tbody>
                {data.regions.slice(0, 10).map((region) => (
                  <tr key={region.region}>
                    <td>
                      <strong>{region.region}</strong>
                    </td>
                    <td>{formatNumber(region.orders)}</td>
                    <td>{formatMoney(region.sales)}</td>
                    <td>{region.on_time_rate}%</td>
                    <td>{region.late_rate}%</td>
                    <td>{region.avg_transit_days}d</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </article>

        <article className="panel">
          <div className="panel-header">
            <div>
              <h2>Delivery status</h2>
              <p>Share of orders by delivery outcome</p>
            </div>
          </div>
          <BarList items={data.delivery_status} labelKey="label" valueKey="orders" />
        </article>
      </section>
    </>
  )
}
