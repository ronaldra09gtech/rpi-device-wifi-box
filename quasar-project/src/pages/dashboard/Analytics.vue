<template>
  <q-page class="q-pa-md q-pa-lg-lg">
    <!-- Page Header -->
    <div class="row items-center q-mb-lg">
      <div class="col">
        <div class="text-h4 text-weight-bold text-grey-9">Analytics</div>
        <div class="text-body2 text-grey-6">Track your revenue and usage statistics</div>
      </div>
      <div class="col-auto q-gutter-sm row items-center">
        <q-select
          v-model="dateRange"
          :options="dateRangeOptions"
          emit-value
          map-options
          dense
          outlined
          class="modern-select"
          style="min-width: 160px"
        />
        <q-btn color="primary" icon="refresh" label="Refresh" @click="loadAnalytics" :loading="loading" class="btn-modern" />
      </div>
    </div>

    <!-- Stats Cards -->
    <div class="row q-col-gutter-md q-mb-lg">
      <div class="col-12 col-sm-6 col-lg-3">
        <q-card class="modern-card stat-card">
          <q-card-section>
            <div class="row items-start justify-between">
              <div>
                <div class="text-caption text-grey-6 text-uppercase">Total Revenue</div>
                <div class="text-h4 text-weight-bold q-mt-sm">₱{{ totalRevenue.toLocaleString() }}</div>
                <div class="text-caption text-grey-6">{{ dateRangeLabel }}</div>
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
                <div class="text-caption text-grey-6 text-uppercase">Total Sessions</div>
                <div class="text-h4 text-weight-bold q-mt-sm">{{ totalSessions.toLocaleString() }}</div>
                <div class="text-caption text-grey-6">{{ dateRangeLabel }}</div>
              </div>
              <q-avatar color="positive" text-color="white" size="48px" class="stat-icon">
                <q-icon name="wifi" size="24px" />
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
                <div class="text-caption text-grey-6 text-uppercase">Vouchers Used</div>
                <div class="text-h4 text-weight-bold q-mt-sm">{{ vouchersUsed.toLocaleString() }}</div>
                <div class="text-caption text-grey-6">{{ dateRangeLabel }}</div>
              </div>
              <q-avatar color="info" text-color="white" size="48px" class="stat-icon">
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
                <div class="text-caption text-grey-6 text-uppercase">Avg Session</div>
                <div class="text-h4 text-weight-bold q-mt-sm">{{ avgSessionMinutes }} min</div>
                <div class="text-caption text-grey-6">Duration</div>
              </div>
              <q-avatar color="warning" text-color="white" size="48px" class="stat-icon">
                <q-icon name="timer" size="24px" />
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
            <div class="row items-center justify-between q-mb-lg">
              <div>
                <div class="text-subtitle1 text-weight-bold text-grey-9">Revenue Trend</div>
                <div class="text-caption text-grey-6">Daily revenue breakdown</div>
              </div>
            </div>
            <div class="chart-container">
              <div v-if="revenueData.length === 0" class="empty-chart">
                <q-icon name="bar_chart" size="48px" color="grey-4" />
                <div class="text-grey-6 q-mt-sm">No revenue data available</div>
              </div>
              <div v-else class="chart-bars">
                <div v-for="(item, index) in revenueData" :key="index" class="chart-bar-group">
                  <div class="chart-bar-wrapper">
                    <div class="chart-bar" :style="{ height: getBarHeight(item.amount) + '%' }">
                      <q-tooltip>
                        <div class="text-weight-bold">₱{{ item.amount }}</div>
                        <div class="text-caption">{{ item.date }}</div>
                      </q-tooltip>
                    </div>
                  </div>
                  <div class="chart-label">{{ formatDateLabel(item.date) }}</div>
                </div>
              </div>
            </div>
          </q-card-section>
        </q-card>
      </div>

      <!-- Payment Methods -->
      <div class="col-12 col-lg-4">
        <q-card class="modern-card">
          <q-card-section>
            <div class="text-subtitle1 text-weight-bold text-grey-9 q-mb-md">Payment Methods</div>
            <div class="payment-methods">
              <div class="payment-item">
                <div class="payment-icon bg-warning-soft">
                  <q-icon name="monetization_on" color="warning" size="24px" />
                </div>
                <div class="payment-info">
                  <div class="text-weight-bold">Coin Insert</div>
                  <div class="text-caption text-grey-6">{{ paymentStats.coin || 0 }} transactions</div>
                </div>
                <div class="payment-amount text-weight-bold text-warning">
                  ₱{{ paymentStats.coinAmount || 0 }}
                </div>
              </div>

              <div class="payment-item">
                <div class="payment-icon bg-info-soft">
                  <q-icon name="confirmation_number" color="info" size="24px" />
                </div>
                <div class="payment-info">
                  <div class="text-weight-bold">Voucher</div>
                  <div class="text-caption text-grey-6">{{ paymentStats.voucher || 0 }} transactions</div>
                </div>
                <div class="payment-amount text-weight-bold text-info">
                  ₱{{ paymentStats.voucherAmount || 0 }}
                </div>
              </div>

              <div class="payment-item">
                <div class="payment-icon bg-primary-soft">
                  <q-icon name="admin_panel_settings" color="primary" size="24px" />
                </div>
                <div class="payment-info">
                  <div class="text-weight-bold">Admin</div>
                  <div class="text-caption text-grey-6">{{ paymentStats.admin || 0 }} transactions</div>
                </div>
                <div class="payment-amount text-weight-bold text-primary">
                  ₱{{ paymentStats.adminAmount || 0 }}
                </div>
              </div>
            </div>
          </q-card-section>
        </q-card>
      </div>

      <!-- Popular Plans -->
      <div class="col-12 col-md-6">
        <q-card class="modern-card">
          <q-card-section>
            <div class="text-subtitle1 text-weight-bold text-grey-9 q-mb-md">Top Rate Plans</div>
            <q-list v-if="popularPlans.length > 0" class="plan-list">
              <q-item v-for="(plan, index) in popularPlans" :key="plan.id" class="plan-item">
                <q-item-section avatar>
                  <q-avatar :color="getPlanColor(index)" text-color="white" size="36px">
                    {{ index + 1 }}
                  </q-avatar>
                </q-item-section>
                <q-item-section>
                  <q-item-label class="text-weight-medium">{{ plan.name }}</q-item-label>
                  <q-item-label caption>{{ plan.usage_count }} uses</q-item-label>
                </q-item-section>
                <q-item-section side>
                  <div class="text-weight-bold text-positive">₱{{ plan.total_revenue }}</div>
                </q-item-section>
              </q-item>
            </q-list>
            <div v-else class="empty-chart q-py-lg">
              <q-icon name="leaderboard" size="48px" color="grey-4" />
              <div class="text-grey-6 q-mt-sm">No plan data available</div>
            </div>
          </q-card-section>
        </q-card>
      </div>

      <!-- Recent Transactions -->
      <div class="col-12 col-md-6">
        <q-card class="modern-card">
          <q-card-section>
            <div class="text-subtitle1 text-weight-bold text-grey-9 q-mb-md">Recent Transactions</div>
            <q-list v-if="recentTransactions.length > 0" separator class="transaction-list">
              <q-item v-for="tx in recentTransactions.slice(0, 5)" :key="tx.id" class="transaction-item">
                <q-item-section avatar>
                  <q-avatar :color="getPaymentColor(tx.payment_method)" text-color="white" size="36px">
                    <q-icon :name="getPaymentIcon(tx.payment_method)" size="18px" />
                  </q-avatar>
                </q-item-section>
                <q-item-section>
                  <q-item-label class="text-weight-medium text-capitalize">{{ tx.payment_method }}</q-item-label>
                  <q-item-label caption>{{ formatDateTime(tx.created_at) }}</q-item-label>
                </q-item-section>
                <q-item-section side>
                  <div class="text-weight-bold text-positive">₱{{ tx.amount }}</div>
                </q-item-section>
              </q-item>
            </q-list>
            <div v-else class="empty-chart q-py-lg">
              <q-icon name="receipt_long" size="48px" color="grey-4" />
              <div class="text-grey-6 q-mt-sm">No transactions yet</div>
            </div>
          </q-card-section>
        </q-card>
      </div>

      <!-- Hourly Usage -->
      <div class="col-12">
        <q-card class="modern-card">
          <q-card-section>
            <div class="row items-center justify-between q-mb-md">
              <div>
                <div class="text-subtitle1 text-weight-bold text-grey-9">Usage by Hour</div>
                <div class="text-caption text-grey-6">Average sessions started per hour of day</div>
              </div>
            </div>
            <div class="hourly-chart">
              <div v-for="hour in 24" :key="hour" class="hour-bar-wrapper">
                <div
                  class="hour-bar"
                  :style="{ height: getHourlyHeight(hour - 1) + '%' }"
                  :class="getHourlyClass(hour - 1)"
                >
                  <q-tooltip>
                    <div class="text-weight-bold">{{ hourlyData[hour - 1] || 0 }} sessions</div>
                    <div class="text-caption">{{ formatHour(hour - 1) }}</div>
                  </q-tooltip>
                </div>
                <div class="hour-label">{{ hour - 1 }}</div>
              </div>
            </div>
          </q-card-section>
        </q-card>
      </div>
    </div>
  </q-page>
</template>

<script>
import { mapGetters, mapActions } from 'vuex'

export default {
  name: 'AnalyticsPage',

  data() {
    return {
      dateRange: '7d',
      dateRangeOptions: [
        { label: 'Today', value: '1d' },
        { label: 'Last 7 Days', value: '7d' },
        { label: 'Last 30 Days', value: '30d' },
        { label: 'Last 90 Days', value: '90d' }
      ],
      revenueData: [],
      paymentStats: {},
      popularPlans: [],
      recentTransactions: [],
      hourlyData: Array(24).fill(0),
      totalRevenue: 0,
      totalSessions: 0,
      vouchersUsed: 0,
      avgSessionMinutes: 0
    }
  },

  computed: {
    ...mapGetters('dashboard', ['loading', 'analytics', 'transactions']),

    dateRangeLabel() {
      const labels = {
        '1d': 'Today',
        '7d': 'Last 7 days',
        '30d': 'Last 30 days',
        '90d': 'Last 90 days'
      }
      return labels[this.dateRange] || ''
    }
  },

  methods: {
    ...mapActions('dashboard', ['fetchAnalytics', 'fetchTransactions']),

    async loadAnalytics() {
      try {
        const days = parseInt(this.dateRange)
        await Promise.all([
          this.fetchAnalytics({ days }),
          this.fetchTransactions({ days })
        ])

        const data = this.analytics || {}
        this.totalRevenue = data.total_revenue || 0
        this.totalSessions = data.total_sessions || 0
        this.vouchersUsed = data.vouchers_used || 0
        this.avgSessionMinutes = data.avg_session_minutes || 0
        this.revenueData = data.revenue_by_day || []
        this.paymentStats = data.payment_stats || {}
        this.popularPlans = data.popular_plans || []
        this.hourlyData = data.hourly_usage || Array(24).fill(0)
        this.recentTransactions = this.transactions || []
      } catch (error) {
        this.$q.notify({ type: 'negative', message: 'Failed to load analytics' })
      }
    },

    getBarHeight(amount) {
      if (this.revenueData.length === 0) return 0
      const max = Math.max(...this.revenueData.map(d => d.amount))
      return max > 0 ? (amount / max) * 100 : 0
    },

    getHourlyHeight(hour) {
      const max = Math.max(...this.hourlyData)
      return max > 0 ? (this.hourlyData[hour] / max) * 100 : 5
    },

    getHourlyClass(hour) {
      const value = this.hourlyData[hour]
      const max = Math.max(...this.hourlyData)
      if (max === 0) return 'hour-bar-low'
      const ratio = value / max
      if (ratio > 0.7) return 'hour-bar-high'
      if (ratio > 0.4) return 'hour-bar-medium'
      return 'hour-bar-low'
    },

    formatDateLabel(dateStr) {
      const date = new Date(dateStr)
      return date.toLocaleDateString('en-US', { month: 'short', day: 'numeric' })
    },

    formatDateTime(dateStr) {
      if (!dateStr) return ''
      const date = new Date(dateStr)
      return date.toLocaleString('en-US', {
        month: 'short',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit'
      })
    },

    formatHour(hour) {
      if (hour === 0) return '12 AM'
      if (hour < 12) return `${hour} AM`
      if (hour === 12) return '12 PM'
      return `${hour - 12} PM`
    },

    getPlanColor(index) {
      const colors = ['amber', 'blue-grey', 'brown', 'teal', 'deep-purple']
      return colors[index] || 'grey'
    },

    getPaymentIcon(method) {
      const icons = {
        coin: 'monetization_on',
        voucher: 'confirmation_number',
        admin: 'admin_panel_settings'
      }
      return icons[method] || 'payment'
    },

    getPaymentColor(method) {
      const colors = {
        coin: 'warning',
        voucher: 'info',
        admin: 'primary'
      }
      return colors[method] || 'grey'
    }
  },

  mounted() {
    this.loadAnalytics()
  },

  watch: {
    dateRange() {
      this.loadAnalytics()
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
  font-weight: 600;
}

.modern-select {
  :deep(.q-field__control) {
    border-radius: 10px;
  }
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

.chart-container {
  height: 220px;
  padding-top: 16px;
}

.empty-chart {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  height: 100%;
}

.chart-bars {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  height: 100%;
  gap: 6px;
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
  border-radius: 6px 6px 0 0;
  min-height: 8px;
  cursor: pointer;
  transition: opacity 0.2s ease;

  &:hover {
    opacity: 0.85;
  }
}

.chart-label {
  margin-top: 8px;
  font-size: 11px;
  color: #9ca3af;
  font-weight: 500;
}

.payment-methods {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.payment-item {
  display: flex;
  align-items: center;
  gap: 12px;
}

.payment-icon {
  width: 48px;
  height: 48px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.bg-warning-soft { background: rgba(245, 158, 11, 0.12); }
.bg-info-soft { background: rgba(59, 130, 246, 0.12); }
.bg-primary-soft { background: rgba(99, 102, 241, 0.12); }

.payment-info {
  flex: 1;
}

.payment-amount {
  font-size: 16px;
}

.plan-list, .transaction-list {
  margin: 0 -16px;
}

.plan-item, .transaction-item {
  border-radius: 12px;
  margin: 4px 8px;
  transition: background 0.2s ease;

  &:hover {
    background: #f8fafc;
  }
}

.hourly-chart {
  display: flex;
  align-items: flex-end;
  height: 140px;
  gap: 4px;
}

.hour-bar-wrapper {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  height: 100%;
}

.hour-bar {
  width: 100%;
  border-radius: 4px 4px 0 0;
  min-height: 4px;
  cursor: pointer;
  transition: opacity 0.2s ease;

  &:hover {
    opacity: 0.85;
  }
}

.hour-bar-high {
  background: linear-gradient(180deg, #10b981 0%, #059669 100%);
}

.hour-bar-medium {
  background: linear-gradient(180deg, #3b82f6 0%, #2563eb 100%);
}

.hour-bar-low {
  background: #e2e8f0;
}

.hour-label {
  margin-top: 6px;
  font-size: 10px;
  color: #9ca3af;
  font-weight: 500;
}
</style>
