export function formatNumber(value) {
  if (value === null || value === undefined) return '—'
  return Number(value).toLocaleString('en-US')
}

export function formatMoney(value) {
  if (value === null || value === undefined) return '—'
  const amount = Number(value)
  if (Math.abs(amount) >= 1_000_000) return `$${(amount / 1_000_000).toFixed(2)}M`
  if (Math.abs(amount) >= 1_000) return `$${(amount / 1_000).toFixed(1)}K`
  return `$${amount.toFixed(2)}`
}

export function formatPercent(value) {
  if (value === null || value === undefined) return '—'
  return `${Number(value).toFixed(1)}%`
}

export function formatDate(value) {
  if (!value) return '—'
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return value
  return date.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' })
}

export function formatEta(days) {
  if (days === null || days === undefined) return '—'
  if (days <= 0) return 'Due'
  return `${days}d`
}

export function deltaLabel(changePct, changePp) {
  if (changePp !== null && changePp !== undefined) {
    const arrow = changePp >= 0 ? '↗' : '↘'
    return `${arrow} ${Math.abs(changePp).toFixed(1)} pp`
  }
  if (changePct === null || changePct === undefined) return 'no prior window'
  const arrow = changePct >= 0 ? '↗' : '↘'
  return `${arrow} ${Math.abs(changePct).toFixed(1)}%`
}

export function deltaTone(changePct, changePp, invert = false) {
  const value = changePp ?? changePct
  if (value === null || value === undefined) return ''
  const positive = invert ? value < 0 : value >= 0
  return positive ? 'positive' : 'negative'
}

export function statusClass(status) {
  return String(status || '')
    .toLowerCase()
    .replaceAll(' ', '-')
}
