<template>
  <q-page class="q-pa-md q-pa-lg-lg">
    <!-- Page Header -->
    <div class="row items-center q-mb-lg">
      <div class="col">
        <div class="text-h4 text-weight-bold text-grey-9">Logs</div>
        <div class="text-body2 text-grey-6">View system activity and transaction history</div>
      </div>
      <div class="col-auto q-gutter-sm">
        <q-btn
          outline
          color="primary"
          icon="download"
          label="Export"
          @click="exportLogs"
          class="btn-modern"
        />
        <q-btn
          color="primary"
          icon="refresh"
          label="Refresh"
          @click="refreshLogs"
          :loading="loading"
          class="btn-modern"
        />
      </div>
    </div>

    <!-- Log Type Tabs -->
    <q-card class="modern-card q-mb-md">
      <q-tabs
        v-model="activeTab"
        dense
        class="text-grey-7"
        active-color="primary"
        indicator-color="primary"
        align="left"
      >
        <q-tab name="all" icon="list" label="All Logs" />
        <q-tab name="transactions" icon="receipt_long" label="Transactions" />
        <q-tab name="sessions" icon="wifi_tethering" label="Sessions" />
        <q-tab name="system" icon="computer" label="System" />
        <q-tab name="errors" icon="error_outline" label="Errors" />
      </q-tabs>
    </q-card>

    <!-- Filters -->
    <q-card class="modern-card q-mb-md">
      <q-card-section>
        <div class="row q-col-gutter-md items-end">
          <div class="col-12 col-sm-3">
            <div class="text-caption text-grey-7 q-mb-xs">Date Range</div>
            <q-input
              v-model="dateRange"
              type="date"
              outlined
              dense
              class="modern-input"
            />
          </div>
          <div class="col-12 col-sm-3">
            <div class="text-caption text-grey-7 q-mb-xs">Log Level</div>
            <q-select
              v-model="levelFilter"
              :options="levelOptions"
              emit-value
              map-options
              clearable
              outlined
              dense
              class="modern-input"
            />
          </div>
          <div class="col-12 col-sm-4">
            <div class="text-caption text-grey-7 q-mb-xs">Search</div>
            <q-input
              v-model="searchQuery"
              outlined
              dense
              clearable
              placeholder="Search logs..."
              class="modern-input"
              @keyup.enter="applyFilters"
            >
              <template v-slot:prepend>
                <q-icon name="search" color="grey-6" />
              </template>
            </q-input>
          </div>
          <div class="col-12 col-sm-2">
            <q-btn
              color="primary"
              label="Filter"
              icon="filter_alt"
              @click="applyFilters"
              class="full-width btn-modern"
            />
          </div>
        </div>
      </q-card-section>
    </q-card>

    <!-- Log Stats -->
    <div class="row q-col-gutter-md q-mb-md">
      <div class="col-6 col-md-3">
        <div class="stat-mini bg-primary-soft">
          <q-icon name="list_alt" size="24px" color="primary" />
          <div class="stat-mini-content">
            <div class="stat-mini-value">{{ totalLogs }}</div>
            <div class="stat-mini-label">Total Logs</div>
          </div>
        </div>
      </div>
      <div class="col-6 col-md-3">
        <div class="stat-mini bg-positive-soft">
          <q-icon name="check_circle" size="24px" color="positive" />
          <div class="stat-mini-content">
            <div class="stat-mini-value">{{ successCount }}</div>
            <div class="stat-mini-label">Success</div>
          </div>
        </div>
      </div>
      <div class="col-6 col-md-3">
        <div class="stat-mini bg-warning-soft">
          <q-icon name="warning" size="24px" color="warning" />
          <div class="stat-mini-content">
            <div class="stat-mini-value">{{ warningCount }}</div>
            <div class="stat-mini-label">Warnings</div>
          </div>
        </div>
      </div>
      <div class="col-6 col-md-3">
        <div class="stat-mini bg-negative-soft">
          <q-icon name="error" size="24px" color="negative" />
          <div class="stat-mini-content">
            <div class="stat-mini-value">{{ errorCount }}</div>
            <div class="stat-mini-label">Errors</div>
          </div>
        </div>
      </div>
    </div>

    <!-- Logs Table -->
    <q-card class="modern-card">
      <q-table
        :rows="filteredLogs"
        :columns="columns"
        row-key="id"
        :loading="loading"
        :pagination="pagination"
        @request="onRequest"
        flat
        class="modern-table"
      >
        <template v-slot:body-cell-level="props">
          <q-td :props="props">
            <q-chip
              :color="getLevelColor(props.row.level)"
              text-color="white"
              size="sm"
              class="level-chip"
            >
              <q-icon :name="getLevelIcon(props.row.level)" size="14px" class="q-mr-xs" />
              {{ props.row.level }}
            </q-chip>
          </q-td>
        </template>

        <template v-slot:body-cell-type="props">
          <q-td :props="props">
            <div class="row items-center no-wrap">
              <q-avatar size="28px" :color="getTypeColor(props.row.type)" text-color="white" class="q-mr-sm">
                <q-icon :name="getTypeIcon(props.row.type)" size="14px" />
              </q-avatar>
              <span class="text-weight-medium">{{ props.row.type }}</span>
            </div>
          </q-td>
        </template>

        <template v-slot:body-cell-message="props">
          <q-td :props="props">
            <div class="log-message">
              <div class="text-weight-medium">{{ props.row.message }}</div>
              <div v-if="props.row.details" class="text-caption text-grey-6">{{ props.row.details }}</div>
            </div>
          </q-td>
        </template>

        <template v-slot:body-cell-timestamp="props">
          <q-td :props="props">
            <div>
              <div class="text-weight-medium">{{ formatDate(props.row.timestamp) }}</div>
              <div class="text-caption text-grey-6">{{ formatTime(props.row.timestamp) }}</div>
            </div>
          </q-td>
        </template>

        <template v-slot:body-cell-actions="props">
          <q-td :props="props">
            <q-btn
              flat
              round
              dense
              icon="visibility"
              color="primary"
              @click="viewLogDetails(props.row)"
            >
              <q-tooltip>View Details</q-tooltip>
            </q-btn>
          </q-td>
        </template>

        <template v-slot:no-data>
          <div class="empty-state q-py-xl">
            <q-icon name="history" size="64px" color="grey-4" />
            <div class="text-h6 text-grey-6 q-mt-md">No Logs Found</div>
            <div class="text-body2 text-grey-5">There are no logs matching your filters</div>
          </div>
        </template>
      </q-table>
    </q-card>

    <!-- Log Details Dialog -->
    <q-dialog v-model="showDetailsDialog">
      <q-card style="min-width: 500px; max-width: 700px" class="modern-card">
        <q-card-section class="row items-center q-pb-none">
          <div class="text-h6 text-weight-bold">Log Details</div>
          <q-space />
          <q-btn icon="close" flat round dense v-close-popup />
        </q-card-section>

        <q-card-section v-if="selectedLog">
          <div class="log-details">
            <div class="detail-row">
              <span class="detail-label">ID</span>
              <span class="detail-value text-mono">{{ selectedLog.id }}</span>
            </div>
            <div class="detail-row">
              <span class="detail-label">Timestamp</span>
              <span class="detail-value">{{ formatDateTime(selectedLog.timestamp) }}</span>
            </div>
            <div class="detail-row">
              <span class="detail-label">Level</span>
              <q-chip
                :color="getLevelColor(selectedLog.level)"
                text-color="white"
                size="sm"
              >
                {{ selectedLog.level }}
              </q-chip>
            </div>
            <div class="detail-row">
              <span class="detail-label">Type</span>
              <span class="detail-value">{{ selectedLog.type }}</span>
            </div>
            <div class="detail-row">
              <span class="detail-label">Message</span>
              <span class="detail-value">{{ selectedLog.message }}</span>
            </div>
            <div v-if="selectedLog.details" class="detail-row">
              <span class="detail-label">Details</span>
              <span class="detail-value">{{ selectedLog.details }}</span>
            </div>
            <div v-if="selectedLog.mac_address" class="detail-row">
              <span class="detail-label">MAC Address</span>
              <span class="detail-value text-mono">{{ selectedLog.mac_address }}</span>
            </div>
            <div v-if="selectedLog.ip_address" class="detail-row">
              <span class="detail-label">IP Address</span>
              <span class="detail-value text-mono">{{ selectedLog.ip_address }}</span>
            </div>
            <div v-if="selectedLog.amount" class="detail-row">
              <span class="detail-label">Amount</span>
              <span class="detail-value text-positive text-weight-bold">₱{{ selectedLog.amount }}</span>
            </div>
          </div>
        </q-card-section>

        <q-card-actions align="right" class="q-pa-md">
          <q-btn flat label="Close" color="grey-7" v-close-popup />
          <q-btn outline color="primary" label="Copy to Clipboard" icon="content_copy" @click="copyLogDetails" />
        </q-card-actions>
      </q-card>
    </q-dialog>
  </q-page>
</template>

<script>
import { mapGetters } from 'vuex'
import { api } from 'boot/axios'

export default {
  name: 'LogsPage',

  data() {
    return {
      activeTab: 'all',
      loading: false,
      dateRange: '',
      levelFilter: null,
      searchQuery: '',
      showDetailsDialog: false,
      selectedLog: null,
      pagination: {
        sortBy: 'timestamp',
        descending: true,
        page: 1,
        rowsPerPage: 20
      },
      levelOptions: [
        { label: 'All Levels', value: null },
        { label: 'Info', value: 'info' },
        { label: 'Success', value: 'success' },
        { label: 'Warning', value: 'warning' },
        { label: 'Error', value: 'error' }
      ],
      columns: [
        { name: 'timestamp', label: 'Time', field: 'timestamp', align: 'left', sortable: true },
        { name: 'level', label: 'Level', field: 'level', align: 'center' },
        { name: 'type', label: 'Type', field: 'type', align: 'left' },
        { name: 'message', label: 'Message', field: 'message', align: 'left', style: 'max-width: 400px' },
        { name: 'actions', label: '', field: 'actions', align: 'center' }
      ],
      logs: []
    }
  },

  computed: {
    ...mapGetters('dashboard', ['transactions']),

    filteredLogs() {
      let result = this.logs

      // Filter by tab
      if (this.activeTab !== 'all') {
        result = result.filter(log => {
          if (this.activeTab === 'transactions') return log.type === 'Transaction'
          if (this.activeTab === 'sessions') return log.type === 'Session'
          if (this.activeTab === 'system') return log.type === 'System'
          if (this.activeTab === 'errors') return log.level === 'error'
          return true
        })
      }

      // Filter by level
      if (this.levelFilter) {
        result = result.filter(log => log.level === this.levelFilter)
      }

      // Filter by search
      if (this.searchQuery) {
        const query = this.searchQuery.toLowerCase()
        result = result.filter(log =>
          log.message.toLowerCase().includes(query) ||
          log.type.toLowerCase().includes(query) ||
          (log.details && log.details.toLowerCase().includes(query)) ||
          (log.mac_address && log.mac_address.toLowerCase().includes(query))
        )
      }

      return result
    },

    totalLogs() {
      return this.logs.length
    },

    successCount() {
      return this.logs.filter(l => l.level === 'success').length
    },

    warningCount() {
      return this.logs.filter(l => l.level === 'warning').length
    },

    errorCount() {
      return this.logs.filter(l => l.level === 'error').length
    }
  },

  methods: {
    getLevelColor(level) {
      const colors = {
        info: 'info',
        success: 'positive',
        warning: 'warning',
        error: 'negative'
      }
      return colors[level] || 'grey'
    },

    getLevelIcon(level) {
      const icons = {
        info: 'info',
        success: 'check_circle',
        warning: 'warning',
        error: 'error'
      }
      return icons[level] || 'help'
    },

    getTypeColor(type) {
      const colors = {
        Transaction: 'primary',
        Session: 'positive',
        System: 'info',
        Auth: 'warning',
        Network: 'cyan'
      }
      return colors[type] || 'grey'
    },

    getTypeIcon(type) {
      const icons = {
        Transaction: 'receipt_long',
        Session: 'wifi_tethering',
        System: 'computer',
        Auth: 'lock',
        Network: 'router'
      }
      return icons[type] || 'article'
    },

    formatDate(dateStr) {
      if (!dateStr) return 'N/A'
      return new Date(dateStr).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' })
    },

    formatTime(dateStr) {
      if (!dateStr) return ''
      return new Date(dateStr).toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit', second: '2-digit' })
    },

    formatDateTime(dateStr) {
      if (!dateStr) return 'N/A'
      return new Date(dateStr).toLocaleString('en-US', {
        month: 'short',
        day: 'numeric',
        year: 'numeric',
        hour: '2-digit',
        minute: '2-digit',
        second: '2-digit'
      })
    },

    viewLogDetails(log) {
      this.selectedLog = log
      this.showDetailsDialog = true
    },

    copyLogDetails() {
      const text = JSON.stringify(this.selectedLog, null, 2)
      navigator.clipboard.writeText(text).then(() => {
        this.$q.notify({
          type: 'positive',
          message: 'Log details copied to clipboard',
          icon: 'content_copy'
        })
      })
    },

    applyFilters() {
      // Filters are applied reactively via computed property
      this.$q.notify({
        type: 'info',
        message: `Found ${this.filteredLogs.length} logs`,
        icon: 'filter_alt',
        timeout: 1500
      })
    },

    onRequest(props) {
      this.pagination = props.pagination
    },

    async refreshLogs() {
      this.loading = true
      try {
        await this.fetchLogs()
        this.$q.notify({
          type: 'positive',
          message: 'Logs refreshed',
          icon: 'check_circle',
          timeout: 1500
        })
      } catch (error) {
        this.$q.notify({
          type: 'negative',
          message: 'Failed to refresh logs'
        })
      } finally {
        this.loading = false
      }
    },

    async fetchLogs() {
      try {
        const token = this.$store.getters['auth/token']

        // Fetch transactions as logs
        const response = await api.get('/api/dashboard/transactions/', {
          headers: { Authorization: `Bearer ${token}` }
        })

        const transactions = response.data.results || response.data || []

        // Convert transactions to log format
        const transactionLogs = transactions.map(t => ({
          id: `txn-${t.id}`,
          timestamp: t.created_at,
          level: 'success',
          type: 'Transaction',
          message: `${t.transaction_type} - ₱${t.amount}`,
          details: t.description || `Rate Plan: ${t.rate_plan_name || 'N/A'}`,
          mac_address: t.mac_address,
          amount: t.amount
        }))

        // Generate some system logs (in production, these would come from actual system logs)
        const systemLogs = [
          {
            id: 'sys-1',
            timestamp: new Date().toISOString(),
            level: 'info',
            type: 'System',
            message: 'Dashboard accessed',
            details: 'Admin user logged in'
          },
          {
            id: 'sys-2',
            timestamp: new Date(Date.now() - 300000).toISOString(),
            level: 'info',
            type: 'System',
            message: 'Service started',
            details: 'PisoWiFi Django backend initialized'
          },
          {
            id: 'sys-3',
            timestamp: new Date(Date.now() - 600000).toISOString(),
            level: 'success',
            type: 'Network',
            message: 'Access Point online',
            details: 'SSID: PisoWiFi_Vendo'
          }
        ]

        this.logs = [...transactionLogs, ...systemLogs].sort((a, b) =>
          new Date(b.timestamp) - new Date(a.timestamp)
        )
      } catch (error) {
        console.error('Failed to fetch logs:', error)
        // Initialize with empty logs on error
        this.logs = []
      }
    },

    exportLogs() {
      const data = this.filteredLogs.map(log => ({
        Timestamp: this.formatDateTime(log.timestamp),
        Level: log.level,
        Type: log.type,
        Message: log.message,
        Details: log.details || '',
        MAC: log.mac_address || '',
        Amount: log.amount || ''
      }))

      // Convert to CSV
      const headers = Object.keys(data[0] || {}).join(',')
      const rows = data.map(row => Object.values(row).map(v => `"${v}"`).join(','))
      const csv = [headers, ...rows].join('\n')

      // Download
      const blob = new Blob([csv], { type: 'text/csv' })
      const url = window.URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = `pisowifi-logs-${new Date().toISOString().split('T')[0]}.csv`
      a.click()
      window.URL.revokeObjectURL(url)

      this.$q.notify({
        type: 'positive',
        message: 'Logs exported successfully',
        icon: 'download'
      })
    }
  },

  mounted() {
    this.fetchLogs()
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
.bg-negative-soft { background: rgba(239, 68, 68, 0.12); }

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

.level-chip {
  font-weight: 600;
  font-size: 10px;
  text-transform: uppercase;
}

.log-message {
  max-width: 400px;
  overflow: hidden;
  text-overflow: ellipsis;
}

.empty-state {
  text-align: center;
  padding: 48px 16px;
}

.log-details {
  .detail-row {
    display: flex;
    padding: 12px 0;
    border-bottom: 1px solid #f1f5f9;

    &:last-child {
      border-bottom: none;
    }
  }

  .detail-label {
    width: 120px;
    flex-shrink: 0;
    color: #64748b;
    font-size: 13px;
  }

  .detail-value {
    flex: 1;
    color: #1e293b;
    word-break: break-all;
  }
}

.text-mono {
  font-family: 'SF Mono', 'Monaco', 'Consolas', monospace;
  font-size: 13px;
}
</style>
