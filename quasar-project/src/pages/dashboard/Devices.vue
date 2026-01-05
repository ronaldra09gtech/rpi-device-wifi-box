<template>
  <q-page class="q-pa-md q-pa-lg-lg">
    <!-- Page Header -->
    <div class="row items-center q-mb-lg">
      <div class="col">
        <div class="text-h4 text-weight-bold text-grey-9">Devices</div>
        <div class="text-body2 text-grey-6">Manage linked PisoWiFi devices and sync configurations</div>
      </div>
      <div class="col-auto q-gutter-sm">
        <q-btn color="secondary" icon="refresh" label="Ping All" @click="pingAllDevices" :loading="pingingAll" />
        <q-btn color="primary" icon="add" label="Add Device" @click="showAddDeviceDialog" />
      </div>
    </div>

    <!-- Aggregated Stats Cards -->
    <div class="row q-col-gutter-md q-mb-lg">
      <div class="col-12 col-sm-6 col-md-3">
        <q-card class="stat-card bg-primary text-white">
          <q-card-section>
            <div class="stat-icon">
              <q-icon name="devices" size="32px" />
            </div>
            <div class="stat-value">{{ stats.total_devices || 0 }}</div>
            <div class="stat-label">Total Devices</div>
          </q-card-section>
        </q-card>
      </div>
      <div class="col-12 col-sm-6 col-md-3">
        <q-card class="stat-card bg-positive text-white">
          <q-card-section>
            <div class="stat-icon">
              <q-icon name="wifi" size="32px" />
            </div>
            <div class="stat-value">{{ stats.online_devices || 0 }}</div>
            <div class="stat-label">Online</div>
          </q-card-section>
        </q-card>
      </div>
      <div class="col-12 col-sm-6 col-md-3">
        <q-card class="stat-card bg-info text-white">
          <q-card-section>
            <div class="stat-icon">
              <q-icon name="people" size="32px" />
            </div>
            <div class="stat-value">{{ stats.total_active_sessions || 0 }}</div>
            <div class="stat-label">Active Sessions</div>
          </q-card-section>
        </q-card>
      </div>
      <div class="col-12 col-sm-6 col-md-3">
        <q-card class="stat-card bg-warning text-white">
          <q-card-section>
            <div class="stat-icon">
              <q-icon name="payments" size="32px" />
            </div>
            <div class="stat-value">{{ formatCurrency(stats.total_revenue_today) }}</div>
            <div class="stat-label">Total Revenue Today</div>
          </q-card-section>
        </q-card>
      </div>
    </div>

    <!-- Device Groups and Devices -->
    <div class="row q-col-gutter-lg">
      <!-- Device Groups -->
      <div class="col-12 col-md-4">
        <q-card class="modern-card">
          <q-card-section class="row items-center">
            <div class="text-subtitle1 text-weight-bold">Device Groups</div>
            <q-space />
            <q-btn size="sm" color="primary" icon="add" flat round @click="showAddGroupDialog">
              <q-tooltip>Add Group</q-tooltip>
            </q-btn>
          </q-card-section>
          <q-separator />
          <q-list>
            <q-item
              v-for="group in groups"
              :key="group.id"
              clickable
              :active="selectedGroupId === group.id"
              @click="selectGroup(group.id)"
            >
              <q-item-section avatar>
                <q-icon name="folder" color="primary" />
              </q-item-section>
              <q-item-section>
                <q-item-label>{{ group.name }}</q-item-label>
                <q-item-label caption>
                  {{ group.device_count }} devices ({{ group.online_count }} online)
                </q-item-label>
              </q-item-section>
              <q-item-section side>
                <q-btn flat round dense icon="more_vert" @click.stop>
                  <q-menu>
                    <q-list>
                      <q-item clickable v-close-popup @click="editGroup(group)">
                        <q-item-section>Edit</q-item-section>
                      </q-item>
                      <q-item clickable v-close-popup @click="syncGroup(group.id)">
                        <q-item-section>Sync All</q-item-section>
                      </q-item>
                      <q-item clickable v-close-popup @click="deleteGroup(group.id)">
                        <q-item-section class="text-negative">Delete</q-item-section>
                      </q-item>
                    </q-list>
                  </q-menu>
                </q-btn>
              </q-item-section>
            </q-item>
            <q-item
              clickable
              :active="selectedGroupId === null"
              @click="selectGroup(null)"
            >
              <q-item-section avatar>
                <q-icon name="select_all" color="grey" />
              </q-item-section>
              <q-item-section>
                <q-item-label>All Devices</q-item-label>
                <q-item-label caption>{{ linkedDevices.length }} devices</q-item-label>
              </q-item-section>
            </q-item>
          </q-list>
        </q-card>

        <!-- Config Templates -->
        <q-card class="modern-card q-mt-md">
          <q-card-section class="row items-center">
            <div class="text-subtitle1 text-weight-bold">Config Templates</div>
            <q-space />
            <q-btn size="sm" color="primary" icon="add" flat round @click="showCreateTemplateDialog">
              <q-tooltip>Create Template</q-tooltip>
            </q-btn>
          </q-card-section>
          <q-separator />
          <q-list>
            <q-item v-for="template in templates" :key="template.id">
              <q-item-section avatar>
                <q-icon name="description" color="info" />
              </q-item-section>
              <q-item-section>
                <q-item-label>{{ template.name }}</q-item-label>
                <q-item-label caption>{{ template.description || 'No description' }}</q-item-label>
              </q-item-section>
              <q-item-section side>
                <q-btn flat round dense icon="cloud_upload" color="primary" @click="deployTemplate(template)">
                  <q-tooltip>Deploy</q-tooltip>
                </q-btn>
              </q-item-section>
            </q-item>
            <q-item v-if="templates.length === 0">
              <q-item-section class="text-grey-6 text-center">
                No templates yet
              </q-item-section>
            </q-item>
          </q-list>
        </q-card>
      </div>

      <!-- Linked Devices -->
      <div class="col-12 col-md-8">
        <q-card class="modern-card">
          <q-card-section class="row items-center">
            <div class="text-subtitle1 text-weight-bold">
              {{ selectedGroupId ? 'Group Devices' : 'All Linked Devices' }}
            </div>
            <q-space />
            <q-btn-group flat>
              <q-btn flat icon="sync" :loading="syncing" @click="syncSelectedDevices" :disable="selectedDevices.length === 0">
                <q-tooltip>Sync Selected</q-tooltip>
              </q-btn>
            </q-btn-group>
          </q-card-section>
          <q-separator />

          <q-table
            :rows="filteredDevices"
            :columns="deviceColumns"
            row-key="id"
            :loading="loadingDevices"
            flat
            selection="multiple"
            v-model:selected="selectedDevices"
          >
            <template v-slot:body-cell-device_name="props">
              <q-td :props="props">
                <div class="row items-center no-wrap">
                  <q-icon
                    :name="props.row.status === 'online' ? 'wifi' : 'wifi_off'"
                    :color="props.row.status === 'online' ? 'positive' : 'grey'"
                    class="q-mr-sm"
                  />
                  <div>
                    <div class="text-weight-bold">{{ props.row.device_name }}</div>
                    <div class="text-caption text-grey-6">{{ props.row.device_id }}</div>
                  </div>
                </div>
              </q-td>
            </template>

            <template v-slot:body-cell-status="props">
              <q-td :props="props">
                <q-badge
                  :color="getStatusColor(props.row.status)"
                  :label="props.row.status"
                />
              </q-td>
            </template>

            <template v-slot:body-cell-stats="props">
              <q-td :props="props">
                <div class="text-caption">
                  <span class="text-weight-bold">{{ props.row.active_sessions }}</span> sessions
                  <span class="q-mx-xs">|</span>
                  <span class="text-positive text-weight-bold">{{ formatCurrency(props.row.total_revenue_today) }}</span>
                </div>
              </q-td>
            </template>

            <template v-slot:body-cell-last_seen="props">
              <q-td :props="props">
                <div class="text-caption">
                  {{ props.row.last_seen ? formatDate(props.row.last_seen) : 'Never' }}
                </div>
              </q-td>
            </template>

            <template v-slot:body-cell-actions="props">
              <q-td :props="props">
                <q-btn flat round dense icon="sync" color="primary" @click="syncDevice(props.row)" :loading="props.row.syncing">
                  <q-tooltip>Sync Config</q-tooltip>
                </q-btn>
                <q-btn flat round dense icon="refresh" color="info" @click="pingDevice(props.row)" :loading="props.row.pinging">
                  <q-tooltip>Ping</q-tooltip>
                </q-btn>
                <q-btn flat round dense icon="more_vert">
                  <q-menu>
                    <q-list>
                      <q-item clickable v-close-popup @click="viewDeviceDetails(props.row)">
                        <q-item-section>View Details</q-item-section>
                      </q-item>
                      <q-item clickable v-close-popup @click="syncRatesToDevice(props.row)">
                        <q-item-section>Sync Rate Plans</q-item-section>
                      </q-item>
                      <q-item clickable v-close-popup @click="editDevice(props.row)">
                        <q-item-section>Edit</q-item-section>
                      </q-item>
                      <q-item clickable v-close-popup @click="removeDevice(props.row.id)">
                        <q-item-section class="text-negative">Remove</q-item-section>
                      </q-item>
                    </q-list>
                  </q-menu>
                </q-btn>
              </q-td>
            </template>

            <template v-slot:no-data>
              <div class="full-width text-center q-pa-lg text-grey-6">
                <q-icon name="devices" size="48px" class="q-mb-md" />
                <div>No linked devices yet</div>
                <q-btn color="primary" label="Add Device" class="q-mt-md" @click="showAddDeviceDialog" />
              </div>
            </template>
          </q-table>
        </q-card>

        <!-- Sync Logs -->
        <q-card class="modern-card q-mt-md">
          <q-card-section>
            <div class="text-subtitle1 text-weight-bold">Recent Sync Activity</div>
          </q-card-section>
          <q-separator />
          <q-list>
            <q-item v-for="log in syncLogs" :key="log.id">
              <q-item-section avatar>
                <q-icon
                  :name="log.status === 'completed' ? 'check_circle' : log.status === 'failed' ? 'error' : 'sync'"
                  :color="log.status === 'completed' ? 'positive' : log.status === 'failed' ? 'negative' : 'info'"
                />
              </q-item-section>
              <q-item-section>
                <q-item-label>{{ log.sync_type }} sync to {{ log.target_device_name || log.target_group_name || 'Unknown' }}</q-item-label>
                <q-item-label caption>
                  {{ log.items_synced }} items synced
                  <span v-if="log.error_message" class="text-negative"> - {{ log.error_message }}</span>
                </q-item-label>
              </q-item-section>
              <q-item-section side>
                <q-item-label caption>{{ formatDate(log.created_at) }}</q-item-label>
              </q-item-section>
            </q-item>
            <q-item v-if="syncLogs.length === 0">
              <q-item-section class="text-grey-6 text-center">
                No sync activity yet
              </q-item-section>
            </q-item>
          </q-list>
        </q-card>
      </div>
    </div>

    <!-- Add Device Dialog -->
    <q-dialog v-model="deviceDialog">
      <q-card style="min-width: 450px" class="modern-card">
        <q-card-section class="row items-center q-pb-none">
          <div class="text-h6 text-weight-bold">{{ editingDevice ? 'Edit' : 'Add' }} Device</div>
          <q-space />
          <q-btn icon="close" flat round dense v-close-popup />
        </q-card-section>

        <q-card-section class="q-gutter-md">
          <q-input v-model="deviceForm.device_name" outlined dense label="Device Name" />
          <q-input v-model="deviceForm.device_id" outlined dense label="Device ID" :disable="editingDevice" />
          <q-input v-model="deviceForm.device_token" outlined dense label="Device Token" type="password" />
          <q-input v-model="deviceForm.api_url" outlined dense label="API URL" placeholder="http://192.168.1.100" />
          <q-input v-model="deviceForm.ip_address" outlined dense label="IP Address (Optional)" />
          <q-select
            v-model="deviceForm.group_id"
            :options="groupOptions"
            outlined
            dense
            label="Group (Optional)"
            emit-value
            map-options
            clearable
          />
        </q-card-section>

        <q-card-actions align="right" class="q-pa-md">
          <q-btn flat label="Cancel" v-close-popup />
          <q-btn color="primary" :label="editingDevice ? 'Update' : 'Add'" @click="saveDevice" :loading="savingDevice" />
        </q-card-actions>
      </q-card>
    </q-dialog>

    <!-- Add Group Dialog -->
    <q-dialog v-model="groupDialog">
      <q-card style="min-width: 400px" class="modern-card">
        <q-card-section class="row items-center q-pb-none">
          <div class="text-h6 text-weight-bold">{{ editingGroup ? 'Edit' : 'Add' }} Group</div>
          <q-space />
          <q-btn icon="close" flat round dense v-close-popup />
        </q-card-section>

        <q-card-section class="q-gutter-md">
          <q-input v-model="groupForm.name" outlined dense label="Group Name" />
          <q-input v-model="groupForm.description" outlined dense label="Description" type="textarea" rows="2" />

          <div class="text-subtitle2 text-grey-7 q-mt-md">Sync Settings</div>
          <q-toggle v-model="groupForm.sync_rate_plans" label="Sync Rate Plans" />
          <q-toggle v-model="groupForm.sync_bandwidth_settings" label="Sync Bandwidth Settings" />
          <q-toggle v-model="groupForm.sync_qos_settings" label="Sync QoS Settings" />
          <q-toggle v-model="groupForm.sync_content_filter" label="Sync Content Filter" />
        </q-card-section>

        <q-card-actions align="right" class="q-pa-md">
          <q-btn flat label="Cancel" v-close-popup />
          <q-btn color="primary" :label="editingGroup ? 'Update' : 'Create'" @click="saveGroup" :loading="savingGroup" />
        </q-card-actions>
      </q-card>
    </q-dialog>

    <!-- Create Template Dialog -->
    <q-dialog v-model="templateDialog">
      <q-card style="min-width: 400px" class="modern-card">
        <q-card-section class="row items-center q-pb-none">
          <div class="text-h6 text-weight-bold">Create Config Template</div>
          <q-space />
          <q-btn icon="close" flat round dense v-close-popup />
        </q-card-section>

        <q-card-section class="q-gutter-md">
          <q-input v-model="templateForm.name" outlined dense label="Template Name" />
          <q-input v-model="templateForm.description" outlined dense label="Description" type="textarea" rows="2" />
          <div class="text-caption text-grey-6">
            This will create a template from your current device configuration.
          </div>
        </q-card-section>

        <q-card-actions align="right" class="q-pa-md">
          <q-btn flat label="Cancel" v-close-popup />
          <q-btn color="primary" label="Create" @click="createTemplate" :loading="creatingTemplate" />
        </q-card-actions>
      </q-card>
    </q-dialog>
  </q-page>
</template>

<script>
export default {
  name: 'DevicesPage',

  data() {
    return {
      stats: {},
      groups: [],
      linkedDevices: [],
      templates: [],
      syncLogs: [],
      selectedGroupId: null,
      selectedDevices: [],
      loadingDevices: false,
      pingingAll: false,
      syncing: false,

      // Device dialog
      deviceDialog: false,
      editingDevice: null,
      savingDevice: false,
      deviceForm: {
        device_name: '',
        device_id: '',
        device_token: '',
        api_url: '',
        ip_address: '',
        group_id: null
      },

      // Group dialog
      groupDialog: false,
      editingGroup: null,
      savingGroup: false,
      groupForm: {
        name: '',
        description: '',
        sync_rate_plans: true,
        sync_bandwidth_settings: true,
        sync_qos_settings: true,
        sync_content_filter: true
      },

      // Template dialog
      templateDialog: false,
      creatingTemplate: false,
      templateForm: {
        name: '',
        description: ''
      },

      deviceColumns: [
        { name: 'device_name', label: 'Device', field: 'device_name', align: 'left' },
        { name: 'status', label: 'Status', field: 'status', align: 'center' },
        { name: 'stats', label: 'Stats', field: 'active_sessions', align: 'left' },
        { name: 'last_seen', label: 'Last Seen', field: 'last_seen', align: 'left' },
        { name: 'actions', label: 'Actions', field: 'actions', align: 'center' }
      ]
    }
  },

  computed: {
    filteredDevices() {
      if (this.selectedGroupId === null) {
        return this.linkedDevices
      }
      return this.linkedDevices.filter(d => d.group === this.selectedGroupId)
    },

    groupOptions() {
      return [
        { label: 'No Group', value: null },
        ...this.groups.map(g => ({ label: g.name, value: g.id }))
      ]
    }
  },

  methods: {
    async loadStats() {
      try {
        const token = this.$store.getters['auth/token']
        const response = await this.$api.get('/api/dashboard/devices/stats/', {
          headers: { Authorization: `Bearer ${token}` }
        })
        this.stats = response.data
      } catch (error) {
        console.error('Failed to load stats:', error)
      }
    },

    async loadGroups() {
      try {
        const token = this.$store.getters['auth/token']
        const response = await this.$api.get('/api/dashboard/devices/groups/', {
          headers: { Authorization: `Bearer ${token}` }
        })
        this.groups = response.data
      } catch (error) {
        console.error('Failed to load groups:', error)
      }
    },

    async loadDevices() {
      this.loadingDevices = true
      try {
        const token = this.$store.getters['auth/token']
        const response = await this.$api.get('/api/dashboard/devices/linked/', {
          headers: { Authorization: `Bearer ${token}` }
        })
        this.linkedDevices = response.data.map(d => ({ ...d, syncing: false, pinging: false }))
      } catch (error) {
        console.error('Failed to load devices:', error)
      } finally {
        this.loadingDevices = false
      }
    },

    async loadTemplates() {
      try {
        const token = this.$store.getters['auth/token']
        const response = await this.$api.get('/api/dashboard/devices/templates/', {
          headers: { Authorization: `Bearer ${token}` }
        })
        this.templates = response.data
      } catch (error) {
        console.error('Failed to load templates:', error)
      }
    },

    async loadSyncLogs() {
      try {
        const token = this.$store.getters['auth/token']
        const response = await this.$api.get('/api/dashboard/devices/sync-logs/', {
          headers: { Authorization: `Bearer ${token}` }
        })
        this.syncLogs = response.data.slice(0, 10)
      } catch (error) {
        console.error('Failed to load sync logs:', error)
      }
    },

    selectGroup(groupId) {
      this.selectedGroupId = groupId
    },

    getStatusColor(status) {
      const colors = {
        online: 'positive',
        offline: 'grey',
        syncing: 'info',
        error: 'negative'
      }
      return colors[status] || 'grey'
    },

    formatCurrency(value) {
      return new Intl.NumberFormat('en-PH', {
        style: 'currency',
        currency: 'PHP'
      }).format(value || 0)
    },

    formatDate(dateStr) {
      if (!dateStr) return 'N/A'
      return new Date(dateStr).toLocaleString()
    },

    // Device actions
    showAddDeviceDialog() {
      this.editingDevice = null
      this.deviceForm = {
        device_name: '',
        device_id: '',
        device_token: '',
        api_url: '',
        ip_address: '',
        group_id: this.selectedGroupId
      }
      this.deviceDialog = true
    },

    editDevice(device) {
      this.editingDevice = device
      this.deviceForm = { ...device }
      this.deviceDialog = true
    },

    async saveDevice() {
      this.savingDevice = true
      try {
        const token = this.$store.getters['auth/token']
        if (this.editingDevice) {
          await this.$api.put(`/api/dashboard/devices/linked/${this.editingDevice.id}/`, this.deviceForm, {
            headers: { Authorization: `Bearer ${token}` }
          })
          this.$q.notify({ type: 'positive', message: 'Device updated', icon: 'check_circle' })
        } else {
          await this.$api.post('/api/dashboard/devices/linked/', this.deviceForm, {
            headers: { Authorization: `Bearer ${token}` }
          })
          this.$q.notify({ type: 'positive', message: 'Device added', icon: 'check_circle' })
        }
        this.deviceDialog = false
        await this.loadDevices()
        await this.loadStats()
      } catch (error) {
        this.$q.notify({ type: 'negative', message: 'Failed to save device' })
      } finally {
        this.savingDevice = false
      }
    },

    async removeDevice(deviceId) {
      this.$q.dialog({
        title: 'Remove Device',
        message: 'Are you sure you want to remove this device?',
        cancel: true,
        persistent: true
      }).onOk(async () => {
        try {
          const token = this.$store.getters['auth/token']
          await this.$api.delete(`/api/dashboard/devices/linked/${deviceId}/`, {
            headers: { Authorization: `Bearer ${token}` }
          })
          this.$q.notify({ type: 'positive', message: 'Device removed', icon: 'check_circle' })
          await this.loadDevices()
          await this.loadStats()
        } catch (error) {
          this.$q.notify({ type: 'negative', message: 'Failed to remove device' })
        }
      })
    },

    async pingDevice(device) {
      device.pinging = true
      try {
        const token = this.$store.getters['auth/token']
        const response = await this.$api.post(`/api/dashboard/devices/linked/${device.id}/ping/`, {}, {
          headers: { Authorization: `Bearer ${token}` }
        })
        device.status = response.data.is_online ? 'online' : 'offline'
        this.$q.notify({
          type: response.data.is_online ? 'positive' : 'warning',
          message: response.data.is_online ? 'Device is online' : 'Device is offline',
          icon: response.data.is_online ? 'wifi' : 'wifi_off'
        })
        await this.loadDevices()
      } catch (error) {
        this.$q.notify({ type: 'negative', message: 'Failed to ping device' })
      } finally {
        device.pinging = false
      }
    },

    async pingAllDevices() {
      this.pingingAll = true
      try {
        const token = this.$store.getters['auth/token']
        await this.$api.post('/api/dashboard/devices/linked/ping_all/', {}, {
          headers: { Authorization: `Bearer ${token}` }
        })
        this.$q.notify({ type: 'positive', message: 'All devices pinged', icon: 'check_circle' })
        await this.loadDevices()
        await this.loadStats()
      } catch (error) {
        this.$q.notify({ type: 'negative', message: 'Failed to ping devices' })
      } finally {
        this.pingingAll = false
      }
    },

    async syncDevice(device) {
      device.syncing = true
      try {
        const token = this.$store.getters['auth/token']
        await this.$api.post(`/api/dashboard/devices/linked/${device.id}/sync_config/`, {}, {
          headers: { Authorization: `Bearer ${token}` }
        })
        this.$q.notify({ type: 'positive', message: 'Config synced', icon: 'check_circle' })
        await this.loadSyncLogs()
      } catch (error) {
        this.$q.notify({ type: 'negative', message: 'Failed to sync config' })
      } finally {
        device.syncing = false
      }
    },

    async syncRatesToDevice(device) {
      try {
        const token = this.$store.getters['auth/token']
        await this.$api.post(`/api/dashboard/devices/linked/${device.id}/sync_rates/`, {}, {
          headers: { Authorization: `Bearer ${token}` }
        })
        this.$q.notify({ type: 'positive', message: 'Rate plans synced', icon: 'check_circle' })
        await this.loadSyncLogs()
      } catch (error) {
        this.$q.notify({ type: 'negative', message: 'Failed to sync rate plans' })
      }
    },

    async syncSelectedDevices() {
      if (this.selectedDevices.length === 0) return
      this.syncing = true
      try {
        for (const device of this.selectedDevices) {
          await this.syncDevice(device)
        }
        this.$q.notify({ type: 'positive', message: 'Selected devices synced', icon: 'check_circle' })
      } finally {
        this.syncing = false
        this.selectedDevices = []
      }
    },

    viewDeviceDetails(device) {
      // Could open a dialog with more details
      this.$q.notify({ type: 'info', message: `Device: ${device.device_name} (${device.wifi_ssid || 'N/A'})` })
    },

    // Group actions
    showAddGroupDialog() {
      this.editingGroup = null
      this.groupForm = {
        name: '',
        description: '',
        sync_rate_plans: true,
        sync_bandwidth_settings: true,
        sync_qos_settings: true,
        sync_content_filter: true
      }
      this.groupDialog = true
    },

    editGroup(group) {
      this.editingGroup = group
      this.groupForm = { ...group }
      this.groupDialog = true
    },

    async saveGroup() {
      this.savingGroup = true
      try {
        const token = this.$store.getters['auth/token']
        if (this.editingGroup) {
          await this.$api.put(`/api/dashboard/devices/groups/${this.editingGroup.id}/`, this.groupForm, {
            headers: { Authorization: `Bearer ${token}` }
          })
          this.$q.notify({ type: 'positive', message: 'Group updated', icon: 'check_circle' })
        } else {
          await this.$api.post('/api/dashboard/devices/groups/', this.groupForm, {
            headers: { Authorization: `Bearer ${token}` }
          })
          this.$q.notify({ type: 'positive', message: 'Group created', icon: 'check_circle' })
        }
        this.groupDialog = false
        await this.loadGroups()
      } catch (error) {
        this.$q.notify({ type: 'negative', message: 'Failed to save group' })
      } finally {
        this.savingGroup = false
      }
    },

    async deleteGroup(groupId) {
      this.$q.dialog({
        title: 'Delete Group',
        message: 'Are you sure you want to delete this group? Devices will not be removed.',
        cancel: true,
        persistent: true
      }).onOk(async () => {
        try {
          const token = this.$store.getters['auth/token']
          await this.$api.delete(`/api/dashboard/devices/groups/${groupId}/`, {
            headers: { Authorization: `Bearer ${token}` }
          })
          this.$q.notify({ type: 'positive', message: 'Group deleted', icon: 'check_circle' })
          if (this.selectedGroupId === groupId) {
            this.selectedGroupId = null
          }
          await this.loadGroups()
        } catch (error) {
          this.$q.notify({ type: 'negative', message: 'Failed to delete group' })
        }
      })
    },

    async syncGroup(groupId) {
      try {
        const token = this.$store.getters['auth/token']
        await this.$api.post(`/api/dashboard/devices/groups/${groupId}/sync_config/`, {}, {
          headers: { Authorization: `Bearer ${token}` }
        })
        this.$q.notify({ type: 'positive', message: 'Group sync initiated', icon: 'check_circle' })
        await this.loadSyncLogs()
      } catch (error) {
        this.$q.notify({ type: 'negative', message: 'Failed to sync group' })
      }
    },

    // Template actions
    showCreateTemplateDialog() {
      this.templateForm = { name: '', description: '' }
      this.templateDialog = true
    },

    async createTemplate() {
      this.creatingTemplate = true
      try {
        const token = this.$store.getters['auth/token']
        await this.$api.post('/api/dashboard/devices/templates/create_from_current/', this.templateForm, {
          headers: { Authorization: `Bearer ${token}` }
        })
        this.$q.notify({ type: 'positive', message: 'Template created', icon: 'check_circle' })
        this.templateDialog = false
        await this.loadTemplates()
      } catch (error) {
        this.$q.notify({ type: 'negative', message: 'Failed to create template' })
      } finally {
        this.creatingTemplate = false
      }
    },

    deployTemplate(template) {
      this.$q.dialog({
        title: 'Deploy Template',
        message: `Deploy "${template.name}" to selected devices or group?`,
        options: {
          type: 'radio',
          model: 'group',
          items: [
            { label: 'Selected Devices', value: 'selected' },
            { label: `Current Group (${this.selectedGroupId ? this.groups.find(g => g.id === this.selectedGroupId)?.name : 'All'})`, value: 'group' }
          ]
        },
        cancel: true,
        persistent: true
      }).onOk(async (choice) => {
        try {
          const token = this.$store.getters['auth/token']
          const payload = { template_id: template.id }

          if (choice === 'selected' && this.selectedDevices.length > 0) {
            payload.device_ids = this.selectedDevices.map(d => d.device_id)
          } else if (this.selectedGroupId) {
            payload.group_id = this.selectedGroupId
          }

          await this.$api.post(`/api/dashboard/devices/templates/${template.id}/deploy/`, payload, {
            headers: { Authorization: `Bearer ${token}` }
          })
          this.$q.notify({ type: 'positive', message: 'Template deployment initiated', icon: 'check_circle' })
          await this.loadSyncLogs()
        } catch (error) {
          this.$q.notify({ type: 'negative', message: 'Failed to deploy template' })
        }
      })
    }
  },

  mounted() {
    this.loadStats()
    this.loadGroups()
    this.loadDevices()
    this.loadTemplates()
    this.loadSyncLogs()
  }
}
</script>

<style lang="scss" scoped>
.modern-card {
  border-radius: 16px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.08);
  border: 1px solid rgba(0, 0, 0, 0.05);
}

.stat-card {
  border-radius: 16px;
  position: relative;
  overflow: hidden;

  .stat-icon {
    position: absolute;
    top: 16px;
    right: 16px;
    opacity: 0.3;
  }

  .stat-value {
    font-size: 28px;
    font-weight: 700;
    line-height: 1.2;
  }

  .stat-label {
    font-size: 13px;
    opacity: 0.9;
    margin-top: 4px;
  }
}
</style>
