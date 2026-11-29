import { useState } from 'react'
import {
  Activity,
  Boxes,
  LayoutDashboard,
  PackageSearch,
  Search,
  SlidersHorizontal,
  Truck,
  Users,
} from 'lucide-react'

import { endpoints } from './api'
import { useApi } from './useApi'
import Analytics from './views/Analytics'
import Inventory from './views/Inventory'
import Overview from './views/Overview'
import Shipments from './views/Shipments'
import Suppliers from './views/Suppliers'

const navItems = [
  { label: 'Overview', icon: LayoutDashboard },
  { label: 'Shipments', icon: Truck },
  { label: 'Inventory', icon: Boxes },
  { label: 'Suppliers', icon: Users },
  { label: 'Analytics', icon: Activity },
]

const EMPTY_FILTERS = { market: '', region: '', mode: '', segment: '', days: 30 }

const WINDOWS = [
  { label: 'Last 30 days', value: 30 },
  { label: 'Last 90 days', value: 90 },
  { label: 'Last 180 days', value: 180 },
  { label: 'Last 365 days', value: 365 },
]

export default function App() {
  const [activeNav, setActiveNav] = useState('Overview')
  const [search, setSearch] = useState('')
  const [filters, setFilters] = useState(EMPTY_FILTERS)
  const [filtersOpen, setFiltersOpen] = useState(false)

  const meta = useApi(endpoints.meta, {})
  const options = meta.data?.filters

  function navigateTo(label) {
    setActiveNav(label)
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  function updateFilter(field, value) {
    setFilters((current) => ({ ...current, [field]: value }))
  }

  const activeFilterCount = ['market', 'region', 'mode', 'segment'].filter(
    (field) => filters[field],
  ).length

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark">
            <PackageSearch size={21} />
          </div>
          <div>
            <strong>SupplyChain</strong>
            <span>IQ</span>
          </div>
        </div>

        <nav className="navigation" aria-label="Primary navigation">
          {navItems.map(({ label, icon: Icon }) => (
            <button
              aria-current={activeNav === label ? 'page' : undefined}
              aria-label={label}
              className={activeNav === label ? 'nav-item active' : 'nav-item'}
              key={label}
              onClick={() => navigateTo(label)}
              title={label}
              type="button"
            >
              <Icon size={18} />
              <span>{label}</span>
            </button>
          ))}
        </nav>
      </aside>

      <main className="main">
        <header className="topbar">
          <div className="search">
            <Search size={18} />
            <input
              aria-label="Search"
              onChange={(event) => setSearch(event.target.value)}
              placeholder="Search shipments, products, suppliers…"
              value={search}
            />
            <kbd>⌘ K</kbd>
          </div>
          <button
            aria-expanded={filtersOpen}
            className={activeFilterCount ? 'filter-button selected' : 'filter-button'}
            onClick={() => setFiltersOpen((open) => !open)}
            type="button"
          >
            <SlidersHorizontal size={16} /> Filters
            {activeFilterCount ? <b className="filter-count">{activeFilterCount}</b> : null}
          </button>
        </header>

        {filtersOpen ? (
          <div className="filter-bar">
            <label>
              Market
              <select onChange={(event) => updateFilter('market', event.target.value)} value={filters.market}>
                <option value="">All markets</option>
                {(options?.markets || []).map((market) => (
                  <option key={market} value={market}>
                    {market}
                  </option>
                ))}
              </select>
            </label>
            <label>
              Region
              <select onChange={(event) => updateFilter('region', event.target.value)} value={filters.region}>
                <option value="">All regions</option>
                {(options?.regions || []).map((region) => (
                  <option key={region} value={region}>
                    {region}
                  </option>
                ))}
              </select>
            </label>
            <label>
              Shipping mode
              <select onChange={(event) => updateFilter('mode', event.target.value)} value={filters.mode}>
                <option value="">All modes</option>
                {(options?.shipping_modes || []).map((mode) => (
                  <option key={mode} value={mode}>
                    {mode}
                  </option>
                ))}
              </select>
            </label>
            <label>
              Segment
              <select onChange={(event) => updateFilter('segment', event.target.value)} value={filters.segment}>
                <option value="">All segments</option>
                {(options?.segments || []).map((segment) => (
                  <option key={segment} value={segment}>
                    {segment}
                  </option>
                ))}
              </select>
            </label>
            <label>
              Window
              <select
                onChange={(event) => updateFilter('days', Number(event.target.value))}
                value={filters.days}
              >
                {WINDOWS.map((window) => (
                  <option key={window.value} value={window.value}>
                    {window.label}
                  </option>
                ))}
              </select>
            </label>
            <button className="text-button" onClick={() => setFilters(EMPTY_FILTERS)} type="button">
              Reset
            </button>
          </div>
        ) : null}

        <div className="content" id="dashboard-overview">
          {activeNav === 'Overview' ? (
            <Overview
              filters={filters}
              onOpenShipments={() => navigateTo('Shipments')}
              onRunAnalysis={() =>
                document.querySelector('#strategy-panel')?.scrollIntoView({ behavior: 'smooth' })
              }
            />
          ) : null}
          {activeNav === 'Shipments' ? <Shipments filters={filters} search={search} /> : null}
          {activeNav === 'Inventory' ? <Inventory filters={filters} search={search} /> : null}
          {activeNav === 'Suppliers' ? <Suppliers filters={filters} search={search} /> : null}
          {activeNav === 'Analytics' ? <Analytics filters={filters} /> : null}
        </div>
      </main>
    </div>
  )
}
