// Runtime validation coverage for: dashboard shell, formatters and chart rendering
import React from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'

import App from './App'
import { ActivityChart } from './components'
import { deltaLabel, formatEta, formatMoney, formatNumber, statusClass } from './format'

describe('dashboard shell', () => {
  it('renders every navigation section', () => {
    const markup = renderToStaticMarkup(<App />)

    for (const label of ['Overview', 'Shipments', 'Inventory', 'Suppliers', 'Analytics']) {
      expect(markup).toContain(`>${label}<`)
    }
  })

  it('shows a loading state before the overview data arrives', () => {
    const markup = renderToStaticMarkup(<App />)
    expect(markup).toContain('Loading operations overview')
  })
})

describe('formatters', () => {
  it('formats numbers, money and eta', () => {
    expect(formatNumber(65752)).toBe('65,752')
    expect(formatMoney(8_420_000)).toBe('$8.42M')
    expect(formatMoney(412.5)).toBe('$412.50')
    expect(formatEta(0)).toBe('Due')
    expect(formatEta(3)).toBe('3d')
  })

  it('labels deltas and statuses', () => {
    expect(deltaLabel(8.2, undefined)).toBe('↗ 8.2%')
    expect(deltaLabel(undefined, -0.5)).toBe('↘ 0.5 pp')
    expect(deltaLabel(null, null)).toBe('no prior window')
    expect(statusClass('On schedule')).toBe('on-schedule')
    expect(statusClass('At risk')).toBe('at-risk')
  })
})

describe('activity chart', () => {
  it('draws a path from the series', () => {
    const points = [
      { date: '2018-01-01', orders: 10, sales: 100, late: 2 },
      { date: '2018-01-02', orders: 40, sales: 400, late: 8 },
      { date: '2018-01-03', orders: 25, sales: 250, late: 5 },
    ]
    const markup = renderToStaticMarkup(<ActivityChart points={points} />)

    expect(markup).toContain('<svg')
    expect(markup).toContain('M0.0')
    expect(markup).toContain('01-01')
  })

  it('renders an empty state without points', () => {
    const markup = renderToStaticMarkup(<ActivityChart points={[]} />)
    expect(markup).toContain('No activity in this window')
  })
})
