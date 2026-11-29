import { useEffect, useState } from 'react'
import { Activity, AlertTriangle, ChevronLeft, ChevronRight, Loader2, RefreshCw } from 'lucide-react'

import { deltaLabel, deltaTone, formatNumber } from './format'

export function PageHeading({ eyebrow, title, action }) {
  return (
    <section className="page-heading">
      <div>
        <p className="eyebrow">{eyebrow}</p>
        <h1>{title}</h1>
      </div>
      {action}
    </section>
  )
}

export function KpiCard({ label, icon: Icon, value, changePct, changePp, invert, note }) {
  const hasChange = changePct !== null && changePct !== undefined
    ? true
    : changePp !== null && changePp !== undefined
  return (
    <article className="kpi-card">
      <div className="kpi-label">
        <span>{label}</span>
        {Icon ? <Icon size={18} /> : null}
      </div>
      <strong>{value}</strong>
      {hasChange ? (
        <div className={`trend ${deltaTone(changePct, changePp, invert)}`}>
          {deltaLabel(changePct, changePp)} {note ? <span>{note}</span> : null}
        </div>
      ) : note ? (
        <div className="trend">
          <span>{note}</span>
        </div>
      ) : null}
    </article>
  )
}

export function LiveStatus({ lastUpdated, refreshing, stale, onRefresh }) {
  const [now, setNow] = useState(() => Date.now())

  useEffect(() => {
    const timer = setInterval(() => setNow(Date.now()), 1000)
    return () => clearInterval(timer)
  }, [])

  const seconds = lastUpdated ? Math.max(0, Math.round((now - lastUpdated) / 1000)) : null
  const label =
    seconds === null ? 'waiting for data' : seconds < 5 ? 'updated just now' : `updated ${seconds}s ago`

  return (
    <div className="live-status">
      <span className={stale ? 'live-dot stale' : 'live-dot'}>
        <i /> {stale ? 'Reconnecting' : 'Live'}
      </span>
      <span className="live-updated">{label}</span>
      {onRefresh ? (
        <button className="text-button" disabled={refreshing} onClick={onRefresh} type="button">
          <RefreshCw className={refreshing ? 'spin' : undefined} size={13} /> Refresh
        </button>
      ) : null}
    </div>
  )
}

export function LoadingState({ label = 'Loading data' }) {
  return (
    <div className="state-panel" role="status">
      <Loader2 className="spin" size={20} />
      <span>{label}…</span>
    </div>
  )
}

export function ErrorState({ message, onRetry }) {
  return (
    <div className="state-panel error" role="alert">
      <AlertTriangle size={20} />
      <div>
        <strong>Could not load this view</strong>
        <span>{message}</span>
      </div>
      {onRetry ? (
        <button className="text-button" onClick={onRetry} type="button">
          Retry
        </button>
      ) : null}
    </div>
  )
}

export function Pagination({ page, pages, total, pageSize, onPage }) {
  if (!total) return null
  const first = (page - 1) * pageSize + 1
  const last = Math.min(page * pageSize, total)
  return (
    <div className="pagination">
      <span>
        {formatNumber(first)}–{formatNumber(last)} of {formatNumber(total)}
      </span>
      <div className="pagination-controls">
        <button
          aria-label="Previous page"
          className="icon-button"
          disabled={page <= 1}
          onClick={() => onPage(page - 1)}
          type="button"
        >
          <ChevronLeft size={16} />
        </button>
        <span>
          Page {formatNumber(page)} of {formatNumber(pages)}
        </span>
        <button
          aria-label="Next page"
          className="icon-button"
          disabled={page >= pages}
          onClick={() => onPage(page + 1)}
          type="button"
        >
          <ChevronRight size={16} />
        </button>
      </div>
    </div>
  )
}

export function ActivityChart({ points, emptyLabel = 'No activity in this window' }) {
  if (!points || points.length === 0) {
    return <div className="chart-empty">{emptyLabel}</div>
  }

  const width = 700
  const height = 180
  const values = points.map((point) => point.orders)
  const max = Math.max(...values, 1)
  const step = points.length > 1 ? width / (points.length - 1) : width
  const coords = points.map((point, index) => [
    index * step,
    height - (point.orders / max) * (height - 24) - 12,
  ])
  const line = coords
    .map(([x, y], index) => `${index === 0 ? 'M' : 'L'}${x.toFixed(1)} ${y.toFixed(1)}`)
    .join(' ')
  const area = `${line} L${width} ${height} L0 ${height} Z`
  const ticks = [max, Math.round((max * 2) / 3), Math.round(max / 3), 0]
  const labelIndexes = [0, Math.floor((points.length - 1) / 2), points.length - 1]

  return (
    <div className="chart" aria-label="Shipment activity trend">
      <div className="chart-y">
        {ticks.map((tick) => (
          <span key={tick}>{formatNumber(tick)}</span>
        ))}
      </div>
      <div className="chart-area">
        <div className="grid-lines">
          <i />
          <i />
          <i />
          <i />
        </div>
        <svg viewBox={`0 0 ${width} ${height}`} preserveAspectRatio="none" aria-hidden="true">
          <defs>
            <linearGradient id="chartFill" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#79a57c" stopOpacity=".28" />
              <stop offset="100%" stopColor="#79a57c" stopOpacity=".02" />
            </linearGradient>
          </defs>
          <path d={area} fill="url(#chartFill)" />
          <path d={line} fill="none" stroke="#55795b" strokeWidth="2.5" vectorEffect="non-scaling-stroke" />
        </svg>
        <div className="chart-x">
          {labelIndexes.map((index) => (
            <span key={index}>{points[index]?.date?.slice(5)}</span>
          ))}
        </div>
      </div>
    </div>
  )
}

export function BarList({ items, labelKey, valueKey, max }) {
  const ceiling = max || Math.max(...items.map((item) => item[valueKey]), 1)
  return (
    <div className="split-grid">
      {items.map((item) => (
        <div className="bar-row" key={item[labelKey]}>
          <span title={item[labelKey]}>{item[labelKey]}</span>
          <div className="bar-track">
            <i style={{ width: `${(item[valueKey] / ceiling) * 100}%` }} />
          </div>
          <span className="bar-value">{formatNumber(item[valueKey])}</span>
        </div>
      ))}
    </div>
  )
}

export function EmptyRow({ colSpan, message }) {
  return (
    <tr>
      <td className="empty-state" colSpan={colSpan}>
        {message}
      </td>
    </tr>
  )
}

export const icons = { Activity }
