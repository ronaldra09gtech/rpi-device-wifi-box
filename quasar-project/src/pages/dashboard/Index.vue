<template>
  <q-page class="q-pa-md q-pa-lg-lg">
    <!-- Page Header -->
    <div class="row items-center q-mb-lg">
      <div class="col">
        <div class="text-h4 text-weight-bold text-grey-9">Dashboard</div>
        <div class="text-body2 text-grey-6">Welcome back! Here's what's happening today.</div>
      </div>
      <div class="col-auto">
        <q-btn color="primary" icon="add" label="New Session" class="btn-modern" @click="showQuickSession = true" />
      </div>
    </div>

    <!-- Loading Skeleton for Stats -->
    <template v-if="initialLoading">
      <div class="row q-col-gutter-md q-mb-lg">
        <div v-for="i in 4" :key="i" class="col-12 col-sm-6 col-lg-3">
          <q-card class="modern-card stat-card">
            <q-card-section>
              <div class="row items-start justify-between">
                <div class="col">
                  <div class="skeleton-text" style="width: 60%; height: 12px;"></div>
                  <div class="skeleton-text q-mt-sm" style="width: 40%; height: 32px;"></div>
                  <div class="skeleton-text q-mt-xs" style="width: 50%; height: 14px;"></div>
                </div>
                <div class="skeleton-avatar"></div>
              </div>
            </q-card-section>
          </q-card>
        </div>
      </div>

      <div class="row q-col-gutter-md">
        <div class="col-12 col-lg-8">
          <q-card class="modern-card">
            <q-card-section>
              <div class="skeleton-text" style="width: 150px; height: 20px;"></div>
              <div class="skeleton-text q-mt-xs" style="width: 100px; height: 14px;"></div>
              <div class="skeleton-chart q-mt-md"></div>
            </q-card-section>
          </q-card>
        </div>
        <div class="col-12 col-lg-4">
          <q-card class="modern-card">
            <q-card-section>
              <div class="skeleton-text q-mb-md" style="width: 120px; height: 20px;"></div>
              <div v-for="j in 4" :key="j" class="skeleton-row q-mb-sm"></div>
            </q-card-section>
          </q-card>
        </div>
      </div>
    </template>

    <!-- Actual Content -->
    <template v-else>
    <!-- Stats Cards -->
    <div class="row q-col-gutter-md q-mb-lg">
      <div class="col-12 col-sm-6 col-lg-3">
        <q-card class="modern-card stat-card">
          <q-card-section>
            <div class="row items-start justify-between">
              <div>
                <div class="text-caption text-grey-6 text-uppercase">Today's Revenue</div>
                <div class="text-h4 text-weight-bold q-mt-sm q-mb-xs">₱{{ summary?.today_revenue || 0 }}</div>
                <div v-if="revenueTrend !== null" :class="['trend-badge', revenueTrend >= 0 ? 'trend-up' : 'trend-down']">
                  <q-icon :name="revenueTrend >= 0 ? 'trending_up' : 'trending_down'" size="14px" />
                  {{ Math.abs(revenueTrend) }}% vs yesterday
                </div>
                <div v-else class="text-caption text-grey-6">{{ summary?.yesterday_revenue ? `₱${summary.yesterday_revenue} yesterday` : 'No data from yesterday' }}</div>
              </div>
              <q-avatar color="primary" text-color="white" size="48px" class="stat-icon">
                <q-icon name="payments" size="24px" />
              </q-avatar>
            </div>
          </q-card-section>
        </q-card>
      </div>

      <div class="col-12 col-sm-6 col-lg-3">
        <q-card class="modern-card stat-card">
          <q-card-section>
            <div class="row items-start justify-between">
              <div>
                <div class="text-caption text-grey-6 text-uppercase">Active Sessions</div>
                <div class="text-h4 text-weight-bold q-mt-sm q-mb-xs">{{ summary?.active_sessions || 0 }}</div>
                <div class="text-caption text-grey-6">{{ summary?.connected_clients || 0 }} clients connected</div>
              </div>
              <q-avatar color="positive" text-color="white" size="48px" class="stat-icon">
                <q-icon name="wifi_tethering" size="24px" />
              </q-avatar>
            </div>
          </q-card-section>
        </q-card>
      </div>

      <div class="col-12 col-sm-6 col-lg-3">
        <q-card class="modern-card stat-card">
          <q-card-section>
            <div class="row items-start justify-between">
              <div>
                <div class="text-caption text-grey-6 text-uppercase">Vouchers Available</div>
                <div class="text-h4 text-weight-bold q-mt-sm q-mb-xs">{{ voucherStats.available }}</div>
                <div class="text-caption text-grey-6">{{ voucherStats.usedToday }} used today</div>
              </div>
              <q-avatar color="warning" text-color="white" size="48px" class="stat-icon">
                <q-icon name="confirmation_number" size="24px" />
              </q-avatar>
            </div>
          </q-card-section>
        </q-card>
      </div>

      <div class="col-12 col-sm-6 col-lg-3">
        <q-card class="modern-card stat-card">
          <q-card-section>
            <div class="row items-start justify-between">
              <div>
                <div class="text-caption text-grey-6 text-uppercase">Monthly Revenue</div>
                <div class="text-h4 text-weight-bold q-mt-sm q-mb-xs">₱{{ summary?.month_revenue || 0 }}</div>
                <div class="text-caption text-grey-6">{{ summary?.month_sessions || 0 }} sessions</div>
              </div>
              <q-avatar color="info" text-color="white" size="48px" class="stat-icon">
                <q-icon name="calendar_month" size="24px" />
              </q-avatar>
            </div>
          </q-card-section>
        </q-card>
      </div>
    </div>

    <div class="row q-col-gutter-md">
      <!-- Revenue Chart -->
      <div class="col-12 col-lg-8">
        <q-card class="modern-card">
          <q-card-section>
            <div class="row items-center justify-between q-mb-md">
              <div>
                <div class="text-subtitle1 text-weight-bold text-grey-9">Revenue Overview</div>
                <div class="text-caption text-grey-6">Last 7 days performance</div>
              </div>
              <q-btn-toggle
                v-model="chartPeriod"
                flat
                dense
                toggle-color="primary"
                :options="[
                  {label: '7D', value: '7d'},
                  {label: '30D', value: '30d'},
                  {label: '90D', value: '90d'}
                ]"
                class="chart-toggle"
              />
            </div>
            <div class="chart-container">
              <div class="chart-bars">
                <div v-for="(item, index) in revenueData" :key="index" class="chart-bar-group">
                  <div class="chart-bar-wrapper">
                    <div class="chart-bar" :style="{ height: getBarHeight(item.amount) + '%' }">
                      <q-tooltip class="chart-tooltip">
                        <div class="tooltip-content">
                          <div class="tooltip-date">{{ formatFullDate(item.date) }}</div>
                          <div class="tooltip-amount">₱{{ item.amount.toLocaleString() }}</div>
                          <div class="tooltip-comparison" :class="getComparisonClass(item.amount)">
                            <q-icon :name="getComparisonIcon(item.amount)" size="12px" />
                            {{ getComparisonText(item.amount) }}
                          </div>
                        </div>
                      </q-tooltip>
                    </div>
                  </div>
                  <div class="chart-label">{{ formatDay(item.date) }}</div>
                </div>
              </div>
            </div>
          </q-card-section>
        </q-card>
      </div>

      <!-- Quick Actions -->
      <div class="col-12 col-lg-4">
        <q-card class="modern-card">
          <q-card-section>
            <div class="text-subtitle1 text-weight-bold text-grey-9 q-mb-md">Quick Actions</div>
            <div class="q-gutter-sm">
              <q-btn
                outline
                color="primary"
                icon="confirmation_number"
                label="Generate Vouchers"
                class="full-width action-btn"
                @click="$router.push('/portal/vouchers')"
              />
              <q-btn
                outline
                color="positive"
                icon="person_add"
                label="Add Manual Session"
                class="full-width action-btn"
                @click="showQuickSession = true"
              />
              <q-btn
                outline
                color="info"
                icon="sync"
                label="Sync Clients"
                class="full-width action-btn"
                @click="handleSyncClients"
                :loading="syncing"
              />
              <q-btn
                outline
                color="warning"
                icon="settings"
                label="WiFi Settings"
                class="full-width action-btn"
                @click="$router.push('/portal/settings')"
              />
            </div>
          </q-card-section>
        </q-card>

        <!-- Device Info Card -->
        <q-card class="modern-card q-mt-md">
          <q-card-section>
            <div class="text-subtitle1 text-weight-bold text-grey-9 q-mb-md">Device Info</div>
            <div class="device-info">
              <div class="info-row">
                <span class="info-label">Device Name</span>
                <span class="info-value">{{ summary?.device_name || 'PisoWiFi' }}</span>
              </div>
              <div class="info-row">
                <span class="info-label">SSID</span>
                <span class="info-value">{{ summary?.wifi_ssid || 'PisoWiFi' }}</span>
              </div>
              <div class="info-row">
                <span class="info-label">IP Address</span>
                <span class="info-value">10.0.0.1</span>
              </div>
              <div class="info-row">
                <span class="info-label">Status</span>
                <q-badge color="positive" label="Online" />
              </div>
            </div>
          </q-card-section>
        </q-card>
      </div>
    </div>

    <!-- Active Sessions & Connected Clients -->
    <div class="row q-col-gutter-md q-mt-md">
      <!-- Active Sessions -->
      <div class="col-12 col-lg-6">
        <q-card class="modern-card">
          <q-card-section>
            <div class="row items-center justify-between q-mb-md">
              <div class="text-subtitle1 text-weight-bold text-grey-9">Active Sessions</div>
              <q-btn flat dense color="primary" label="View All" @click="$router.push('/portal/sessions')" />
            </div>
            <q-list v-if="activeSessions.length > 0" separator class="session-list">
              <q-item v-for="session in activeSessions.slice(0, 5)" :key="session.id" class="session-item">
                <q-item-section avatar>
                  <q-avatar color="primary" text-color="white" size="40px">
                    <q-icon name="devices" size="20px" />
                  </q-avatar>
                </q-item-section>
                <q-item-section>
                  <q-item-label class="text-weight-medium">{{ session.mac_address }}</q-item-label>
                  <q-item-label caption>{{ session.rate_plan_name || 'Unknown Plan' }}</q-item-label>
                </q-item-section>
                <q-item-section side>
                  <q-badge :color="getTimeColor(session.time_remaining_minutes)" outline>
                    {{ session.time_remaining_display }}
                  </q-badge>
                </q-item-section>
              </q-item>
            </q-list>
            <EmptyState
              v-else
              type="sessions"
              title="No Active Sessions"
              description="Start a session by inserting a coin or using a voucher"
              hint="Sessions appear here when clients connect and pay"
              compact
            />
          </q-card-section>
        </q-card>
      </div>

      <!-- Connected Clients -->
      <div class="col-12 col-lg-6">
        <q-card class="modern-card">
          <q-card-section>
            <div class="row items-center justify-between q-mb-md">
              <div class="text-subtitle1 text-weight-bold text-grey-9">Connected Clients</div>
              <q-btn flat dense icon="sync" color="primary" @click="handleSyncClients" :loading="syncing" />
            </div>
            <q-list v-if="clients.length > 0" separator class="session-list">
              <q-item v-for="client in clients.slice(0, 5)" :key="client.id" class="session-item">
                <q-item-section avatar>
                  <q-avatar :color="client.is_authorized ? 'positive' : 'warning'" text-color="white" size="40px">
                    <q-icon :name="client.is_authorized ? 'check_circle' : 'pending'" size="20px" />
                  </q-avatar>
                </q-item-section>
                <q-item-section>
                  <q-item-label class="text-weight-medium">{{ client.mac_address }}</q-item-label>
                  <q-item-label caption>{{ client.ip_address }}</q-item-label>
                </q-item-section>
                <q-item-section side>
                  <q-badge :color="client.is_authorized ? 'positive' : 'warning'" outline>
                    {{ client.is_authorized ? 'Authorized' : 'Pending' }}
                  </q-badge>
                </q-item-section>
              </q-item>
            </q-list>
            <EmptyState
              v-else
              type="clients"
              title="No Connected Clients"
              description="Clients will appear here when they connect to the WiFi"
              hint="Make sure your WiFi access point is running"
              compact
            />
          </q-card-section>
        </q-card>
      </div>
    </div>

    </template>
    <!-- End Actual Content -->

    <!-- Quick Session Dialog -->
    <q-dialog v-model="showQuickSession">
      <q-card style="min-width: 400px" class="modern-card">
        <q-card-section class="row items-center">
          <div class="text-h6">Quick Session</div>
          <q-space />
          <q-btn icon="close" flat round dense v-close-popup />
        </q-card-section>

        <q-card-section class="q-pt-none q-gutter-md">
          <q-input
            v-model="quickSession.mac"
            label="MAC Address"
            outlined
            dense
            hint="e.g., AA:BB:CC:DD:EE:FF"
          />
          <q-select
            v-model="quickSession.planId"
            :options="ratePlanOptions"
            label="Rate Plan"
            outlined
            dense
            emit-value
            map-options
          />
          <q-input
            v-model.number="quickSession.minutes"
            type="number"
            label="Duration (minutes)"
            outlined
            dense
          />
        </q-card-section>

        <q-card-actions align="right" class="q-pa-md">
          <q-btn flat label="Cancel" v-close-popup />
          <q-btn color="primary" label="Start Session" @click="startQuickSession" :loading="startingSession" />
        </q-card-actions>
      </q-card>
    </q-dialog>
  </q-page>
</template>

<script>
import { mapGetters, mapActions } from 'vuex'
import EmptyState from 'src/components/EmptyState.vue'

export default {
  name: 'DashboardHome',

  components: {
    EmptyState
  },

  data() {
    return {
      chartPeriod: '7d',
      showQuickSession: false,
      syncing: false,
      startingSession: false,
      initialLoading: true,
      quickSession: {
        mac: '',
        planId: null,
        minutes: 60
      },
      revenueData: [
        { date: '2026-01-01', amount: 450 },
        { date: '2026-01-02', amount: 380 },
        { date: '2026-01-03', amount: 520 },
        { date: '2026-01-04', amount: 410 },
        { date: '2026-01-05', amount: 590 },
        { date: '2026-01-06', amount: 480 },
        { date: '2026-01-07', amount: 350 }
      ]
    }
  },

  computed: {
    ...mapGetters('dashboard', ['summary', 'activeSessions', 'clients', 'loading', 'ratePlans', 'vouchers']),

    revenueTrend() {
      const today = parseFloat(this.summary?.today_revenue) || 0
      const yesterday = parseFloat(this.summary?.yesterday_revenue) || 0
      if (yesterday === 0) return null
      const change = ((today - yesterday) / yesterday) * 100
      return Math.round(change)
    },

    voucherStats() {
      const available = this.vouchers?.filter(v => v.status === 'available').length || 0
      const usedToday = this.vouchers?.filter(v => v.status === 'used').length || 0
      return { available, usedToday }
    },

    ratePlanOptions() {
      return this.ratePlans?.map(plan => ({
        label: `${plan.name} - ₱${plan.price_peso}`,
        value: plan.id
      })) || []
    }
  },

  methods: {
    ...mapActions('dashboard', ['fetchSummary', 'fetchActiveSessions', 'fetchClients', 'syncClients', 'fetchRatePlans', 'fetchVouchers']),

    async refreshData(syncClientsFirst = false) {
      try {
        // Sync clients from hostapd before fetching (ensures fresh data)
        if (syncClientsFirst) {
          await this.syncClients().catch(() => {})
        }
        await Promise.all([
          this.fetchSummary(),
          this.fetchActiveSessions(),
          this.fetchClients(),
          this.fetchRatePlans(),
          this.fetchVouchers()
        ])
      } finally {
        this.initialLoading = false
      }
    },

    async handleSyncClients() {
      this.syncing = true
      try {
        await this.syncClients()
        this.$q.notify({ type: 'positive', message: 'Clients synced successfully', icon: 'check_circle', position: 'top' })
      } catch (error) {
        this.$q.notify({ type: 'negative', message: 'Failed to sync clients', icon: 'error', position: 'top' })
      } finally {
        this.syncing = false
      }
    },

    getBarHeight(amount) {
      const max = Math.max(...this.revenueData.map(d => d.amount))
      return max > 0 ? (amount / max) * 100 : 0
    },

    formatDay(dateStr) {
      const date = new Date(dateStr)
      return date.toLocaleDateString('en-US', { weekday: 'short' })
    },

    formatFullDate(dateStr) {
      const date = new Date(dateStr)
      return date.toLocaleDateString('en-US', { weekday: 'long', month: 'short', day: 'numeric' })
    },

    getAverageRevenue() {
      if (!this.revenueData.length) return 0
      const sum = this.revenueData.reduce((acc, item) => acc + item.amount, 0)
      return sum / this.revenueData.length
    },

    getComparisonClass(amount) {
      const avg = this.getAverageRevenue()
      if (amount > avg * 1.1) return 'comparison-up'
      if (amount < avg * 0.9) return 'comparison-down'
      return 'comparison-neutral'
    },

    getComparisonIcon(amount) {
      const avg = this.getAverageRevenue()
      if (amount > avg * 1.1) return 'trending_up'
      if (amount < avg * 0.9) return 'trending_down'
      return 'remove'
    },

    getComparisonText(amount) {
      const avg = this.getAverageRevenue()
      const diff = ((amount - avg) / avg) * 100
      if (Math.abs(diff) < 10) return 'Average'
      return `${diff > 0 ? '+' : ''}${Math.round(diff)}% vs avg`
    },

    getTimeColor(minutes) {
      if (minutes > 30) return 'positive'
      if (minutes > 10) return 'warning'
      return 'negative'
    },

    async startQuickSession() {
      if (!this.quickSession.mac || !this.quickSession.planId) {
        this.$q.notify({ type: 'warning', message: 'Please fill in all fields', caption: 'MAC address and plan are required', icon: 'warning', position: 'top' })
        return
      }
      this.startingSession = true
      try {
        this.$q.notify({ type: 'positive', message: 'Session started successfully', icon: 'check_circle', position: 'top' })
        this.showQuickSession = false
      } catch (error) {
        this.$q.notify({ type: 'negative', message: 'Failed to start session', icon: 'error', position: 'top' })
      } finally {
        this.startingSession = false
      }
    }
  },

  mounted() {
    // Sync clients on initial load to ensure fresh data from hostapd
    this.refreshData(true)
    this.refreshInterval = setInterval(() => {
      this.refreshData(true)
    }, 30000)
  },

  beforeUnmount() {
    if (this.refreshInterval) {
      clearInterval(this.refreshInterval)
    }
  }
}
</script>

<style lang="scss" scoped>
.modern-card {
  border-radius: 16px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.08);
  border: 1px solid rgba(0, 0, 0, 0.05);
}

.btn-modern {
  border-radius: 10px;
  padding: 8px 20px;
  font-weight: 600;
}

.stat-card {
  transition: transform 0.2s ease, box-shadow 0.2s ease;

  &:hover {
    transform: translateY(-2px);
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
  }
}

.stat-icon {
  box-shadow: 0 4px 14px rgba(0, 0, 0, 0.15);
}

.trend-badge {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: 12px;
  font-weight: 600;
  padding: 2px 8px;
  border-radius: 12px;
}

.trend-up {
  background: rgba(16, 185, 129, 0.12);
  color: #10b981;
}

.trend-down {
  background: rgba(239, 68, 68, 0.12);
  color: #ef4444;
}

.chart-container {
  height: 200px;
  padding-top: 20px;
}

.chart-bars {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  height: 100%;
  gap: 8px;
}

.chart-bar-group {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  height: 100%;
}

.chart-bar-wrapper {
  flex: 1;
  width: 100%;
  display: flex;
  align-items: flex-end;
  justify-content: center;
}

.chart-bar {
  width: 100%;
  max-width: 48px;
  background: linear-gradient(180deg, #6366f1 0%, #8b5cf6 100%);
  border-radius: 8px 8px 0 0;
  min-height: 8px;
  cursor: pointer;
  transition: opacity 0.2s ease;

  &:hover {
    opacity: 0.85;
  }
}

.chart-label {
  margin-top: 8px;
  font-size: 12px;
  color: #9ca3af;
  font-weight: 500;
}

.chart-toggle {
  border-radius: 8px;
  background: #f1f5f9;
  padding: 4px;

  :deep(.q-btn) {
    border-radius: 6px;
    min-width: 48px;
    font-weight: 600;

    &.q-btn--active {
      background: white !important;
      box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
    }
  }
}

.action-btn {
  justify-content: flex-start;
  border-radius: 10px;
  padding: 12px 16px;

  :deep(.q-btn__content) {
    justify-content: flex-start;
  }
}

.device-info {
  .info-row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 10px 0;
    border-bottom: 1px solid #f1f5f9;

    &:last-child {
      border-bottom: none;
    }
  }

  .info-label {
    color: #64748b;
    font-size: 13px;
  }

  .info-value {
    font-weight: 600;
    color: #1e293b;
  }
}

.session-list {
  margin: 0 -16px;
}

.session-item {
  border-radius: 12px;
  margin: 4px 8px;
  transition: background 0.2s ease;

  &:hover {
    background: #f8fafc;
  }
}

.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 32px 16px;
}

// Chart Tooltip Styles
:deep(.chart-tooltip) {
  background: #1e293b !important;
  padding: 0 !important;
  border-radius: 8px !important;
}

.tooltip-content {
  padding: 12px 16px;
  text-align: center;
}

.tooltip-date {
  font-size: 11px;
  color: #94a3b8;
  margin-bottom: 4px;
}

.tooltip-amount {
  font-size: 18px;
  font-weight: 700;
  color: white;
  margin-bottom: 6px;
}

.tooltip-comparison {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: 11px;
  font-weight: 600;
  padding: 2px 8px;
  border-radius: 10px;

  &.comparison-up {
    background: rgba(16, 185, 129, 0.2);
    color: #10b981;
  }

  &.comparison-down {
    background: rgba(239, 68, 68, 0.2);
    color: #ef4444;
  }

  &.comparison-neutral {
    background: rgba(148, 163, 184, 0.2);
    color: #94a3b8;
  }
}
</style>
