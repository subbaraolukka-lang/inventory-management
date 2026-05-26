<template>
  <div class="restocking">
    <div class="page-header">
      <h2>Restocking</h2> <!-- TODO i18n -->
      <p>Plan and submit restocking orders against your demand forecast. Adjust the budget slider to see which items fit.</p> <!-- TODO i18n -->
    </div>

    <div v-if="successMessage" class="success-banner">
      <span>{{ successMessage }}</span>
      <div class="success-banner-actions">
        <router-link to="/orders" class="success-link">View in Orders &rarr;</router-link> <!-- TODO i18n -->
        <button class="success-dismiss" @click="successMessage = ''">&#x2715;</button>
      </div>
    </div>

    <div v-if="loading" class="loading">Loading...</div> <!-- TODO i18n -->
    <div v-else-if="error" class="error">{{ error }}</div>
    <div v-else>

      <!-- Budget card -->
      <div class="card">
        <div class="card-header">
          <h3 class="card-title">Budget</h3> <!-- TODO i18n -->
          <strong class="budget-amount">{{ currencySymbol }}{{ fmt(budget) }}</strong>
        </div>

        <input
          type="range"
          min="0"
          max="500000"
          step="1000"
          v-model.number="budget"
          class="budget-slider"
        />

        <div class="budget-stats">
          <div class="budget-stat-block">
            <span class="stat-label">Items Included</span> <!-- TODO i18n -->
            <span class="stat-value">{{ selectedItems.length }} of {{ rankedItems.length }}</span>
          </div>
          <div class="budget-stat-block">
            <span class="stat-label">Total Cost</span> <!-- TODO i18n -->
            <span class="stat-value">{{ currencySymbol }}{{ fmt(totalCost) }}</span>
          </div>
          <div class="budget-stat-block">
            <span class="stat-label">Remaining</span> <!-- TODO i18n -->
            <span class="stat-value">{{ currencySymbol }}{{ fmt(remainingBudget) }}</span>
          </div>
        </div>

        <div class="action-bar">
          <div class="action-hint">
            <span v-if="rankedItems.length === 0" class="hint">
              No items currently need restocking based on demand forecasts. <!-- TODO i18n -->
            </span>
            <span v-else-if="selectedItems.length === 0" class="hint">
              Increase budget to fit at least one item (cheapest: {{ currencySymbol }}{{ fmt(cheapestLineTotal) }}) <!-- TODO i18n -->
            </span>
          </div>
          <button
            class="btn-primary"
            :disabled="selectedItems.length === 0 || submitting"
            @click="openConfirm"
          >
            Place Restock Order <!-- TODO i18n -->
          </button>
        </div>
      </div>

      <!-- Recommendations card -->
      <div class="card">
        <div class="card-header">
          <div>
            <h3 class="card-title">Restocking Recommendations</h3> <!-- TODO i18n -->
            <p class="card-subtitle">Items ranked by trend urgency, then by total cost</p> <!-- TODO i18n -->
          </div>
        </div>

        <div v-if="rankedItems.length === 0" class="empty-state">
          No items currently need restocking based on demand forecasts. <!-- TODO i18n -->
        </div>
        <div v-else class="table-container">
          <table>
            <thead>
              <tr>
                <th>Status</th> <!-- TODO i18n -->
                <th>SKU</th> <!-- TODO i18n -->
                <th>Item Name</th> <!-- TODO i18n -->
                <th>Trend</th> <!-- TODO i18n -->
                <th>Forecast Gap</th> <!-- TODO i18n -->
                <th>Unit Cost</th> <!-- TODO i18n -->
                <th>Qty</th> <!-- TODO i18n -->
                <th>Line Total</th> <!-- TODO i18n -->
              </tr>
            </thead>
            <tbody>
              <tr
                v-for="item in allocatedItems"
                :key="item.sku"
                :class="{ 'row-included': item.included, 'row-excluded': !item.included }"
              >
                <td>
                  <span :class="['status-icon', item.included ? 'status-included' : 'status-excluded']">
                    {{ item.included ? '✓' : '✗' }}
                  </span>
                </td>
                <td><strong>{{ item.sku }}</strong></td>
                <td>{{ item.name }}</td>
                <td>
                  <span :class="['badge', item.trend]">{{ item.trend }}</span> <!-- TODO i18n -->
                </td>
                <td>{{ item.gap }}</td>
                <td>{{ currencySymbol }}{{ fmt(item.unit_cost) }}</td>
                <td>{{ item.recommended_qty }}</td>
                <td><strong>{{ currencySymbol }}{{ fmt(item.line_total) }}</strong></td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>

    <!-- Confirmation modal -->
    <Teleport to="body">
      <Transition name="modal">
        <div
          v-if="showConfirm && selectedItems.length > 0"
          class="modal-overlay"
          @click="cancelConfirm"
        >
          <div class="modal-container" @click.stop>
            <div class="modal-header">
              <h3 class="modal-title">Confirm Restock Order</h3> <!-- TODO i18n -->
              <button class="close-button" @click="cancelConfirm" :disabled="submitting">
                <svg width="20" height="20" viewBox="0 0 20 20" fill="none">
                  <path d="M15 5L5 15M5 5L15 15" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
                </svg>
              </button>
            </div>

            <div class="modal-body">
              <div class="modal-summary-grid">
                <div class="modal-summary-cell">
                  <span class="modal-summary-label">Items</span> <!-- TODO i18n -->
                  <span class="modal-summary-value">{{ selectedItems.length }}</span>
                </div>
                <div class="modal-summary-cell">
                  <span class="modal-summary-label">Total Cost</span> <!-- TODO i18n -->
                  <span class="modal-summary-value">{{ currencySymbol }}{{ fmt(totalCost) }}</span>
                </div>
                <div class="modal-summary-cell">
                  <span class="modal-summary-label">Expected Delivery</span> <!-- TODO i18n -->
                  <span class="modal-summary-value">{{ expectedDeliveryDate }}</span>
                </div>
                <div class="modal-summary-cell">
                  <span class="modal-summary-label">Lead Time</span> <!-- TODO i18n -->
                  <span class="lead-time-pill">14 days</span> <!-- TODO i18n -->
                </div>
              </div>

              <div class="modal-items-list">
                <ul>
                  <li v-for="item in selectedItems" :key="item.sku" class="modal-item-row">
                    <span class="modal-item-sku">{{ item.sku }}</span>
                    <span class="modal-item-name">{{ item.name }}</span>
                    <span class="modal-item-qty">x{{ item.recommended_qty }}</span>
                    <span class="modal-item-total">{{ currencySymbol }}{{ fmt(item.line_total) }}</span>
                  </li>
                </ul>
              </div>

              <div v-if="submitError" class="submit-error">{{ submitError }}</div>
            </div>

            <div class="modal-footer">
              <button class="btn-secondary" @click="cancelConfirm" :disabled="submitting">
                Cancel <!-- TODO i18n -->
              </button>
              <button class="btn-primary" @click="placeOrder" :disabled="submitting">
                {{ submitting ? 'Submitting...' : 'Confirm & Submit' }} <!-- TODO i18n -->
              </button>
            </div>
          </div>
        </div>
      </Transition>
    </Teleport>
  </div>
</template>

<script>
import { ref, computed, onMounted, watch } from 'vue'
import { api } from '../api'
import { useFilters } from '../composables/useFilters'
import { useI18n } from '../composables/useI18n'

export default {
  name: 'Restocking',
  setup() {
    const { t, currentCurrency } = useI18n()
    const currencySymbol = computed(() => currentCurrency.value === 'JPY' ? '¥' : '$')

    const loading = ref(true)
    const error = ref(null)
    const allForecasts = ref([])
    const inventoryItems = ref([])
    const budget = ref(50000)
    const showConfirm = ref(false)
    const submitting = ref(false)
    const submitError = ref(null)
    const successMessage = ref('')
    const createdOrderNumber = ref('')

    const { selectedLocation, selectedCategory, getCurrentFilters } = useFilters()

    const loadData = async () => {
      try {
        loading.value = true
        error.value = null
        const filters = getCurrentFilters()
        const [forecastsData, inventoryData] = await Promise.all([
          api.getDemandForecasts(),
          api.getInventory({ warehouse: filters.warehouse, category: filters.category })
        ])
        allForecasts.value = forecastsData
        inventoryItems.value = inventoryData
      } catch (err) {
        error.value = 'Failed to load restocking data: ' + err.message
      } finally {
        loading.value = false
      }
    }

    watch([selectedLocation, selectedCategory], loadData)
    onMounted(loadData)

    // O(1) inventory lookup. Why: candidate list rebuilds on every filter/budget
    // change; nested .find on every forecast would be O(N*M).
    const skuToInventory = computed(() => {
      const m = new Map()
      for (const inv of inventoryItems.value) m.set(inv.sku, inv)
      return m
    })

    const candidateItems = computed(() => {
      return allForecasts.value
        .map(f => {
          const inv = skuToInventory.value.get(f.item_sku)
          if (!inv) return null
          const gap = Math.max(f.forecasted_demand - f.current_demand, 0)
          if (gap <= 0) return null
          return {
            sku: f.item_sku,
            name: f.item_name,
            trend: f.trend,
            gap,
            unit_cost: inv.unit_cost,
            recommended_qty: gap,
            line_total: gap * inv.unit_cost,
          }
        })
        .filter(Boolean)
    })

    // Trend-weighted ranking: increasing items take budget priority over stable
    // over decreasing; within a bucket, biggest spend first.
    const TREND_WEIGHT = { increasing: 0, stable: 1, decreasing: 2 }
    const rankedItems = computed(() =>
      [...candidateItems.value].sort((a, b) => {
        const tw = TREND_WEIGHT[a.trend] - TREND_WEIGHT[b.trend]
        return tw !== 0 ? tw : b.line_total - a.line_total
      })
    )

    // Greedy budget allocation. We never partially fund a SKU because partial
    // orders don't make physical sense for restocking units.
    const allocatedItems = computed(() => {
      let remaining = budget.value
      return rankedItems.value.map(item => {
        const included = item.line_total <= remaining
        if (included) remaining -= item.line_total
        return { ...item, included }
      })
    })

    const selectedItems = computed(() => allocatedItems.value.filter(i => i.included))
    const totalCost = computed(() => selectedItems.value.reduce((s, i) => s + i.line_total, 0))
    const remainingBudget = computed(() => budget.value - totalCost.value)
    const cheapestLineTotal = computed(() => {
      if (rankedItems.value.length === 0) return 0
      return Math.min(...rankedItems.value.map(i => i.line_total))
    })

    const expectedDeliveryDate = computed(() => {
      const d = new Date()
      d.setDate(d.getDate() + 14)
      return d.toLocaleDateString('en-US', { year: 'numeric', month: 'short', day: 'numeric' })
    })

    const fmt = (n) => Number(n).toLocaleString('en-US', { maximumFractionDigits: 2 })

    const openConfirm = () => {
      submitError.value = null
      showConfirm.value = true
    }
    const cancelConfirm = () => { showConfirm.value = false }

    const placeOrder = async () => {
      submitting.value = true
      submitError.value = null
      try {
        const payload = {
          customer: 'Internal — Restocking',
          items: selectedItems.value.map(i => ({
            sku: i.sku, name: i.name,
            quantity: i.recommended_qty, unit_price: i.unit_cost,
          })),
          status: 'Processing',
          warehouse: null,
          category: null,
          order_number_prefix: 'REST',
          lead_time_days: 14,
        }
        const created = await api.createOrder(payload)
        createdOrderNumber.value = created.order_number
        successMessage.value = `Order ${created.order_number} created` // TODO i18n
        showConfirm.value = false
      } catch (err) {
        submitError.value = err?.response?.data?.detail ?? 'Failed to place order' // TODO i18n
      } finally {
        submitting.value = false
      }
    }

    return {
      t, currencySymbol, fmt,
      loading, error,
      budget, showConfirm, submitting, submitError, successMessage, createdOrderNumber,
      allocatedItems, selectedItems, rankedItems, candidateItems,
      totalCost, remainingBudget, cheapestLineTotal,
      expectedDeliveryDate,
      openConfirm, cancelConfirm, placeOrder,
    }
  }
}
</script>

<style scoped>
.budget-slider {
  width: 100%;
  height: 6px;
  accent-color: #2563eb;
  cursor: pointer;
  margin: 0.75rem 0 1.25rem;
  display: block;
}

.budget-amount {
  font-size: 1.5rem;
  font-weight: 700;
  color: #2563eb;
}

.budget-stats {
  display: flex;
  gap: 2rem;
  margin-bottom: 1.25rem;
}

.budget-stat-block {
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
}

.budget-stat-block .stat-label {
  font-size: 0.75rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: #64748b;
}

.budget-stat-block .stat-value {
  font-size: 1.25rem;
  font-weight: 700;
  color: #0f172a;
}

.action-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
}

.action-hint {
  flex: 1;
}

.hint {
  font-size: 0.813rem;
  color: #64748b;
  font-style: italic;
}

.btn-primary {
  padding: 0.625rem 1.25rem;
  background: #2563eb;
  color: white;
  border: none;
  border-radius: 6px;
  font-weight: 600;
  font-size: 0.875rem;
  cursor: pointer;
  transition: background 0.15s ease;
  font-family: inherit;
  white-space: nowrap;
}

.btn-primary:hover:not(:disabled) {
  background: #1d4ed8;
}

.btn-primary:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.btn-secondary {
  padding: 0.625rem 1.25rem;
  background: white;
  color: #475569;
  border: 1px solid #e2e8f0;
  border-radius: 6px;
  font-weight: 600;
  font-size: 0.875rem;
  cursor: pointer;
  transition: all 0.15s ease;
  font-family: inherit;
}

.btn-secondary:hover:not(:disabled) {
  background: #f1f5f9;
  border-color: #cbd5e1;
}

.btn-secondary:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.card-subtitle {
  font-size: 0.813rem;
  color: #64748b;
  margin-top: 0.25rem;
  font-weight: 400;
}

.empty-state {
  padding: 2rem;
  text-align: center;
  color: #64748b;
  font-size: 0.938rem;
}

.row-included {
  background: white;
  color: #334155;
}

.row-excluded {
  background: #f8fafc;
  color: #94a3b8;
  opacity: 0.7;
}

.status-icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 22px;
  height: 22px;
  border-radius: 50%;
  font-size: 0.75rem;
  font-weight: 700;
}

.status-included {
  background: #d1fae5;
  color: #065f46;
}

.status-excluded {
  background: #f1f5f9;
  color: #94a3b8;
}

.success-banner {
  display: flex;
  align-items: center;
  justify-content: space-between;
  background: #d1fae5;
  color: #065f46;
  padding: 1rem 1.25rem;
  border-radius: 8px;
  margin-bottom: 1.25rem;
  font-weight: 500;
  font-size: 0.938rem;
}

.success-banner-actions {
  display: flex;
  align-items: center;
  gap: 1rem;
}

.success-link {
  color: #059669;
  font-weight: 600;
  text-decoration: none;
}

.success-link:hover {
  text-decoration: underline;
}

.success-dismiss {
  background: none;
  border: none;
  color: #065f46;
  cursor: pointer;
  font-size: 1rem;
  padding: 0.25rem;
  line-height: 1;
  opacity: 0.7;
}

.success-dismiss:hover {
  opacity: 1;
}

/* Modal styles */
.modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.5);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 2000;
  padding: 1rem;
}

.modal-container {
  background: white;
  border-radius: 12px;
  box-shadow: 0 20px 50px rgba(0, 0, 0, 0.15);
  max-width: 600px;
  width: 100%;
  max-height: 90vh;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.modal-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 1.5rem;
  border-bottom: 1px solid #e2e8f0;
}

.modal-title {
  font-size: 1.25rem;
  font-weight: 700;
  color: #0f172a;
  letter-spacing: -0.025em;
}

.close-button {
  background: none;
  border: none;
  color: #64748b;
  cursor: pointer;
  padding: 0.5rem;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 6px;
  transition: all 0.15s ease;
}

.close-button:hover:not(:disabled) {
  background: #f1f5f9;
  color: #0f172a;
}

.close-button:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.modal-body {
  flex: 1;
  overflow-y: auto;
  padding: 1.5rem;
}

.modal-footer {
  padding: 1.25rem 1.5rem;
  border-top: 1px solid #e2e8f0;
  display: flex;
  justify-content: flex-end;
  gap: 0.75rem;
}

.modal-summary-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 1rem;
  margin-bottom: 1.5rem;
}

.modal-summary-cell {
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  padding: 1rem;
  display: flex;
  flex-direction: column;
  gap: 0.375rem;
}

.modal-summary-label {
  font-size: 0.75rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: #64748b;
}

.modal-summary-value {
  font-size: 1.125rem;
  font-weight: 700;
  color: #0f172a;
}

.lead-time-pill {
  display: inline-block;
  background: #dbeafe;
  color: #1e40af;
  padding: 0.25rem 0.75rem;
  border-radius: 9999px;
  font-size: 0.813rem;
  font-weight: 600;
}

.modal-items-list {
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  overflow: hidden;
  max-height: 280px;
  overflow-y: auto;
}

.modal-items-list ul {
  list-style: none;
  margin: 0;
  padding: 0;
}

.modal-item-row {
  display: grid;
  grid-template-columns: 100px 1fr 60px 90px;
  align-items: center;
  gap: 0.5rem;
  padding: 0.625rem 1rem;
  border-bottom: 1px solid #f1f5f9;
  font-size: 0.875rem;
}

.modal-item-row:last-child {
  border-bottom: none;
}

.modal-item-sku {
  font-family: 'Monaco', 'Courier New', monospace;
  font-size: 0.813rem;
  color: #64748b;
}

.modal-item-name {
  color: #0f172a;
  font-weight: 500;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.modal-item-qty {
  color: #475569;
  font-weight: 500;
  text-align: right;
}

.modal-item-total {
  font-weight: 700;
  color: #2563eb;
  text-align: right;
}

.submit-error {
  background: #fef2f2;
  border: 1px solid #fecaca;
  color: #991b1b;
  padding: 0.75rem 1rem;
  border-radius: 8px;
  margin-top: 1rem;
  font-size: 0.875rem;
}

/* Modal transition animations */
.modal-enter-active,
.modal-leave-active {
  transition: opacity 0.2s ease;
}

.modal-enter-from,
.modal-leave-to {
  opacity: 0;
}

.modal-enter-active .modal-container,
.modal-leave-active .modal-container {
  transition: transform 0.2s ease;
}

.modal-enter-from .modal-container,
.modal-leave-to .modal-container {
  transform: scale(0.95);
}
</style>
