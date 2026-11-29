const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || ''

export async function evaluateShipmentStrategy(shipment) {
  const response = await fetch(`${API_BASE_URL}/api/flags/strategy`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      shipment_id: shipment.shipment_id,
      supplier_reliability: Number(shipment.supplier_reliability),
      inventory: Number(shipment.inventory),
      demand: Number(shipment.demand),
    }),
  })

  if (!response.ok) {
    throw new Error(`Strategy evaluation failed: ${response.status}`)
  }

  return response.json()
}

export async function recordRecommendationAccepted(shipment) {
  const response = await fetch(`${API_BASE_URL}/api/flags/conversion`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      shipment_id: shipment.shipment_id,
      event: 'recommendation_accepted',
      strategy: shipment.strategy,
    }),
  })

  if (!response.ok) {
    throw new Error(`Conversion tracking failed: ${response.status}`)
  }

  return response.json()
}
