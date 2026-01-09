<template>
  <q-page class="q-pa-md q-pa-lg-lg">
    <!-- Page Header -->
    <div class="row items-center q-mb-lg">
      <div class="col">
        <div class="text-h4 text-weight-bold text-grey-9">Connected Devices</div>
        <div class="text-body2 text-grey-6">Live view of all devices connected to your hotspot</div>
      </div>
      <div class="col-auto q-gutter-sm">
        <q-btn
          outline
          color="primary"
          icon="sync"
          label="Sync Clients"
          @click="syncClients"
          :loading="syncLoading"
          class="btn-modern"
        />
        <q-btn
          color="primary"
          icon="refresh"
          label="Refresh"
          @click="refreshData"
          :loading="loading"
          class="btn-modern"
        />
      </div>
    </div>

    <!-- Stats Row -->
    <div class="row q-col-gutter-md q-mb-lg">
      <div class="col-6 col-md-3">
        <div class="stat-mini bg-primary-soft">
          <q-icon name="devices" size="24px" color="primary" />
          <div class="stat-mini-content">
            <div class="stat-mini-value">{{ totalDevices }}</div>
            <div class="stat-mini-label">Total Connected</div>
          </div>
        </div>
      </div>
      <div class="col-6 col-md-3">
        <div class="stat-mini bg-positive-soft">
          <q-icon name="wifi_tethering" size="24px" color="positive" />
          <div class="stat-mini-content">
            <div class="stat-mini-value">{{ authorizedCount }}</div>
            <div class="stat-mini-label">With Active Session</div>
          </div>
        </div>
      </div>
      <div class="col-6 col-md-3">
        <div class="stat-mini bg-warning-soft">
          <q-icon name="hourglass_empty" size="24px" color="warning" />
          <div class="stat-mini-content">
            <div class="stat-mini-value">{{ waitingCount }}</div>
            <div class="stat-mini-label">Waiting for Payment</div>
          </div>
        </div>
      </div>
      <div class="col-6 col-md-3">
        <div class="stat-mini bg-info-soft">
          <q-icon name="schedule" size="24px" color="info" />
          <div class="stat-mini-content">
            <div class="stat-mini-value">{{ autoRefreshEnabled ? '30s' : 'Off' }}</div>
            <div class="stat-mini-label">Auto Refresh</div>
          </div>
          <q-toggle v-model="autoRefreshEnabled" color="info" dense class="q-ml-sm" />
        </div>
      </div>
    </div>

    <!-- Devices Grid -->
    <div class="row q-col-gutter-md">
      <div
        v-for="client in sortedClients"
        :key="client.id"
        class="col-12 col-sm-6 col-lg-4"
      >
        <q-card class="device-card modern-card" :class="{ 'device-card-active': hasActiveSession(client) }">
          <q-card-section>
            <div class="row items-center no-wrap q-mb-md">
              <div class="device-avatar-wrapper">
                <q-avatar
                  :color="getDeviceDetails(client).color"
                  text-color="white"
                  size="48px"
                >
                  <q-icon :name="getDeviceDetails(client).icon" size="24px" />
                </q-avatar>
                <q-badge
                  v-if="hasActiveSession(client)"
                  floating
                  color="positive"
                  class="active-badge"
                >
                  <q-icon name="check" size="10px" />
                </q-badge>
              </div>
              <div class="q-ml-md col">
                <div class="text-weight-bold text-grey-9">{{ client.hostname || 'Unknown Device' }}</div>
                <div class="text-caption text-grey-6">{{ client.mac_address }}</div>
                <q-badge
                  v-if="getDeviceDetails(client).brandLabel"
                  :color="getDeviceDetails(client).color"
                  text-color="white"
                  class="q-mt-xs brand-badge"
                >
                  {{ getDeviceDetails(client).brandLabel }}
                </q-badge>
              </div>
              <q-chip
                :color="hasActiveSession(client) ? 'positive' : 'grey-5'"
                text-color="white"
                size="sm"
                class="status-chip"
              >
                {{ hasActiveSession(client) ? 'Active' : 'Waiting' }}
              </q-chip>
            </div>

            <!-- Device Info -->
            <div class="device-info q-mb-md">
              <div class="info-row">
                <span class="info-label">IP Address</span>
                <span class="info-value">{{ client.ip_address || 'N/A' }}</span>
              </div>
              <div class="info-row" v-if="client.signal_strength">
                <span class="info-label">Signal</span>
                <span class="info-value">
                  <q-icon :name="getSignalIcon(client.signal_strength)" :color="getSignalColor(client.signal_strength)" size="16px" class="q-mr-xs" />
                  {{ client.signal_strength }} dBm
                </span>
              </div>
              <div class="info-row">
                <span class="info-label">Data Used</span>
                <span class="info-value">{{ formatBytes(client.bytes_total) }}</span>
              </div>
            </div>

            <!-- Session Info (if active) -->
            <div v-if="getClientSession(client)" class="session-info q-mb-md">
              <div class="text-caption text-grey-7 q-mb-xs">SESSION INFO</div>
              <div class="row items-center">
                <q-circular-progress
                  :value="getTimePercent(getClientSession(client))"
                  size="50px"
                  :thickness="0.2"
                  :color="getTimeColor(getClientSession(client)?.time_remaining_minutes)"
                  track-color="grey-3"
                  class="q-mr-md"
                >
                  <q-icon name="timer" size="18px" :color="getTimeColor(getClientSession(client)?.time_remaining_minutes)" />
                </q-circular-progress>
                <div>
                  <div class="text-weight-bold" :class="'text-' + getTimeColor(getClientSession(client)?.time_remaining_minutes)">
                    {{ getClientSession(client)?.time_remaining_display || 'N/A' }}
                  </div>
                  <div class="text-caption text-grey-6">{{ getClientSession(client)?.rate_plan_name || 'Unknown Plan' }}</div>
                </div>
              </div>
            </div>

            <!-- No Session Info -->
            <div v-else class="no-session-info q-mb-md">
              <div class="text-caption text-grey-5 text-center q-py-sm">
                <q-icon name="hourglass_empty" size="20px" class="q-mr-xs" />
                Waiting for payment or voucher
              </div>
            </div>

            <!-- Actions -->
            <div class="row q-gutter-sm">
              <q-btn
                v-if="hasActiveSession(client)"
                outline
                color="warning"
                icon="more_time"
                label="Add Time"
                size="sm"
                class="col btn-modern"
                @click="showAddTimeDialog(client)"
              />
              <q-btn
                v-if="hasActiveSession(client)"
                outline
                color="negative"
                icon="stop"
                label="Disconnect"
                size="sm"
                class="col btn-modern"
                @click="disconnectClient(client)"
              />
              <q-btn
                v-if="!hasActiveSession(client)"
                color="positive"
                icon="wifi"
                label="Grant Access"
                size="sm"
                class="col btn-modern"
                @click="showGrantAccessDialog(client)"
              >
                <q-tooltip>Allow this device to access the internet</q-tooltip>
              </q-btn>
              <q-btn
                v-if="!hasActiveSession(client)"
                outline
                color="negative"
                icon="block"
                label="Block"
                size="sm"
                class="col btn-modern"
                @click="blockClient(client)"
              >
                <q-tooltip>Block this device from accessing the network</q-tooltip>
              </q-btn>
            </div>
          </q-card-section>

          <!-- Active Session Indicator -->
          <div v-if="hasActiveSession(client)" class="session-indicator bg-positive"></div>
        </q-card>
      </div>

      <!-- Empty State -->
      <div v-if="clients.length === 0" class="col-12">
        <q-card class="modern-card">
          <q-card-section class="text-center q-py-xl">
            <div class="empty-state-icon q-mb-md">
              <q-icon name="devices_other" size="64px" color="grey-4" />
            </div>
            <div class="text-h6 text-grey-7">No Devices Connected</div>
            <div class="text-body2 text-grey-5 q-mb-md" style="max-width: 320px; margin: 0 auto;">
              Devices will appear here when they connect to your WiFi hotspot
            </div>
            <q-btn
              outline
              color="primary"
              icon="sync"
              label="Sync Clients"
              @click="syncClients"
              :loading="syncLoading"
              class="btn-modern"
            />
          </q-card-section>
        </q-card>
      </div>
    </div>

    <!-- Add Time Dialog -->
    <q-dialog v-model="addTimeDialog">
      <q-card style="min-width: 380px" class="modern-card">
        <q-card-section class="row items-center q-pb-none">
          <div class="text-h6 text-weight-bold">Add Time</div>
          <q-space />
          <q-btn icon="close" flat round dense v-close-popup />
        </q-card-section>

        <q-card-section>
          <div class="session-info-dialog q-mb-md">
            <q-avatar size="48px" color="primary" text-color="white">
              <q-icon name="devices" />
            </q-avatar>
            <div class="q-ml-md">
              <div class="text-weight-bold">{{ selectedClient?.hostname || 'Unknown Device' }}</div>
              <div class="text-caption text-grey-6">{{ selectedClient?.mac_address }}</div>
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

    <!-- Grant Access Dialog -->
    <q-dialog v-model="grantAccessDialog">
      <q-card style="min-width: 420px" class="modern-card">
        <q-card-section class="q-pb-none">
          <div class="row items-center">
            <q-avatar size="48px" color="positive" text-color="white" class="q-mr-md">
              <q-icon name="wifi" />
            </q-avatar>
            <div>
              <div class="text-h6 text-weight-bold">Grant Internet Access</div>
              <div class="text-caption text-grey-6">Allow this device to use the internet</div>
            </div>
            <q-space />
            <q-btn icon="close" flat round dense v-close-popup />
          </div>
        </q-card-section>

        <q-card-section>
          <!-- Device Info -->
          <div class="device-info-box q-mb-md">
            <div class="row items-center">
              <q-avatar
                :color="getDeviceDetails(selectedClient || {}).color"
                text-color="white"
                size="40px"
                class="q-mr-md"
              >
                <q-icon :name="getDeviceDetails(selectedClient || {}).icon" size="20px" />
              </q-avatar>
              <div>
                <div class="text-weight-bold">{{ selectedClient?.hostname || 'Unknown Device' }}</div>
                <div class="text-caption text-grey-6">{{ selectedClient?.mac_address }}</div>
                <div class="text-caption text-grey-5">{{ selectedClient?.ip_address }}</div>
              </div>
            </div>
          </div>

          <!-- Access Type Selection -->
          <div class="text-caption text-grey-7 q-mb-sm">Access Type</div>
          <q-option-group
            v-model="grantAccessForm.accessType"
            :options="accessTypeOptions"
            color="positive"
            inline
            class="q-mb-md"
          />

          <!-- Duration Selection (for timed access) -->
          <template v-if="grantAccessForm.accessType === 'timed'">
            <div class="text-caption text-grey-7 q-mb-xs">Duration</div>
            <q-input
              v-model.number="grantAccessForm.minutes"
              type="number"
              outlined
              dense
              class="modern-input q-mb-sm"
              :rules="[val => val > 0 || 'Duration must be greater than 0']"
            >
              <template v-slot:append>
                <span class="text-grey-6">minutes</span>
              </template>
            </q-input>

            <div class="quick-time-buttons">
              <q-btn
                v-for="mins in [30, 60, 120, 240, 480]"
                :key="mins"
                outline
                size="sm"
                :color="grantAccessForm.minutes === mins ? 'positive' : 'grey-7'"
                :label="formatDuration(mins)"
                @click="grantAccessForm.minutes = mins"
              />
            </div>
          </template>

          <!-- Rate Plan Selection (optional) -->
          <div class="q-mt-md">
            <div class="text-caption text-grey-7 q-mb-xs">Rate Plan (Optional)</div>
            <q-select
              v-model="grantAccessForm.ratePlanId"
              :options="ratePlanOptions"
              emit-value
              map-options
              clearable
              outlined
              dense
              class="modern-input"
              placeholder="Select a plan or leave empty for free access"
            />
          </div>

          <!-- Note -->
          <q-input
            v-model="grantAccessForm.note"
            label="Note (Optional)"
            outlined
            dense
            class="modern-input q-mt-md"
            placeholder="e.g., VIP customer, technician, etc."
          />

          <!-- Info Banner -->
          <q-banner class="bg-blue-1 q-mt-md" rounded dense>
            <template v-slot:avatar>
              <q-icon name="info" color="primary" />
            </template>
            <span class="text-caption">
              This will create a {{ grantAccessForm.accessType === 'unlimited' ? 'unlimited' : grantAccessForm.minutes + ' minute' }} session for this device.
              {{ grantAccessForm.ratePlanId ? '' : 'No payment will be recorded.' }}
            </span>
          </q-banner>
        </q-card-section>

        <q-card-actions align="right" class="q-pa-md">
          <q-btn flat label="Cancel" color="grey-7" v-close-popup />
          <q-btn
            color="positive"
            label="Grant Access"
            icon="wifi"
            @click="grantAccess"
            :loading="grantingAccess"
            class="btn-modern"
          />
        </q-card-actions>
      </q-card>
    </q-dialog>
  </q-page>
</template>

<script>
import { mapGetters, mapActions } from 'vuex'
import { getDeviceInfo, getBrandLabel } from 'src/utils/deviceDetection'

export default {
  name: 'ConnectedDevicesPage',

  data() {
    return {
      autoRefreshEnabled: true,
      refreshInterval: null,
      syncLoading: false,
      actionLoading: false,
      grantingAccess: false,
      addTimeDialog: false,
      grantAccessDialog: false,
      selectedClient: null,
      addTimeMinutes: 30,
      grantAccessForm: {
        accessType: 'timed',
        minutes: 60,
        ratePlanId: null,
        note: ''
      },
      accessTypeOptions: [
        { label: 'Timed Access', value: 'timed' },
        { label: 'Unlimited (24h)', value: 'unlimited' }
      ]
    }
  },

  computed: {
    ...mapGetters('dashboard', ['clients', 'activeSessions', 'loading', 'ratePlans']),

    ratePlanOptions() {
      return (this.ratePlans || []).map(plan => ({
        label: `${plan.name} - ₱${plan.price_peso}`,
        value: plan.id
      }))
    },

    sortedClients() {
      return [...(this.clients || [])].sort((a, b) => {
        // Active sessions first
        const aActive = this.hasActiveSession(a)
        const bActive = this.hasActiveSession(b)
        if (aActive && !bActive) return -1
        if (!aActive && bActive) return 1
        return 0
      })
    },

    totalDevices() {
      return this.clients?.length || 0
    },

    authorizedCount() {
      return this.clients?.filter(c => this.hasActiveSession(c)).length || 0
    },

    waitingCount() {
      return this.clients?.filter(c => !this.hasActiveSession(c)).length || 0
    }
  },

  methods: {
    ...mapActions('dashboard', [
      'fetchClients',
      'fetchActiveSessions',
      'fetchRatePlans',
      'syncClients',
      'authorizeClient',
      'deauthorizeClient',
      'terminateSession',
      'addTimeToSession'
    ]),

    async refreshData() {
      await Promise.all([
        this.fetchClients(),
        this.fetchActiveSessions()
      ])
    },

    async syncClients() {
      this.syncLoading = true
      try {
        await this.$store.dispatch('dashboard/syncClients')
        this.$q.notify({ type: 'positive', message: 'Clients synced successfully', icon: 'sync' })
      } catch (error) {
        this.$q.notify({ type: 'negative', message: 'Failed to sync clients' })
      } finally {
        this.syncLoading = false
      }
    },

    hasActiveSession(client) {
      return this.activeSessions?.some(s =>
        s.mac_address?.toLowerCase() === client.mac_address?.toLowerCase() &&
        s.status === 'active'
      )
    },

    getClientSession(client) {
      return this.activeSessions?.find(s =>
        s.mac_address?.toLowerCase() === client.mac_address?.toLowerCase() &&
        s.status === 'active'
      )
    },

    getDeviceDetails(client) {
      const info = getDeviceInfo(client.hostname, client.mac_address)
      return {
        icon: info.icon,
        color: info.color,
        brandLabel: getBrandLabel(info.brand),
        type: info.type,
        brand: info.brand
      }
    },

    getSignalIcon(signal) {
      if (signal >= -50) return 'signal_wifi_4_bar'
      if (signal >= -60) return 'network_wifi_3_bar'
      if (signal >= -70) return 'network_wifi_2_bar'
      return 'network_wifi_1_bar'
    },

    getSignalColor(signal) {
      if (signal >= -50) return 'positive'
      if (signal >= -60) return 'primary'
      if (signal >= -70) return 'warning'
      return 'negative'
    },

    getTimeColor(minutes) {
      if (!minutes) return 'grey'
      if (minutes > 30) return 'positive'
      if (minutes > 10) return 'warning'
      return 'negative'
    },

    getTimePercent(session) {
      if (!session) return 0
      const total = session.duration_minutes || 60
      const remaining = session.time_remaining_minutes || 0
      return Math.min(100, (remaining / total) * 100)
    },

    formatBytes(bytes) {
      if (!bytes) return '0 B'
      const sizes = ['B', 'KB', 'MB', 'GB']
      const i = Math.floor(Math.log(bytes) / Math.log(1024))
      return parseFloat((bytes / Math.pow(1024, i)).toFixed(2)) + ' ' + sizes[i]
    },

    showAddTimeDialog(client) {
      this.selectedClient = client
      this.addTimeMinutes = 30
      this.addTimeDialog = true
    },

    async addTime() {
      const session = this.getClientSession(this.selectedClient)
      if (!session) return

      this.actionLoading = true
      try {
        await this.addTimeToSession({
          sessionId: session.id,
          minutes: this.addTimeMinutes
        })
        this.$q.notify({ type: 'positive', message: 'Time added successfully', icon: 'check_circle' })
        this.addTimeDialog = false
        this.refreshData()
      } catch (error) {
        this.$q.notify({ type: 'negative', message: 'Failed to add time' })
      } finally {
        this.actionLoading = false
      }
    },

    async disconnectClient(client) {
      const session = this.getClientSession(client)
      if (!session) return

      this.$q.dialog({
        title: 'Disconnect Device',
        message: `Are you sure you want to disconnect ${client.hostname || client.mac_address}?`,
        cancel: { label: 'Cancel', flat: true },
        ok: { label: 'Disconnect', color: 'negative' },
        persistent: true
      }).onOk(async () => {
        try {
          await this.terminateSession(session.id)
          this.$q.notify({ type: 'positive', message: 'Device disconnected', icon: 'check_circle' })
        } catch (error) {
          this.$q.notify({ type: 'negative', message: 'Failed to disconnect device' })
        }
      })
    },

    async authorizeClient(client) {
      try {
        await this.$store.dispatch('dashboard/authorizeClient', client.id)
        this.$q.notify({ type: 'positive', message: 'Client authorized', icon: 'check_circle' })
      } catch (error) {
        this.$q.notify({ type: 'negative', message: 'Failed to authorize client' })
      }
    },

    async deauthorizeClient(client) {
      this.$q.dialog({
        title: 'Block Device',
        message: `Block ${client.hostname || client.mac_address} from accessing the network?`,
        cancel: { label: 'Cancel', flat: true },
        ok: { label: 'Block', color: 'negative' },
        persistent: true
      }).onOk(async () => {
        try {
          await this.$store.dispatch('dashboard/deauthorizeClient', client.id)
          this.$q.notify({ type: 'positive', message: 'Client blocked', icon: 'block' })
        } catch (error) {
          this.$q.notify({ type: 'negative', message: 'Failed to block client' })
        }
      })
    },

    showGrantAccessDialog(client) {
      this.selectedClient = client
      this.grantAccessForm = {
        accessType: 'timed',
        minutes: 60,
        ratePlanId: null,
        note: ''
      }
      this.grantAccessDialog = true
    },

    formatDuration(mins) {
      if (mins < 60) return `${mins}m`
      if (mins === 60) return '1h'
      if (mins < 1440) return `${mins / 60}h`
      return `${mins / 1440}d`
    },

    async grantAccess() {
      if (!this.selectedClient) return

      const minutes = this.grantAccessForm.accessType === 'unlimited' ? 1440 : this.grantAccessForm.minutes

      if (minutes <= 0) {
        this.$q.notify({
          type: 'warning',
          message: 'Invalid duration',
          caption: 'Please enter a duration greater than 0',
          icon: 'warning'
        })
        return
      }

      this.grantingAccess = true
      try {
        const token = this.$store.getters['auth/token']
        const payload = {
          mac_address: this.selectedClient.mac_address,
          ip_address: this.selectedClient.ip_address,
          hostname: this.selectedClient.hostname,
          minutes: minutes,
          is_free: !this.grantAccessForm.ratePlanId,
          note: this.grantAccessForm.note
        }

        if (this.grantAccessForm.ratePlanId) {
          payload.rate_plan_id = this.grantAccessForm.ratePlanId
        }

        await this.$api.post('/api/dashboard/sessions/grant-access/', payload, {
          headers: { Authorization: `Bearer ${token}` }
        })

        this.$q.notify({
          type: 'positive',
          message: 'Access Granted!',
          caption: `${this.selectedClient.hostname || this.selectedClient.mac_address} now has ${this.formatDuration(minutes)} of internet access`,
          icon: 'wifi',
          timeout: 3000
        })

        this.grantAccessDialog = false
        this.refreshData()
      } catch (error) {
        const errorMsg = error.response?.data?.detail || error.response?.data?.error || 'Failed to grant access'
        this.$q.notify({
          type: 'negative',
          message: 'Failed to Grant Access',
          caption: errorMsg,
          icon: 'error'
        })
      } finally {
        this.grantingAccess = false
      }
    },

    async blockClient(client) {
      this.$q.dialog({
        title: 'Block Device',
        message: `Block ${client.hostname || client.mac_address} from accessing the network? This device will not be able to connect.`,
        cancel: { label: 'Cancel', flat: true },
        ok: { label: 'Block Device', color: 'negative', icon: 'block' },
        persistent: true
      }).onOk(async () => {
        try {
          const token = this.$store.getters['auth/token']
          await this.$api.post(`/api/dashboard/clients/${client.id}/block/`, {}, {
            headers: { Authorization: `Bearer ${token}` }
          })
          this.$q.notify({
            type: 'positive',
            message: 'Device Blocked',
            caption: 'This device can no longer access the network',
            icon: 'block'
          })
          this.refreshData()
        } catch (error) {
          this.$q.notify({
            type: 'negative',
            message: 'Failed to block device',
            caption: error.response?.data?.detail || 'Please try again'
          })
        }
      })
    },

    startAutoRefresh() {
      if (this.refreshInterval) clearInterval(this.refreshInterval)
      if (this.autoRefreshEnabled) {
        this.refreshInterval = setInterval(() => {
          this.refreshData()
        }, 30000)
      }
    }
  },

  watch: {
    autoRefreshEnabled() {
      this.startAutoRefresh()
    }
  },

  mounted() {
    this.refreshData()
    this.fetchRatePlans()
    this.startAutoRefresh()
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

.device-avatar-wrapper {
  position: relative;

  .active-badge {
    position: absolute;
    bottom: -2px;
    right: -2px;
    min-width: 16px;
    min-height: 16px;
    padding: 2px;
  }
}

.brand-badge {
  font-size: 9px;
  font-weight: 600;
  padding: 2px 6px;
  text-transform: uppercase;
}

.device-card {
  position: relative;
  overflow: hidden;
  transition: all 0.2s ease;

  &:hover {
    transform: translateY(-2px);
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
  }

  &.device-card-active {
    border-color: rgba(16, 185, 129, 0.3);
  }
}

.session-indicator {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  height: 3px;
}

.device-info {
  background: #f8fafc;
  border-radius: 10px;
  padding: 12px;
}

.info-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 4px 0;

  .info-label {
    font-size: 12px;
    color: #64748b;
  }

  .info-value {
    font-size: 13px;
    font-weight: 500;
    color: #1e293b;
  }
}

.session-info {
  background: linear-gradient(135deg, rgba(16, 185, 129, 0.08) 0%, rgba(16, 185, 129, 0.04) 100%);
  border-radius: 10px;
  padding: 12px;
  border: 1px solid rgba(16, 185, 129, 0.2);
}

.no-session-info {
  background: #f8fafc;
  border-radius: 10px;
  border: 1px dashed #e2e8f0;
}

.status-chip {
  font-weight: 600;
  font-size: 11px;
  text-transform: uppercase;
}

.empty-state-icon {
  width: 100px;
  height: 100px;
  margin: 0 auto;
  background: linear-gradient(135deg, #f1f5f9 0%, #e2e8f0 100%);
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
}

.session-info-dialog {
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

.device-info-box {
  background: #f8fafc;
  border-radius: 12px;
  padding: 16px;
  border: 1px solid #e2e8f0;
}
</style>
