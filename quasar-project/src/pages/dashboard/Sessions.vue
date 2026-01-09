<template>
  <q-page class="q-pa-md q-pa-lg-lg">
    <!-- Page Header -->
    <div class="row items-center q-mb-lg">
      <div class="col">
        <div class="text-h4 text-weight-bold text-grey-9">Sessions</div>
        <div class="text-body2 text-grey-6">Manage and monitor WiFi client sessions</div>
      </div>
      <div class="col-auto q-gutter-sm">
        <q-btn
          outline
          color="negative"
          icon="cleaning_services"
          label="Cleanup"
          @click="expireOldSessions"
          :loading="cleanupLoading"
          :disable="cleanupLoading"
          class="btn-modern"
          aria-label="Cleanup expired sessions"
        />
        <q-btn
          color="primary"
          icon="refresh"
          label="Refresh"
          @click="fetchSessions"
          :loading="loading"
          :disable="loading"
          class="btn-modern"
          aria-label="Refresh session list"
        />
      </div>
    </div>

    <!-- Stats Row -->
    <div class="row q-col-gutter-md q-mb-lg">
      <div class="col-6 col-md-3">
        <div class="stat-mini bg-positive-soft">
          <q-icon name="wifi_tethering" size="24px" color="positive" />
          <div class="stat-mini-content">
            <div class="stat-mini-value">{{ activeCount }}</div>
            <div class="stat-mini-label">Active</div>
          </div>
        </div>
      </div>
      <div class="col-6 col-md-3">
        <div class="stat-mini bg-warning-soft">
          <q-icon name="pause_circle" size="24px" color="warning" />
          <div class="stat-mini-content">
            <div class="stat-mini-value">{{ pausedCount }}</div>
            <div class="stat-mini-label">Paused</div>
          </div>
        </div>
      </div>
      <div class="col-6 col-md-3">
        <div class="stat-mini bg-info-soft">
          <q-icon name="hourglass_empty" size="24px" color="info" />
          <div class="stat-mini-content">
            <div class="stat-mini-value">{{ pendingCount }}</div>
            <div class="stat-mini-label">Pending</div>
          </div>
        </div>
      </div>
      <div class="col-6 col-md-3">
        <div class="stat-mini bg-grey-soft">
          <q-icon name="history" size="24px" color="grey-7" />
          <div class="stat-mini-content">
            <div class="stat-mini-value">{{ expiredCount }}</div>
            <div class="stat-mini-label">Expired</div>
          </div>
        </div>
      </div>
    </div>

    <!-- Filters Card -->
    <q-card class="modern-card q-mb-md">
      <q-card-section>
        <div class="row q-col-gutter-md items-end">
          <div class="col-12 col-sm-4">
            <div class="text-caption text-grey-7 q-mb-xs">Filter by Status</div>
            <q-select
              v-model="statusFilter"
              :options="statusOptions"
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
          <div class="col-12 col-sm-4">
            <div class="text-caption text-grey-7 q-mb-xs">Search MAC Address</div>
            <q-input
              v-model="macFilter"
              dense
              outlined
              clearable
              placeholder="AA:BB:CC:DD:EE:FF"
              class="modern-input"
              @keyup.enter="applyFilters"
            >
              <template v-slot:prepend>
                <q-icon name="search" color="grey-6" />
              </template>
            </q-input>
          </div>
          <div class="col-12 col-sm-4">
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

    <!-- Sessions Table -->
    <q-card class="modern-card">
      <q-table
        :rows="sessions"
        :columns="columns"
        row-key="id"
        :loading="loading"
        :pagination="pagination"
        @request="onRequest"
        flat
        class="modern-table"
      >
        <template v-slot:body-cell-mac_address="props">
          <q-td :props="props">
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
                <div class="text-weight-medium">{{ props.row.hostname || props.row.device_name || 'Unknown Device' }}</div>
                <div class="text-caption text-grey-6">{{ props.row.mac_address }}</div>
                <div class="text-caption text-grey-5">{{ props.row.ip_address || 'N/A' }}</div>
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
          </q-td>
        </template>

        <template v-slot:body-cell-status="props">
          <q-td :props="props">
            <q-chip
              :color="getStatusColor(props.row.status)"
              text-color="white"
              size="sm"
              class="status-chip"
            >
              <q-icon :name="getStatusIcon(props.row.status)" size="14px" class="q-mr-xs" />
              {{ props.row.status }}
            </q-chip>
          </q-td>
        </template>

        <template v-slot:body-cell-rate_plan_name="props">
          <q-td :props="props">
            <div class="text-weight-medium">{{ props.row.rate_plan_name || 'Unknown' }}</div>
            <div class="text-caption text-grey-6">₱{{ props.row.amount_paid }}</div>
          </q-td>
        </template>

        <template v-slot:body-cell-time_remaining="props">
          <q-td :props="props">
            <div v-if="props.row.status === 'active'" class="time-display">
              <q-circular-progress
                :value="getTimePercent(props.row)"
                size="36px"
                :thickness="0.15"
                :color="getTimeColor(props.row.time_remaining_minutes)"
                track-color="grey-3"
                class="q-mr-sm"
              />
              <div>
                <div class="text-weight-bold" :class="'text-' + getTimeColor(props.row.time_remaining_minutes)">
                  {{ props.row.time_remaining_display }}
                </div>
                <div class="text-caption text-grey-6">remaining</div>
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

        <template v-slot:body-cell-actions="props">
          <q-td :props="props">
            <div class="action-buttons">
              <q-btn
                v-if="props.row.status === 'active'"
                flat
                round
                dense
                icon="more_time"
                color="positive"
                @click="showAddTimeDialog(props.row)"
              >
                <q-tooltip>Add Time</q-tooltip>
              </q-btn>
              <q-btn
                v-if="props.row.status === 'active'"
                flat
                round
                dense
                icon="pause"
                color="warning"
                @click="pauseSession(props.row)"
              >
                <q-tooltip>Pause Session</q-tooltip>
              </q-btn>
              <q-btn
                v-if="props.row.status === 'paused'"
                flat
                round
                dense
                icon="play_arrow"
                color="positive"
                @click="resumeSession(props.row)"
              >
                <q-tooltip>Resume Session</q-tooltip>
              </q-btn>
              <q-btn
                v-if="['active', 'paused'].includes(props.row.status)"
                flat
                round
                dense
                icon="stop"
                color="negative"
                @click="terminateSession(props.row)"
              >
                <q-tooltip>Terminate</q-tooltip>
              </q-btn>
            </div>
          </q-td>
        </template>

        <template v-slot:no-data>
          <div class="empty-state q-py-xl">
            <div class="empty-state-icon">
              <q-icon name="wifi_off" size="64px" color="grey-4" />
            </div>
            <div class="text-h6 text-grey-7 q-mt-md">No Sessions Found</div>
            <div class="text-body2 text-grey-5 q-mb-md" style="max-width: 320px; margin: 0 auto;">
              {{ statusFilter ? 'No sessions match your current filter. Try adjusting the filter or clear it to see all sessions.' : 'Sessions will appear here when customers connect to your WiFi network.' }}
            </div>
            <q-btn
              v-if="statusFilter"
              outline
              color="primary"
              icon="filter_alt_off"
              label="Clear Filter"
              @click="statusFilter = null; applyFilters()"
              class="btn-modern"
            />
          </div>
        </template>
      </q-table>
    </q-card>

    <!-- Add Time Dialog -->
    <q-dialog v-model="addTimeDialog">
      <q-card style="min-width: 380px" class="modern-card">
        <q-card-section class="row items-center q-pb-none">
          <div class="text-h6 text-weight-bold">Add Time</div>
          <q-space />
          <q-btn icon="close" flat round dense v-close-popup />
        </q-card-section>

        <q-card-section>
          <div class="session-info q-mb-md">
            <q-avatar size="48px" color="primary" text-color="white">
              <q-icon name="devices" />
            </q-avatar>
            <div class="q-ml-md">
              <div class="text-weight-bold">{{ selectedSession?.mac_address }}</div>
              <div class="text-caption text-grey-6">Current: {{ selectedSession?.time_remaining_display }}</div>
            </div>
          </div>

          <div class="text-caption text-grey-7 q-mb-xs">Minutes to Add</div>
          <q-input
            v-model.number="addTimeMinutes"
            type="number"
            outlined
            dense
            class="modern-input"
          >
            <template v-slot:append>
              <span class="text-grey-6">min</span>
            </template>
          </q-input>

          <div class="quick-time-buttons q-mt-md">
            <q-btn
              v-for="mins in [15, 30, 60, 120]"
              :key="mins"
              outline
              :color="addTimeMinutes === mins ? 'primary' : 'grey-7'"
              :label="mins + ' min'"
              @click="addTimeMinutes = mins"
              class="q-mr-sm"
            />
          </div>
        </q-card-section>

        <q-card-actions align="right" class="q-pa-md">
          <q-btn flat label="Cancel" color="grey-7" v-close-popup />
          <q-btn color="primary" label="Add Time" icon="add" @click="addTime" :loading="actionLoading" class="btn-modern" />
        </q-card-actions>
      </q-card>
    </q-dialog>
  </q-page>
</template>

<script>
import { mapGetters, mapActions } from 'vuex'
import { getDeviceInfo, getBrandLabel } from 'src/utils/deviceDetection'

export default {
  name: 'SessionsPage',

  data() {
    return {
      statusFilter: null,
      macFilter: '',
      pagination: {
        sortBy: 'created_at',
        descending: true,
        page: 1,
        rowsPerPage: 15
      },
      statusOptions: [
        { label: 'All Sessions', value: null },
        { label: 'Active', value: 'active' },
        { label: 'Pending', value: 'pending' },
        { label: 'Paused', value: 'paused' },
        { label: 'Expired', value: 'expired' },
        { label: 'Disconnected', value: 'disconnected' }
      ],
      columns: [
        { name: 'mac_address', label: 'Device Info', field: 'mac_address', align: 'left', sortable: true },
        { name: 'status', label: 'Status', field: 'status', align: 'center' },
        { name: 'rate_plan_name', label: 'Plan', field: 'rate_plan_name', align: 'left' },
        { name: 'time_remaining', label: 'Time Left', field: 'time_remaining_display', align: 'left' },
        { name: 'created_at', label: 'Started', field: 'created_at', align: 'left', sortable: true },
        { name: 'actions', label: 'Actions', field: 'actions', align: 'center' }
      ],
      addTimeDialog: false,
      selectedSession: null,
      addTimeMinutes: 30,
      actionLoading: false,
      cleanupLoading: false,
      pauseLoading: {},
      resumeLoading: {}
    }
  },

  computed: {
    ...mapGetters('dashboard', ['sessions', 'loading']),

    activeCount() {
      return this.sessions?.filter(s => s.status === 'active').length || 0
    },
    pausedCount() {
      return this.sessions?.filter(s => s.status === 'paused').length || 0
    },
    pendingCount() {
      return this.sessions?.filter(s => s.status === 'pending').length || 0
    },
    expiredCount() {
      return this.sessions?.filter(s => s.status === 'expired').length || 0
    }
  },

  methods: {
    ...mapActions('dashboard', ['fetchSessions', 'terminateSession', 'addTimeToSession']),

    getDeviceDetails(session) {
      const info = getDeviceInfo(session.hostname || session.device_name, session.mac_address)
      return {
        icon: info.icon,
        color: info.color,
        brandLabel: getBrandLabel(info.brand)
      }
    },

    getStatusColor(status) {
      const colors = {
        active: 'positive',
        pending: 'info',
        paused: 'warning',
        expired: 'negative',
        disconnected: 'grey-6'
      }
      return colors[status] || 'grey'
    },

    getStatusIcon(status) {
      const icons = {
        active: 'wifi',
        pending: 'hourglass_empty',
        paused: 'pause',
        expired: 'timer_off',
        disconnected: 'wifi_off'
      }
      return icons[status] || 'help'
    },

    getTimeColor(minutes) {
      if (minutes > 30) return 'positive'
      if (minutes > 10) return 'warning'
      return 'negative'
    },

    getTimePercent(session) {
      const total = session.duration_minutes || 60
      const remaining = session.time_remaining_minutes || 0
      return Math.min(100, (remaining / total) * 100)
    },

    formatDate(dateStr) {
      if (!dateStr) return 'N/A'
      return new Date(dateStr).toLocaleDateString('en-US', { month: 'short', day: 'numeric' })
    },

    formatTime(dateStr) {
      if (!dateStr) return ''
      return new Date(dateStr).toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit' })
    },

    applyFilters() {
      const params = {}
      if (this.statusFilter) params.status = this.statusFilter
      if (this.macFilter) params.mac_address = this.macFilter
      this.fetchSessions(params)
    },

    onRequest(props) {
      this.pagination = props.pagination
      this.applyFilters()
    },

    showAddTimeDialog(session) {
      this.selectedSession = session
      this.addTimeMinutes = 30
      this.addTimeDialog = true
    },

    async addTime() {
      this.actionLoading = true
      try {
        await this.addTimeToSession({
          sessionId: this.selectedSession.id,
          minutes: this.addTimeMinutes
        })
        this.$q.notify({ type: 'positive', message: 'Time added successfully', icon: 'check_circle' })
        this.addTimeDialog = false
      } catch (error) {
        this.$q.notify({ type: 'negative', message: 'Failed to add time' })
      } finally {
        this.actionLoading = false
      }
    },

    async pauseSession(session) {
      try {
        const token = this.$store.getters['auth/token']
        await this.$api.post(`/api/dashboard/sessions/${session.id}/pause/`, {}, {
          headers: { Authorization: `Bearer ${token}` }
        })
        this.$q.notify({ type: 'positive', message: 'Session paused', icon: 'pause_circle' })
        this.fetchSessions()
      } catch (error) {
        this.$q.notify({ type: 'negative', message: 'Failed to pause session' })
      }
    },

    async resumeSession(session) {
      try {
        const token = this.$store.getters['auth/token']
        await this.$api.post(`/api/dashboard/sessions/${session.id}/resume/`, {}, {
          headers: { Authorization: `Bearer ${token}` }
        })
        this.$q.notify({ type: 'positive', message: 'Session resumed', icon: 'play_circle' })
        this.fetchSessions()
      } catch (error) {
        this.$q.notify({ type: 'negative', message: 'Failed to resume session' })
      }
    },

    async terminateSession(session) {
      this.$q.dialog({
        title: 'Terminate Session',
        message: `Are you sure you want to terminate the session for ${session.mac_address}?`,
        cancel: { label: 'Cancel', flat: true },
        ok: { label: 'Terminate', color: 'negative' },
        persistent: true
      }).onOk(async () => {
        try {
          await this.$store.dispatch('dashboard/terminateSession', session.id)
          this.$q.notify({ type: 'positive', message: 'Session terminated', icon: 'check_circle' })
        } catch (error) {
          this.$q.notify({ type: 'negative', message: 'Failed to terminate session' })
        }
      })
    },

    async expireOldSessions() {
      this.$q.dialog({
        title: 'Cleanup Expired Sessions',
        message: 'This will mark all expired sessions as terminated. This action cannot be undone. Continue?',
        cancel: { label: 'Cancel', flat: true },
        ok: { label: 'Cleanup', color: 'negative', icon: 'cleaning_services' },
        persistent: true
      }).onOk(async () => {
        this.cleanupLoading = true
        try {
          const token = this.$store.getters['auth/token']
          const response = await this.$api.post('/api/dashboard/sessions/check_expired/', {}, {
            headers: { Authorization: `Bearer ${token}` }
          })
          this.$q.notify({
            type: 'positive',
            message: `Cleaned up ${response.data.expired_count} expired sessions`,
            icon: 'cleaning_services'
          })
          this.fetchSessions()
        } catch (error) {
          this.$q.notify({ type: 'negative', message: 'Failed to cleanup sessions' })
        } finally {
          this.cleanupLoading = false
        }
      })
    }
  },

  mounted() {
    this.fetchSessions()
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

.bg-positive-soft { background: rgba(16, 185, 129, 0.12); }
.bg-warning-soft { background: rgba(245, 158, 11, 0.12); }
.bg-info-soft { background: rgba(59, 130, 246, 0.12); }
.bg-grey-soft { background: rgba(107, 114, 128, 0.12); }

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

.status-chip {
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

.time-display {
  display: flex;
  align-items: center;
}

.action-buttons {
  display: flex;
  gap: 4px;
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

.session-info {
  display: flex;
  align-items: center;
  padding: 16px;
  background: #f8fafc;
  border-radius: 12px;
}

.quick-time-buttons {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}
</style>
