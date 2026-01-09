<template>
  <q-page class="q-pa-md q-pa-lg-lg">
    <!-- Page Header -->
    <div class="row items-center q-mb-lg">
      <div class="col">
        <div class="text-h4 text-weight-bold text-grey-9">Transaction History</div>
        <div class="text-body2 text-grey-6">View all payment transactions and revenue</div>
      </div>
      <div class="col-auto q-gutter-sm">
        <q-btn
          outline
          color="primary"
          icon="file_download"
          label="Export"
          @click="exportTransactions"
          class="btn-modern"
        />
        <q-btn
          color="primary"
          icon="refresh"
          label="Refresh"
          @click="fetchTransactions"
          :loading="loading"
          class="btn-modern"
        />
      </div>
    </div>

    <!-- Stats Row -->
    <div class="row q-col-gutter-md q-mb-lg">
      <div class="col-6 col-md-3">
        <div class="stat-mini bg-positive-soft">
          <q-icon name="payments" size="24px" color="positive" />
          <div class="stat-mini-content">
            <div class="stat-mini-value">₱{{ formatNumber(todayRevenue) }}</div>
            <div class="stat-mini-label">Today's Revenue</div>
          </div>
        </div>
      </div>
      <div class="col-6 col-md-3">
        <div class="stat-mini bg-primary-soft">
          <q-icon name="monetization_on" size="24px" color="primary" />
          <div class="stat-mini-content">
            <div class="stat-mini-value">{{ coinTransactions }}</div>
            <div class="stat-mini-label">Coin Payments</div>
          </div>
        </div>
      </div>
      <div class="col-6 col-md-3">
        <div class="stat-mini bg-info-soft">
          <q-icon name="confirmation_number" size="24px" color="info" />
          <div class="stat-mini-content">
            <div class="stat-mini-value">{{ voucherTransactions }}</div>
            <div class="stat-mini-label">Voucher Redemptions</div>
          </div>
        </div>
      </div>
      <div class="col-6 col-md-3">
        <div class="stat-mini bg-warning-soft">
          <q-icon name="receipt_long" size="24px" color="warning" />
          <div class="stat-mini-content">
            <div class="stat-mini-value">{{ totalTransactions }}</div>
            <div class="stat-mini-label">Total Transactions</div>
          </div>
        </div>
      </div>
    </div>

    <!-- Filters Card -->
    <q-card class="modern-card q-mb-md">
      <q-card-section>
        <div class="row q-col-gutter-md items-end">
          <div class="col-12 col-sm-3">
            <div class="text-caption text-grey-7 q-mb-xs">Transaction Type</div>
            <q-select
              v-model="typeFilter"
              :options="typeOptions"
              emit-value
              map-options
              clearable
              dense
              outlined
              class="modern-input"
            >
              <template v-slot:prepend>
                <q-icon name="filter_list" color="grey-6" />
              </template>
            </q-select>
          </div>
          <div class="col-12 col-sm-3">
            <div class="text-caption text-grey-7 q-mb-xs">Start Date</div>
            <q-input
              v-model="startDate"
              type="date"
              dense
              outlined
              class="modern-input"
            />
          </div>
          <div class="col-12 col-sm-3">
            <div class="text-caption text-grey-7 q-mb-xs">End Date</div>
            <q-input
              v-model="endDate"
              type="date"
              dense
              outlined
              class="modern-input"
            />
          </div>
          <div class="col-12 col-sm-3">
            <q-btn
              color="primary"
              label="Apply Filters"
              icon="filter_alt"
              @click="applyFilters"
              class="full-width btn-modern"
            />
          </div>
        </div>
      </q-card-section>
    </q-card>

    <!-- Transactions Table -->
    <q-card class="modern-card">
      <q-table
        :rows="transactions"
        :columns="columns"
        row-key="id"
        :loading="loading"
        :pagination="pagination"
        @request="onRequest"
        flat
        class="modern-table"
      >
        <template v-slot:body-cell-type="props">
          <q-td :props="props">
            <q-chip
              :color="getTypeColor(props.row.type)"
              text-color="white"
              size="sm"
              class="type-chip"
            >
              <q-icon :name="getTypeIcon(props.row.type)" size="14px" class="q-mr-xs" />
              {{ formatType(props.row.type) }}
            </q-chip>
          </q-td>
        </template>

        <template v-slot:body-cell-amount="props">
          <q-td :props="props">
            <div class="text-weight-bold" :class="props.row.type === 'refund' ? 'text-negative' : 'text-positive'">
              {{ props.row.type === 'refund' ? '-' : '+' }}₱{{ formatNumber(props.row.amount) }}
            </div>
          </q-td>
        </template>

        <template v-slot:body-cell-rate_plan="props">
          <q-td :props="props">
            <div v-if="props.row.rate_plan_name">
              <div class="text-weight-medium">{{ props.row.rate_plan_name }}</div>
              <div class="text-caption text-grey-6">{{ props.row.rate_plan_duration || '' }}</div>
            </div>
            <span v-else class="text-grey-5">-</span>
          </q-td>
        </template>

        <template v-slot:body-cell-session="props">
          <q-td :props="props">
            <div v-if="props.row.session_mac">
              <div class="row items-center no-wrap">
                <q-avatar
                  size="32px"
                  :color="getDeviceDetails(props.row).color"
                  text-color="white"
                  class="q-mr-sm"
                >
                  <q-icon :name="getDeviceDetails(props.row).icon" size="16px" />
                </q-avatar>
                <div>
                  <div class="text-weight-medium">{{ props.row.session_hostname || 'Unknown Device' }}</div>
                  <div class="text-caption text-grey-6">{{ props.row.session_mac }}</div>
                  <div class="text-caption text-grey-5">{{ props.row.session_ip || 'N/A' }}</div>
                  <q-badge
                    v-if="getDeviceDetails(props.row).brandLabel"
                    :color="getDeviceDetails(props.row).color"
                    text-color="white"
                    class="q-mt-xs brand-badge"
                  >
                    {{ getDeviceDetails(props.row).brandLabel }}
                  </q-badge>
                </div>
              </div>
            </div>
            <span v-else class="text-grey-5">-</span>
          </q-td>
        </template>

        <template v-slot:body-cell-created_at="props">
          <q-td :props="props">
            <div class="text-weight-medium">{{ formatDate(props.row.created_at) }}</div>
            <div class="text-caption text-grey-6">{{ formatTime(props.row.created_at) }}</div>
          </q-td>
        </template>

        <template v-slot:body-cell-status="props">
          <q-td :props="props">
            <q-icon
              :name="props.row.synced_to_server ? 'cloud_done' : 'cloud_off'"
              :color="props.row.synced_to_server ? 'positive' : 'grey-5'"
              size="20px"
            >
              <q-tooltip>{{ props.row.synced_to_server ? 'Synced to server' : 'Not synced' }}</q-tooltip>
            </q-icon>
          </q-td>
        </template>

        <template v-slot:no-data>
          <div class="empty-state q-py-xl">
            <div class="empty-state-icon">
              <q-icon name="receipt_long" size="64px" color="grey-4" />
            </div>
            <div class="text-h6 text-grey-7 q-mt-md">No Transactions Found</div>
            <div class="text-body2 text-grey-5 q-mb-md" style="max-width: 320px; margin: 0 auto;">
              {{ hasFilters ? 'No transactions match your current filters. Try adjusting the date range or type.' : 'Transactions will appear here when customers make payments.' }}
            </div>
            <q-btn
              v-if="hasFilters"
              outline
              color="primary"
              icon="filter_alt_off"
              label="Clear Filters"
              @click="clearFilters"
              class="btn-modern"
            />
          </div>
        </template>
      </q-table>
    </q-card>

    <!-- Daily Summary Card -->
    <q-card class="modern-card q-mt-md" v-if="dailySummary.length > 0">
      <q-card-section>
        <div class="text-subtitle1 text-weight-bold q-mb-md">Daily Summary (Last 7 Days)</div>
        <div class="row q-col-gutter-md">
          <div
            v-for="day in dailySummary"
            :key="day.date"
            class="col-12 col-sm-6 col-md"
          >
            <div class="daily-summary-item">
              <div class="text-caption text-grey-6">{{ formatDayName(day.date) }}</div>
              <div class="text-h6 text-weight-bold text-positive">₱{{ formatNumber(day.total) }}</div>
              <div class="text-caption text-grey-5">{{ day.count }} transactions</div>
            </div>
          </div>
        </div>
      </q-card-section>
    </q-card>
  </q-page>
</template>

<script>
import { mapGetters, mapActions } from 'vuex'
import { getDeviceInfo, getBrandLabel } from 'src/utils/deviceDetection'

export default {
  name: 'TransactionsPage',

  data() {
    return {
      typeFilter: null,
      startDate: '',
      endDate: '',
      pagination: {
        sortBy: 'created_at',
        descending: true,
        page: 1,
        rowsPerPage: 15
      },
      typeOptions: [
        { label: 'All Types', value: null },
        { label: 'Coin Payment', value: 'coin' },
        { label: 'Voucher', value: 'voucher' },
        { label: 'Admin Credit', value: 'admin' },
        { label: 'Refund', value: 'refund' }
      ],
      columns: [
        { name: 'type', label: 'Type', field: 'type', align: 'left' },
        { name: 'amount', label: 'Amount', field: 'amount', align: 'left', sortable: true },
        { name: 'rate_plan', label: 'Rate Plan', field: 'rate_plan_name', align: 'left' },
        { name: 'session', label: 'Device Info', field: 'session_mac', align: 'left' },
        { name: 'created_at', label: 'Date', field: 'created_at', align: 'left', sortable: true },
        { name: 'status', label: 'Sync', field: 'synced_to_server', align: 'center' }
      ],
      dailySummary: []
    }
  },

  computed: {
    ...mapGetters('dashboard', ['transactions', 'loading']),

    hasFilters() {
      return this.typeFilter || this.startDate || this.endDate
    },

    todayRevenue() {
      const today = new Date().toISOString().split('T')[0]
      return this.transactions
        ?.filter(t => t.created_at?.startsWith(today) && t.type !== 'refund')
        .reduce((sum, t) => sum + parseFloat(t.amount || 0), 0) || 0
    },

    coinTransactions() {
      return this.transactions?.filter(t => t.type === 'coin').length || 0
    },

    voucherTransactions() {
      return this.transactions?.filter(t => t.type === 'voucher').length || 0
    },

    totalTransactions() {
      return this.transactions?.length || 0
    }
  },

  methods: {
    ...mapActions('dashboard', ['fetchTransactions']),

    getDeviceDetails(transaction) {
      const info = getDeviceInfo(transaction.session_hostname, transaction.session_mac)
      return {
        icon: info.icon,
        color: info.color,
        brandLabel: getBrandLabel(info.brand)
      }
    },

    getTypeColor(type) {
      const colors = {
        coin: 'primary',
        voucher: 'info',
        admin: 'positive',
        refund: 'negative'
      }
      return colors[type] || 'grey'
    },

    getTypeIcon(type) {
      const icons = {
        coin: 'monetization_on',
        voucher: 'confirmation_number',
        admin: 'admin_panel_settings',
        refund: 'money_off'
      }
      return icons[type] || 'receipt'
    },

    formatType(type) {
      const labels = {
        coin: 'Coin',
        voucher: 'Voucher',
        admin: 'Admin',
        refund: 'Refund'
      }
      return labels[type] || type
    },

    formatNumber(value) {
      if (!value) return '0.00'
      return parseFloat(value).toFixed(2)
    },

    formatDate(dateStr) {
      if (!dateStr) return 'N/A'
      return new Date(dateStr).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' })
    },

    formatTime(dateStr) {
      if (!dateStr) return ''
      return new Date(dateStr).toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit' })
    },

    formatDayName(dateStr) {
      if (!dateStr) return ''
      const date = new Date(dateStr)
      const today = new Date()
      const yesterday = new Date(today)
      yesterday.setDate(yesterday.getDate() - 1)

      if (date.toDateString() === today.toDateString()) return 'Today'
      if (date.toDateString() === yesterday.toDateString()) return 'Yesterday'
      return date.toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric' })
    },

    applyFilters() {
      const params = {}
      if (this.typeFilter) params.type = this.typeFilter
      if (this.startDate) params.start_date = this.startDate
      if (this.endDate) params.end_date = this.endDate
      this.fetchTransactions(params)
    },

    clearFilters() {
      this.typeFilter = null
      this.startDate = ''
      this.endDate = ''
      this.fetchTransactions()
    },

    onRequest(props) {
      this.pagination = props.pagination
      this.applyFilters()
    },

    calculateDailySummary() {
      const summary = {}
      const last7Days = []

      // Generate last 7 days
      for (let i = 0; i < 7; i++) {
        const date = new Date()
        date.setDate(date.getDate() - i)
        const dateStr = date.toISOString().split('T')[0]
        last7Days.push(dateStr)
        summary[dateStr] = { date: dateStr, total: 0, count: 0 }
      }

      // Aggregate transactions
      this.transactions?.forEach(t => {
        if (t.type === 'refund') return
        const date = t.created_at?.split('T')[0]
        if (summary[date]) {
          summary[date].total += parseFloat(t.amount || 0)
          summary[date].count++
        }
      })

      this.dailySummary = last7Days.map(d => summary[d])
    },

    async exportTransactions() {
      // Simple CSV export
      const headers = ['Date', 'Type', 'Amount', 'Rate Plan', 'Device Name', 'MAC Address', 'IP Address', 'Synced']
      const rows = this.transactions.map(t => [
        this.formatDate(t.created_at) + ' ' + this.formatTime(t.created_at),
        this.formatType(t.type),
        t.amount,
        t.rate_plan_name || '',
        t.session_hostname || 'Unknown',
        t.session_mac || '',
        t.session_ip || '',
        t.synced_to_server ? 'Yes' : 'No'
      ])

      const csv = [headers, ...rows].map(row => row.join(',')).join('\n')
      const blob = new Blob([csv], { type: 'text/csv' })
      const url = window.URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = `transactions-${new Date().toISOString().split('T')[0]}.csv`
      a.click()
      window.URL.revokeObjectURL(url)

      this.$q.notify({
        type: 'positive',
        message: 'Transactions exported successfully',
        icon: 'file_download'
      })
    }
  },

  watch: {
    transactions: {
      handler() {
        this.calculateDailySummary()
      },
      immediate: true
    }
  },

  mounted() {
    this.fetchTransactions()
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

.modern-input {
  :deep(.q-field__control) {
    border-radius: 10px;
  }
}

.stat-mini {
  display: flex;
  align-items: center;
  padding: 16px;
  border-radius: 12px;
  gap: 12px;
}

.stat-mini-content {
  .stat-mini-value {
    font-size: 24px;
    font-weight: 700;
    line-height: 1;
    color: #1e293b;
  }
  .stat-mini-label {
    font-size: 12px;
    color: #64748b;
    margin-top: 4px;
  }
}

.bg-primary-soft { background: rgba(99, 102, 241, 0.12); }
.bg-positive-soft { background: rgba(16, 185, 129, 0.12); }
.bg-warning-soft { background: rgba(245, 158, 11, 0.12); }
.bg-info-soft { background: rgba(59, 130, 246, 0.12); }

.modern-table {
  :deep(thead tr th) {
    font-weight: 600;
    color: #64748b;
    font-size: 12px;
    text-transform: uppercase;
    letter-spacing: 0.5px;
  }

  :deep(tbody tr) {
    transition: background 0.2s ease;

    &:hover {
      background: #f8fafc;
    }
  }
}

.type-chip {
  font-weight: 600;
  font-size: 11px;
  text-transform: uppercase;
}

.brand-badge {
  font-size: 9px;
  font-weight: 600;
  padding: 2px 6px;
  text-transform: uppercase;
}

.empty-state {
  text-align: center;
  padding: 64px 24px;

  .empty-state-icon {
    width: 100px;
    height: 100px;
    margin: 0 auto 16px;
    background: linear-gradient(135deg, #f1f5f9 0%, #e2e8f0 100%);
    border-radius: 50%;
    display: flex;
    align-items: center;
    justify-content: center;
  }
}

.daily-summary-item {
  background: #f8fafc;
  border-radius: 12px;
  padding: 16px;
  text-align: center;
  transition: all 0.2s ease;

  &:hover {
    background: #f1f5f9;
  }
}
</style>
