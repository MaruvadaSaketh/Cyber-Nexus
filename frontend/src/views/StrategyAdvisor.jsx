import { useState } from 'react'
import { Check, Zap } from 'lucide-react'

import {
  evaluateShipmentStrategy,
  recordRecommendationAccepted,
} from '../services/flagsmithService'

const INITIAL_FORM = {
  shipment_id: 'SHIP-77202',
  supplier_reliability: 0.55,
  inventory: 100,
  demand: 250,
}

const STATUS_MESSAGES = {
  active: '',
  disabled: 'The ai_decision_strategy feature is disabled in this environment.',
  no_value: 'The feature is enabled, but no strategy value was returned.',
  not_enrolled:
    'A strategy value was returned, but this shipment is not enrolled in the running ' +
    'experiment, so no exposure was recorded and no acceptance can be attributed.',
  missing:
    'The Flagsmith SDK does not return ai_decision_strategy for this environment. ' +
    'The feature is enabled in the environment document, but this environment uses v2 ' +
    'feature versioning, which the SDK flags endpoint does not serve.',
  unconfigured: 'Flagsmith is not configured; using the rule-based fallback.',
}

export default function StrategyAdvisor() {
  const [form, setForm] = useState(INITIAL_FORM)
  const [strategyResult, setStrategyResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [accepting, setAccepting] = useState(false)
  const [accepted, setAccepted] = useState(false)

  const handleEvaluateStrategy = async () => {
    setLoading(true)
    setError('')
    setStrategyResult(null)
    setAccepted(false)

    try {
      const data = await evaluateShipmentStrategy({
        shipment_id: form.shipment_id,
        supplier_reliability: form.supplier_reliability,
        inventory: form.inventory,
        demand: form.demand,
      })

      setStrategyResult(data)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  const handleAccept = async () => {
    setAccepting(true)
    setError('')

    try {
      await recordRecommendationAccepted({
        shipment_id: form.shipment_id,
        strategy: strategyResult?.selected_strategy,
      })
      setAccepted(true)
    } catch (err) {
      setError(err.message)
    } finally {
      setAccepting(false)
    }
  }

  const status = strategyResult?.status ?? 'active'
  const warning = strategyResult
    ? strategyResult.warning || STATUS_MESSAGES[status] || ''
    : ''

  return (
    <article className="panel strategy-panel" id="strategy-panel">
      <div className="panel-header">
        <div>
          <h2>Strategy advisor</h2>
          <p>Evaluate a shipment decision using Flagsmith</p>
        </div>
        <span className="live-dot">
          <i /> Live
        </span>
      </div>

      <form
        onSubmit={(event) => {
          event.preventDefault()
          handleEvaluateStrategy()
        }}
      >
        <label>
          Shipment ID
          <input
            onChange={(event) => setForm({ ...form, shipment_id: event.target.value })}
            value={form.shipment_id}
          />
        </label>

        <div className="form-row">
          <label>
            Reliability
            <input
              max="1"
              min="0"
              onChange={(event) =>
                setForm({ ...form, supplier_reliability: Number(event.target.value) })
              }
              step="0.01"
              type="number"
              value={form.supplier_reliability}
            />
          </label>
          <label>
            Inventory
            <input
              min="0"
              onChange={(event) => setForm({ ...form, inventory: Number(event.target.value) })}
              type="number"
              value={form.inventory}
            />
          </label>
        </div>

        <label>
          Demand
          <input
            min="0"
            onChange={(event) => setForm({ ...form, demand: Number(event.target.value) })}
            type="number"
            value={form.demand}
          />
        </label>

        <button className="evaluate-button" disabled={loading} type="submit">
          <Zap size={16} /> {loading ? 'Evaluating…' : 'Evaluate strategy'}
        </button>
      </form>

      {error ? <p className="result error">{error}</p> : null}

      {strategyResult ? (
        <div className="result">
          <div className="result-icon">
            <Zap size={18} />
          </div>
          <div>
            <span>Flagsmith Strategy Result</span>
            <strong>{strategyResult.selected_strategy}</strong>
            <dl className="result-meta">
              <div>
                <dt>Feature</dt>
                <dd>{strategyResult.feature}</dd>
              </div>
              <div>
                <dt>Status</dt>
                <dd>{strategyResult.status}</dd>
              </div>
              <div>
                <dt>Flag value</dt>
                <dd>{strategyResult.value ?? 'none'}</dd>
              </div>
              <div>
                <dt>Source</dt>
                <dd>{strategyResult.source}</dd>
              </div>
              <div>
                <dt>Exposure</dt>
                <dd>{strategyResult.exposure_recorded ? 'recorded' : 'not recorded'}</dd>
              </div>
            </dl>
            {strategyResult.exposure_recorded ? (
              <button
                className="accept-button"
                disabled={accepting || accepted}
                onClick={handleAccept}
                type="button"
              >
                <Check size={14} />{' '}
                {accepted
                  ? 'Recommendation accepted'
                  : accepting
                    ? 'Recording…'
                    : 'Accept recommendation'}
              </button>
            ) : null}
          </div>
        </div>
      ) : null}

      {warning ? (
        <p className="result warning" role="status">
          {warning}{' '}
          <a href="https://app.flagsmith.com/" rel="noreferrer" target="_blank">
            Open Flagsmith
          </a>
        </p>
      ) : null}
    </article>
  )
}
