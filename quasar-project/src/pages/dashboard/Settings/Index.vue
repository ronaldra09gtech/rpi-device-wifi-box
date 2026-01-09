<template>
  <q-page class="q-pa-md q-pa-lg-lg">
    <!-- Page Header -->
    <div class="row items-center q-mb-lg">
      <div class="col">
        <div class="text-h4 text-weight-bold text-grey-9">Settings</div>
        <div class="text-body2 text-grey-6">Configure your PesoWiFi Box device and manage rate plans</div>
      </div>
    </div>

    <!-- Unsaved Changes Banner -->
    <q-banner v-if="hasUnsavedChanges" class="bg-warning-1 text-warning-9 q-mb-md unsaved-banner" rounded>
      <template v-slot:avatar>
        <q-icon name="warning" color="warning" />
      </template>
      <div class="text-body2">You have unsaved changes</div>
      <template v-slot:action>
        <q-btn flat color="warning" label="Discard" @click="discardChanges" />
        <q-btn color="warning" label="Save" @click="saveConfig" :loading="saving" />
      </template>
    </q-banner>

    <!-- Settings Tabs -->
    <q-card class="modern-card">
      <q-tabs
        v-model="activeTab"
        dense
        class="text-grey-7 settings-tabs"
        active-color="primary"
        indicator-color="primary"
        align="left"
        narrow-indicator
        mobile-arrows
        outside-arrows
      >
        <q-tab name="device" label="Device" icon="devices" />
        <q-tab name="wifi" label="WiFi" icon="wifi" />
        <q-tab name="network" label="Network" icon="lan" />
        <q-tab name="qos" label="QoS" icon="speed" />
        <q-tab name="filter" label="Content Filter" icon="filter_list" />
        <q-tab name="maintenance" label="Maintenance" icon="build" />
        <q-tab name="account" label="Account" icon="person" />
        <q-tab name="remote" label="Remote" icon="cloud" />
        <q-tab name="plans" label="Rate Plans" icon="local_offer" />
      </q-tabs>

      <q-separator />

      <q-tab-panels v-model="activeTab" animated class="bg-transparent">
        <!-- Device Tab -->
        <q-tab-panel name="device">
          <div class="row q-col-gutter-lg">
            <div class="col-12 col-md-6">
              <div class="text-subtitle1 text-weight-bold text-grey-9 q-mb-md">Device Information</div>
              <div class="settings-form">
                <div class="setting-item">
                  <div class="text-caption text-grey-7 q-mb-xs">Device ID</div>
                  <q-input
                    v-model="config.device_id"
                    outlined
                    dense
                    readonly
                    class="modern-input"
                    aria-label="Device ID (read-only)"
                    hint="Auto-generated device identifier"
                  >
                    <template v-slot:append>
                      <q-icon name="lock" color="grey-5" />
                      <q-tooltip>This field cannot be modified</q-tooltip>
                    </template>
                  </q-input>
                </div>
                <div class="setting-item">
                  <div class="text-caption text-grey-7 q-mb-xs">Device Name <span class="text-negative">*</span></div>
                  <q-input
                    v-model="config.device_name"
                    outlined
                    dense
                    class="modern-input"
                    :rules="[val => !!val || 'Device name is required', val => val.length <= 50 || 'Max 50 characters']"
                    aria-label="Device name"
                    aria-required="true"
                    lazy-rules
                  />
                </div>
                <div class="setting-item">
                  <div class="text-caption text-grey-7 q-mb-xs">Owner Name</div>
                  <q-input
                    v-model="config.owner_name"
                    outlined
                    dense
                    class="modern-input"
                    :rules="[val => !val || val.length <= 100 || 'Max 100 characters']"
                    aria-label="Owner name"
                    lazy-rules
                  />
                </div>
                <div class="setting-item">
                  <div class="text-caption text-grey-7 q-mb-xs">Contact Number</div>
                  <q-input
                    v-model="config.owner_contact"
                    outlined
                    dense
                    class="modern-input"
                    mask="###########"
                    :rules="[val => !val || val.length >= 10 || 'Enter a valid phone number']"
                    aria-label="Contact number"
                    hint="e.g., 09123456789"
                    lazy-rules
                  />
                </div>
                <div class="setting-item">
                  <div class="text-caption text-grey-7 q-mb-xs">Business Name</div>
                  <q-input
                    v-model="config.business_name"
                    outlined
                    dense
                    class="modern-input"
                    :rules="[val => !val || val.length <= 100 || 'Max 100 characters']"
                    aria-label="Business name"
                    lazy-rules
                  />
                </div>
              </div>
            </div>
            <div class="col-12 col-md-6">
              <div class="text-subtitle1 text-weight-bold text-grey-9 q-mb-md">Operational Settings</div>
              <div class="settings-form">
                <div class="setting-item">
                  <div class="text-caption text-grey-7 q-mb-xs">Max Clients <span class="text-negative">*</span></div>
                  <q-input
                    v-model.number="config.max_clients"
                    type="number"
                    outlined
                    dense
                    class="modern-input"
                    :rules="[val => val > 0 || 'Must be at least 1', val => val <= 100 || 'Maximum 100 clients']"
                    aria-label="Maximum number of clients"
                    hint="Recommended: 10-30 clients"
                    lazy-rules
                  >
                    <template v-slot:append>
                      <q-icon name="info" color="grey-5" class="cursor-pointer">
                        <q-tooltip>Maximum number of simultaneous WiFi connections</q-tooltip>
                      </q-icon>
                    </template>
                  </q-input>
                </div>
                <div class="setting-item">
                  <div class="text-caption text-grey-7 q-mb-xs">Bandwidth Limit (Mbps) <span class="text-negative">*</span></div>
                  <q-input
                    v-model.number="config.bandwidth_limit_mbps"
                    type="number"
                    step="0.5"
                    outlined
                    dense
                    class="modern-input"
                    :rules="[val => val >= 0.5 || 'Minimum 0.5 Mbps', val => val <= 100 || 'Maximum 100 Mbps']"
                    aria-label="Bandwidth limit per client"
                    hint="Per-client speed limit"
                    lazy-rules
                  >
                    <template v-slot:append>
                      <q-icon name="info" color="grey-5" class="cursor-pointer">
                        <q-tooltip>Speed limit for each connected client</q-tooltip>
                      </q-icon>
                    </template>
                  </q-input>
                </div>
                <div class="setting-item">
                  <div class="text-caption text-grey-7 q-mb-xs">Idle Timeout (minutes) <span class="text-negative">*</span></div>
                  <q-input
                    v-model.number="config.idle_timeout_minutes"
                    type="number"
                    outlined
                    dense
                    class="modern-input"
                    :rules="[val => val >= 1 || 'Minimum 1 minute', val => val <= 60 || 'Maximum 60 minutes']"
                    aria-label="Idle timeout in minutes"
                    hint="Disconnect idle clients after this time"
                    lazy-rules
                  >
                    <template v-slot:append>
                      <q-icon name="info" color="grey-5" class="cursor-pointer">
                        <q-tooltip>Automatically disconnect inactive clients</q-tooltip>
                      </q-icon>
                    </template>
                  </q-input>
                </div>
              </div>
            </div>
          </div>
          <div class="q-mt-lg">
            <q-btn color="primary" label="Save Device Settings" icon="save" @click="saveConfig" :loading="saving" class="btn-modern" />
          </div>
        </q-tab-panel>

        <!-- WiFi Tab -->
        <q-tab-panel name="wifi">
          <div class="row q-col-gutter-lg">
            <div class="col-12 col-md-6">
              <div class="text-subtitle1 text-weight-bold text-grey-9 q-mb-md">Access Point Settings</div>
              <div class="settings-form">
                <div class="setting-item">
                  <div class="text-caption text-grey-7 q-mb-xs">SSID (Network Name) <span class="text-negative">*</span></div>
                  <q-input
                    v-model="config.wifi_ssid"
                    outlined
                    dense
                    class="modern-input"
                    :rules="[
                      val => !!val || 'SSID is required',
                      val => val.length >= 2 || 'Minimum 2 characters',
                      val => val.length <= 32 || 'Maximum 32 characters'
                    ]"
                    aria-label="WiFi network name"
                    aria-required="true"
                    lazy-rules
                  >
                    <template v-slot:prepend>
                      <q-icon name="wifi" color="grey-6" />
                    </template>
                  </q-input>
                </div>
                <div class="setting-item">
                  <div class="toggle-setting">
                    <q-toggle
                      v-model="config.wifi_password_enabled"
                      aria-label="Toggle WiFi password protection"
                      color="primary"
                      keep-color
                    />
                    <div class="toggle-label">
                      <div class="text-body2 text-weight-medium">Password Protection</div>
                      <div class="text-caption" :class="config.wifi_password_enabled ? 'text-positive' : 'text-warning'">
                        <q-icon :name="config.wifi_password_enabled ? 'lock' : 'lock_open'" size="14px" class="q-mr-xs" />
                        {{ config.wifi_password_enabled ? 'Network is SECURED with WPA2 password' : 'Network is OPEN - no password required' }}
                      </div>
                    </div>
                  </div>
                </div>
                <div class="setting-item" v-if="config.wifi_password_enabled">
                  <div class="text-caption text-grey-7 q-mb-xs">Password <span class="text-negative">*</span></div>
                  <q-input
                    v-model="config.wifi_password"
                    :type="showPassword ? 'text' : 'password'"
                    outlined
                    dense
                    class="modern-input"
                    :rules="[
                      val => !!val || 'Password is required when protection is enabled',
                      val => !val || val.length >= 8 || 'Minimum 8 characters for WPA2',
                      val => !val || val.length <= 63 || 'Maximum 63 characters'
                    ]"
                    aria-label="WiFi password"
                    hint="WPA2 password (8-63 characters)"
                    lazy-rules
                  >
                    <template v-slot:prepend>
                      <q-icon name="lock" color="grey-6" />
                    </template>
                    <template v-slot:append>
                      <q-btn
                        flat
                        round
                        dense
                        :icon="showPassword ? 'visibility_off' : 'visibility'"
                        :color="showPassword ? 'primary' : 'grey-6'"
                        @click="showPassword = !showPassword"
                        :aria-label="showPassword ? 'Hide password' : 'Show password'"
                        tabindex="0"
                      >
                        <q-tooltip>{{ showPassword ? 'Hide password' : 'Show password' }}</q-tooltip>
                      </q-btn>
                    </template>
                  </q-input>
                </div>
                <div class="setting-item">
                  <div class="text-caption text-grey-7 q-mb-xs">Channel <span class="text-negative">*</span></div>
                  <q-select
                    v-model="config.wifi_channel"
                    :options="channelOptions"
                    emit-value
                    map-options
                    outlined
                    dense
                    class="modern-input"
                    aria-label="WiFi channel"
                    hint="Channels 1, 6, 11 are recommended"
                  >
                    <template v-slot:append>
                      <q-icon name="info" color="grey-5" class="cursor-pointer">
                        <q-tooltip>Non-overlapping channels: 1, 6, 11</q-tooltip>
                      </q-icon>
                    </template>
                  </q-select>
                </div>
                <div class="setting-item">
                  <div class="toggle-setting">
                    <q-toggle
                      v-model="config.wifi_hidden"
                      aria-label="Toggle hidden network"
                      color="primary"
                      keep-color
                    />
                    <div class="toggle-label">
                      <div class="text-body2 text-weight-medium">Hide SSID (Hidden Network)</div>
                      <div class="text-caption" :class="config.wifi_hidden ? 'text-primary' : 'text-grey-6'">
                        <q-icon :name="config.wifi_hidden ? 'visibility_off' : 'visibility'" size="14px" class="q-mr-xs" />
                        {{ config.wifi_hidden ? 'Network is HIDDEN - will not appear in WiFi scans' : 'Network is VISIBLE to all devices' }}
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </div>
            <div class="col-12 col-md-6">
              <div class="wifi-info-card">
                <q-icon name="info" size="24px" color="info" class="q-mb-md" />
                <div class="text-subtitle2 text-weight-bold q-mb-sm">WiFi Settings Info</div>
                <p class="text-body2 text-grey-7">
                  Changing WiFi settings will require restarting the access point.
                  All connected clients will be temporarily disconnected.
                </p>
                <p class="text-body2 text-grey-7">
                  <strong>Recommended:</strong> Use channels 1, 6, or 11 for best performance
                  in most environments.
                </p>
              </div>

              <div v-if="!config.wifi_password_enabled" class="wifi-warning-card q-mt-md">
                <q-icon name="warning" size="24px" color="warning" class="q-mb-md" />
                <div class="text-subtitle2 text-weight-bold q-mb-sm">Open Network Warning</div>
                <p class="text-body2 text-grey-8">
                  <strong>Security Risk:</strong> An open network allows anyone to connect without a password.
                  This is suitable for public hotspots but may pose security risks.
                </p>
              </div>
            </div>
          </div>
          <div class="q-mt-lg q-gutter-sm">
            <q-btn color="primary" label="Save WiFi Settings" icon="save" @click="saveConfig" :loading="saving" class="btn-modern" />
            <q-btn color="warning" label="Apply & Restart WiFi" icon="restart_alt" @click="handleApplyWifi" :loading="applying" class="btn-modern" />
          </div>
        </q-tab-panel>

        <!-- Network Tab -->
        <q-tab-panel name="network">
          <div class="row q-col-gutter-lg">
            <div class="col-12 col-md-6">
              <div class="text-subtitle1 text-weight-bold text-grey-9 q-mb-md">Network Configuration</div>
              <div class="settings-form">
                <div class="setting-item">
                  <div class="text-caption text-grey-7 q-mb-xs">Portal IP Address <span class="text-negative">*</span></div>
                  <q-input
                    v-model="config.portal_ip"
                    outlined
                    dense
                    class="modern-input"
                    :rules="[val => !!val || 'Portal IP is required', val => isValidIP(val) || 'Enter a valid IP address']"
                    aria-label="Captive portal IP address"
                    hint="Default: 10.0.0.1"
                    lazy-rules
                  >
                    <template v-slot:append>
                      <q-icon name="info" color="grey-5" class="cursor-pointer">
                        <q-tooltip>IP address for the captive portal page</q-tooltip>
                      </q-icon>
                    </template>
                  </q-input>
                </div>
                <div class="setting-item">
                  <div class="text-caption text-grey-7 q-mb-xs">DHCP Range Start <span class="text-negative">*</span></div>
                  <q-input
                    v-model="config.dhcp_start"
                    outlined
                    dense
                    class="modern-input"
                    :rules="[val => !!val || 'DHCP start is required', val => isValidIP(val) || 'Enter a valid IP address']"
                    aria-label="DHCP range start IP"
                    hint="First IP to assign to clients"
                    lazy-rules
                  />
                </div>
                <div class="setting-item">
                  <div class="text-caption text-grey-7 q-mb-xs">DHCP Range End <span class="text-negative">*</span></div>
                  <q-input
                    v-model="config.dhcp_end"
                    outlined
                    dense
                    class="modern-input"
                    :rules="[val => !!val || 'DHCP end is required', val => isValidIP(val) || 'Enter a valid IP address']"
                    aria-label="DHCP range end IP"
                    hint="Last IP to assign to clients"
                    lazy-rules
                  />
                </div>
              </div>
            </div>
            <div class="col-12 col-md-6">
              <div class="network-status-card">
                <div class="text-subtitle2 text-weight-bold q-mb-md">Network Status</div>
                <div class="status-row">
                  <span class="status-label">Access Point</span>
                  <q-badge color="positive" label="Online" />
                </div>
                <div class="status-row">
                  <span class="status-label">DHCP Server</span>
                  <q-badge color="positive" label="Running" />
                </div>
                <div class="status-row">
                  <span class="status-label">Portal IP</span>
                  <span class="status-value">{{ config.portal_ip || '10.0.0.1' }}</span>
                </div>
              </div>
            </div>
          </div>
          <div class="q-mt-lg">
            <q-btn color="primary" label="Save Network Settings" icon="save" @click="saveConfig" :loading="saving" class="btn-modern" />
          </div>
        </q-tab-panel>

        <!-- QoS Tab -->
        <q-tab-panel name="qos">
          <div class="row q-col-gutter-lg">
            <div class="col-12 col-md-6">
              <div class="text-subtitle1 text-weight-bold text-grey-9 q-mb-md">Quality of Service (Anti-Lag)</div>
              <div class="settings-form">
                <div class="setting-item">
                  <q-toggle
                    v-model="config.qos_enabled"
                    label="Enable QoS Traffic Management"
                    aria-label="Toggle QoS"
                  />
                  <div class="text-caption text-grey-6 q-mt-xs">
                    Prioritize important traffic to reduce lag
                  </div>
                </div>

                <q-separator class="q-my-md" />

                <div class="text-subtitle2 text-weight-bold text-grey-8 q-mb-sm">Traffic Priorities</div>

                <div class="setting-item">
                  <q-toggle
                    v-model="config.qos_gaming_priority"
                    label="Gaming Traffic Priority"
                    :disable="!config.qos_enabled"
                  />
                  <div class="text-caption text-grey-6">
                    Prioritize Mobile Legends, PUBG, Call of Duty, etc.
                  </div>
                </div>

                <div class="setting-item">
                  <q-toggle
                    v-model="config.qos_video_priority"
                    label="Video Streaming Priority"
                    :disable="!config.qos_enabled"
                  />
                  <div class="text-caption text-grey-6">
                    Prioritize YouTube, Netflix, TikTok, etc.
                  </div>
                </div>

                <div class="setting-item">
                  <q-toggle
                    v-model="config.qos_voip_priority"
                    label="VoIP/Video Call Priority"
                    :disable="!config.qos_enabled"
                  />
                  <div class="text-caption text-grey-6">
                    Prioritize Messenger, WhatsApp, Zoom calls
                  </div>
                </div>
              </div>
            </div>
            <div class="col-12 col-md-6">
              <div class="qos-info-card">
                <q-icon name="speed" size="32px" color="primary" class="q-mb-md" />
                <div class="text-subtitle2 text-weight-bold q-mb-sm">About QoS</div>
                <p class="text-body2 text-grey-7">
                  QoS (Quality of Service) prioritizes certain types of internet traffic
                  to ensure smooth performance for time-sensitive applications.
                </p>
                <p class="text-body2 text-grey-7">
                  <strong>Gaming:</strong> Reduces ping/latency for online games
                </p>
                <p class="text-body2 text-grey-7">
                  <strong>Video:</strong> Reduces buffering for streaming
                </p>
                <p class="text-body2 text-grey-7 q-mb-none">
                  <strong>VoIP:</strong> Ensures clear voice/video calls
                </p>
              </div>
            </div>
          </div>

          <q-separator class="q-my-lg" />

          <!-- Load Balancing Section -->
          <div class="row q-col-gutter-lg">
            <div class="col-12 col-md-6">
              <div class="text-subtitle1 text-weight-bold text-grey-9 q-mb-md">Load Balancing</div>
              <div class="settings-form">
                <div class="setting-item">
                  <div class="toggle-setting">
                    <q-toggle
                      v-model="config.load_balancing_enabled"
                      aria-label="Toggle load balancing"
                      color="primary"
                      keep-color
                    />
                    <div class="toggle-label">
                      <div class="text-body2 text-weight-medium">Enable Load Balancing</div>
                      <div class="text-caption" :class="config.load_balancing_enabled ? 'text-positive' : 'text-grey-6'">
                        <q-icon :name="config.load_balancing_enabled ? 'balance' : 'block'" size="14px" class="q-mr-xs" />
                        {{ config.load_balancing_enabled ? 'Bandwidth is distributed equally among active clients' : 'Load balancing is disabled' }}
                      </div>
                    </div>
                  </div>
                </div>

                <div class="setting-item" v-if="config.load_balancing_enabled">
                  <div class="toggle-setting">
                    <q-toggle
                      v-model="config.speedtest_auto_enabled"
                      aria-label="Toggle auto speedtest"
                      color="primary"
                      keep-color
                    />
                    <div class="toggle-label">
                      <div class="text-body2 text-weight-medium">Auto Speedtest</div>
                      <div class="text-caption text-grey-6">
                        Automatically detect bandwidth every hour
                      </div>
                    </div>
                  </div>
                </div>

                <div v-if="config.load_balancing_enabled" class="speedtest-results q-mt-md">
                  <div class="text-caption text-weight-bold text-grey-7 q-mb-sm">
                    <q-icon name="speed" size="16px" class="q-mr-xs" />
                    Current Bandwidth (from Speedtest)
                  </div>
                  <div class="speedtest-stats">
                    <div class="stat-item">
                      <q-icon name="download" color="positive" size="20px" />
                      <div class="stat-value text-positive">{{ config.speedtest_last_download || config.source_bandwidth_mbps || '—' }}</div>
                      <div class="stat-label">Download Mbps</div>
                    </div>
                    <div class="stat-item">
                      <q-icon name="upload" color="info" size="20px" />
                      <div class="stat-value text-info">{{ config.speedtest_last_upload || '—' }}</div>
                      <div class="stat-label">Upload Mbps</div>
                    </div>
                    <div class="stat-item">
                      <q-icon name="timer" color="warning" size="20px" />
                      <div class="stat-value text-warning">{{ config.speedtest_last_ping || '—' }}</div>
                      <div class="stat-label">Ping ms</div>
                    </div>
                  </div>
                  <div class="text-caption text-grey-5 q-mt-sm" v-if="config.speedtest_last_run">
                    Last test: {{ formatSpeedtestTime(config.speedtest_last_run) }}
                    <span v-if="config.speedtest_server"> | {{ config.speedtest_server }}</span>
                  </div>
                  <div class="q-mt-md">
                    <q-btn
                      color="primary"
                      icon="speed"
                      label="Run Speedtest Now"
                      :loading="runningSpeedtest"
                      @click="handleRunSpeedtest"
                      size="sm"
                      class="btn-modern"
                    />
                  </div>
                </div>

                <div v-if="config.load_balancing_enabled" class="load-balance-preview q-mt-md">
                  <div class="text-caption text-grey-7 q-mb-sm">Speed Distribution Preview</div>
                  <div class="preview-grid">
                    <div class="preview-item">
                      <div class="preview-value">{{ config.speedtest_last_download || config.source_bandwidth_mbps || 20 }} Mbps</div>
                      <div class="preview-label">Total Bandwidth</div>
                    </div>
                    <div class="preview-item">
                      <div class="preview-value">÷</div>
                      <div class="preview-label">&nbsp;</div>
                    </div>
                    <div class="preview-item">
                      <div class="preview-value">{{ activeClientCount || 1 }}</div>
                      <div class="preview-label">Active Clients</div>
                    </div>
                    <div class="preview-item">
                      <div class="preview-value">=</div>
                      <div class="preview-label">&nbsp;</div>
                    </div>
                    <div class="preview-item highlight">
                      <div class="preview-value">{{ calculatePerClientSpeed }} Mbps</div>
                      <div class="preview-label">Per Client</div>
                    </div>
                  </div>
                </div>
              </div>
            </div>
            <div class="col-12 col-md-6">
              <div class="load-balance-info-card">
                <q-icon name="balance" size="32px" color="info" class="q-mb-md" />
                <div class="text-subtitle2 text-weight-bold q-mb-sm">About Load Balancing</div>
                <p class="text-body2 text-grey-7">
                  Load balancing ensures fair bandwidth distribution among all active clients
                  with valid time sessions.
                </p>
                <p class="text-body2 text-grey-7">
                  <strong>How it works:</strong> The total bandwidth from eth0 is divided equally
                  among all connected clients with active time remaining.
                </p>
                <p class="text-body2 text-grey-7">
                  <strong>Dynamic Bandwidth:</strong> When auto speedtest is enabled, the system
                  runs a speedtest every hour to detect actual available bandwidth.
                </p>
                <p class="text-body2 text-grey-7 q-mb-none">
                  <strong>Example:</strong> 20 Mbps ÷ 4 active clients = 5 Mbps per client
                </p>
              </div>
            </div>
          </div>

          <div class="q-mt-lg">
            <q-btn color="primary" label="Save QoS Settings" icon="save" @click="saveConfig" :loading="saving" class="btn-modern" />
          </div>
        </q-tab-panel>

        <!-- Content Filter Tab -->
        <q-tab-panel name="filter">
          <div class="row q-col-gutter-lg">
            <div class="col-12 col-md-6">
              <div class="text-subtitle1 text-weight-bold text-grey-9 q-mb-md">Content Filtering</div>
              <div class="settings-form">
                <div class="setting-item">
                  <q-toggle
                    v-model="config.content_filter_enabled"
                    label="Enable Content Filtering"
                    aria-label="Toggle content filtering"
                  />
                  <div class="text-caption text-grey-6 q-mt-xs">
                    Block access to specific website categories
                  </div>
                </div>

                <q-separator class="q-my-md" />

                <div class="text-subtitle2 text-weight-bold text-grey-8 q-mb-sm">Block Categories</div>

                <div class="setting-item">
                  <q-toggle
                    v-model="config.block_adult_content"
                    label="Adult Content"
                    :disable="!config.content_filter_enabled"
                    color="negative"
                  />
                  <div class="text-caption text-grey-6">
                    Block pornographic and adult websites
                  </div>
                </div>

                <div class="setting-item">
                  <q-toggle
                    v-model="config.block_gambling"
                    label="Gambling Sites"
                    :disable="!config.content_filter_enabled"
                    color="warning"
                  />
                  <div class="text-caption text-grey-6">
                    Block online gambling and betting sites
                  </div>
                </div>

                <div class="setting-item">
                  <q-toggle
                    v-model="config.block_social_media"
                    label="Social Media"
                    :disable="!config.content_filter_enabled"
                    color="info"
                  />
                  <div class="text-caption text-grey-6">
                    Block Facebook, TikTok, Instagram, etc.
                  </div>
                </div>
              </div>
            </div>
            <div class="col-12 col-md-6">
              <div class="text-subtitle1 text-weight-bold text-grey-9 q-mb-md">Custom Blocked Domains</div>
              <q-input
                v-model="config.custom_blocked_domains"
                type="textarea"
                outlined
                :disable="!config.content_filter_enabled"
                rows="8"
                class="modern-input"
                placeholder="example.com&#10;another-site.com&#10;# Comments start with #"
                hint="Enter one domain per line. Enable Content Filtering to edit."
                :readonly="!config.content_filter_enabled"
              />
              <div v-if="!config.content_filter_enabled" class="text-caption text-warning q-mt-sm">
                <q-icon name="info" size="14px" class="q-mr-xs" />
                Enable Content Filtering above to add custom blocked domains
              </div>
            </div>
          </div>
          <div class="q-mt-lg">
            <q-btn color="primary" label="Save Filter Settings" icon="save" @click="saveConfig" :loading="saving" class="btn-modern" />
          </div>
        </q-tab-panel>

        <!-- Maintenance Tab -->
        <q-tab-panel name="maintenance">
          <div class="row q-col-gutter-lg">
            <div class="col-12 col-md-6">
              <div class="text-subtitle1 text-weight-bold text-grey-9 q-mb-md">Scheduled Maintenance</div>
              <div class="settings-form">
                <div class="setting-item">
                  <q-toggle
                    v-model="config.auto_reboot_enabled"
                    label="Daily Automatic Reboot"
                  />
                  <div class="text-caption text-grey-6 q-mt-xs">
                    Restart device daily at a specified time
                  </div>
                </div>

                <div v-if="config.auto_reboot_enabled" class="setting-item q-mt-md">
                  <div class="text-caption text-grey-7 q-mb-xs">Reboot Time</div>
                  <q-input
                    v-model="config.auto_reboot_time"
                    type="time"
                    outlined
                    dense
                    class="modern-input"
                    style="max-width: 200px;"
                  />
                </div>

                <q-separator class="q-my-md" />

                <div class="setting-item">
                  <q-toggle
                    v-model="config.operating_hours_enabled"
                    label="Operating Hours"
                  />
                  <div class="text-caption text-grey-6 q-mt-xs">
                    Automatically enable/disable WiFi during specific hours
                  </div>
                </div>

                <div v-if="config.operating_hours_enabled" class="row q-col-gutter-md q-mt-md">
                  <div class="col-6">
                    <div class="text-caption text-grey-7 q-mb-xs">Start Time</div>
                    <q-input
                      v-model="config.operating_start_time"
                      type="time"
                      outlined
                      dense
                      class="modern-input"
                    />
                  </div>
                  <div class="col-6">
                    <div class="text-caption text-grey-7 q-mb-xs">End Time</div>
                    <q-input
                      v-model="config.operating_end_time"
                      type="time"
                      outlined
                      dense
                      class="modern-input"
                    />
                  </div>
                </div>
              </div>

              <div class="q-mt-lg">
                <q-btn color="primary" label="Save Schedule" icon="save" @click="saveConfig" :loading="saving" class="btn-modern" />
              </div>
            </div>
            <div class="col-12 col-md-6">
              <div class="text-subtitle1 text-weight-bold text-grey-9 q-mb-md">System Actions</div>
              <div class="system-actions">
                <q-card flat bordered class="q-mb-md action-card">
                  <q-card-section class="row items-center">
                    <div class="col">
                      <div class="text-weight-bold">Restart Services</div>
                      <div class="text-caption text-grey-6">Restart all PesoWiFi services</div>
                    </div>
                    <q-btn color="warning" icon="refresh" label="Restart" @click="handleRestartServices" :loading="restartingServices" />
                  </q-card-section>
                </q-card>

                <q-card flat bordered class="q-mb-md action-card">
                  <q-card-section class="row items-center">
                    <div class="col">
                      <div class="text-weight-bold">Reboot Device</div>
                      <div class="text-caption text-grey-6">Restart the entire device</div>
                    </div>
                    <q-btn color="negative" icon="restart_alt" label="Reboot" @click="handleReboot" />
                  </q-card-section>
                </q-card>

                <q-card flat bordered class="action-card">
                  <q-card-section class="row items-center">
                    <div class="col">
                      <div class="text-weight-bold">Shutdown Device</div>
                      <div class="text-caption text-grey-6">Power off the device</div>
                    </div>
                    <q-btn color="dark" icon="power_settings_new" label="Shutdown" @click="handleShutdown" />
                  </q-card-section>
                </q-card>
              </div>
            </div>
          </div>
        </q-tab-panel>

        <!-- Account Tab -->
        <q-tab-panel name="account">
          <div class="row q-col-gutter-lg">
            <div class="col-12 col-md-6">
              <div class="text-subtitle1 text-weight-bold text-grey-9 q-mb-md">Change Login Credentials</div>
              <div class="settings-form">
                <q-form ref="accountFormRef" @submit.prevent="saveAccountCredentials">
                  <!-- Current Account Info -->
                  <div class="current-account-info q-mb-lg">
                    <div class="text-caption text-grey-7 q-mb-sm">Current Account</div>
                    <div class="info-row">
                      <q-icon name="person" color="primary" size="20px" class="q-mr-sm" />
                      <span class="text-body2"><strong>Username:</strong> {{ accountInfo.username || 'Loading...' }}</span>
                    </div>
                    <div class="info-row q-mt-xs">
                      <q-icon name="calendar_today" color="grey-6" size="20px" class="q-mr-sm" />
                      <span class="text-body2 text-grey-7">Member since: {{ formatAccountDate(accountInfo.date_joined) }}</span>
                    </div>
                  </div>

                  <!-- Current Password (Required) -->
                  <div class="setting-item">
                    <div class="text-caption text-grey-7 q-mb-xs">Current Password <span class="text-negative">*</span></div>
                    <q-input
                      v-model="accountForm.current_password"
                      :type="showCurrentPassword ? 'text' : 'password'"
                      outlined
                      dense
                      class="modern-input"
                      :rules="[val => !!val || 'Current password is required to make changes']"
                      aria-label="Current password"
                      aria-required="true"
                      hint="Required to verify your identity"
                      lazy-rules
                    >
                      <template v-slot:prepend>
                        <q-icon name="lock" color="grey-6" />
                      </template>
                      <template v-slot:append>
                        <q-btn
                          flat
                          round
                          dense
                          :icon="showCurrentPassword ? 'visibility_off' : 'visibility'"
                          :color="showCurrentPassword ? 'primary' : 'grey-6'"
                          @click="showCurrentPassword = !showCurrentPassword"
                          tabindex="-1"
                        />
                      </template>
                    </q-input>
                  </div>

                  <q-separator class="q-my-md" />

                  <!-- New Username -->
                  <div class="setting-item">
                    <div class="text-caption text-grey-7 q-mb-xs">New Username</div>
                    <q-input
                      v-model="accountForm.new_username"
                      outlined
                      dense
                      class="modern-input"
                      :rules="[
                        val => !val || val.length >= 3 || 'Username must be at least 3 characters',
                        val => !val || val.length <= 150 || 'Username must be 150 characters or fewer',
                        val => !val || /^[a-zA-Z0-9_@.+-]+$/.test(val) || 'Username can only contain letters, numbers, and @/./+/-/_'
                      ]"
                      aria-label="New username"
                      hint="Leave empty to keep current username"
                      lazy-rules
                    >
                      <template v-slot:prepend>
                        <q-icon name="person" color="grey-6" />
                      </template>
                    </q-input>
                  </div>

                  <q-separator class="q-my-md" />

                  <!-- New Password -->
                  <div class="setting-item">
                    <div class="text-caption text-grey-7 q-mb-xs">New Password</div>
                    <q-input
                      v-model="accountForm.new_password"
                      :type="showNewPassword ? 'text' : 'password'"
                      outlined
                      dense
                      class="modern-input"
                      :rules="[
                        val => !val || val.length >= 6 || 'Password must be at least 6 characters'
                      ]"
                      aria-label="New password"
                      hint="Leave empty to keep current password"
                      lazy-rules
                    >
                      <template v-slot:prepend>
                        <q-icon name="lock_reset" color="grey-6" />
                      </template>
                      <template v-slot:append>
                        <q-btn
                          flat
                          round
                          dense
                          :icon="showNewPassword ? 'visibility_off' : 'visibility'"
                          :color="showNewPassword ? 'primary' : 'grey-6'"
                          @click="showNewPassword = !showNewPassword"
                          tabindex="-1"
                        />
                      </template>
                    </q-input>
                  </div>

                  <!-- Confirm New Password -->
                  <div class="setting-item" v-if="accountForm.new_password">
                    <div class="text-caption text-grey-7 q-mb-xs">Confirm New Password <span class="text-negative">*</span></div>
                    <q-input
                      v-model="accountForm.confirm_password"
                      :type="showConfirmPassword ? 'text' : 'password'"
                      outlined
                      dense
                      class="modern-input"
                      :rules="[
                        val => !!val || 'Please confirm your new password',
                        val => val === accountForm.new_password || 'Passwords do not match'
                      ]"
                      aria-label="Confirm new password"
                      lazy-rules
                    >
                      <template v-slot:prepend>
                        <q-icon name="lock_reset" color="grey-6" />
                      </template>
                      <template v-slot:append>
                        <q-btn
                          flat
                          round
                          dense
                          :icon="showConfirmPassword ? 'visibility_off' : 'visibility'"
                          :color="showConfirmPassword ? 'primary' : 'grey-6'"
                          @click="showConfirmPassword = !showConfirmPassword"
                          tabindex="-1"
                        />
                      </template>
                    </q-input>
                  </div>
                </q-form>
              </div>

              <div class="q-mt-lg">
                <q-btn
                  color="primary"
                  label="Save Changes"
                  icon="save"
                  @click="saveAccountCredentials"
                  :loading="savingAccount"
                  :disable="!accountForm.current_password || (!accountForm.new_username && !accountForm.new_password)"
                  class="btn-modern"
                />
              </div>
            </div>

            <div class="col-12 col-md-6">
              <div class="account-security-card">
                <q-icon name="security" size="32px" color="primary" class="q-mb-md" />
                <div class="text-subtitle2 text-weight-bold q-mb-sm">Security Tips</div>
                <div class="security-tips">
                  <div class="tip-item">
                    <q-icon name="check_circle" color="positive" size="16px" class="q-mr-sm" />
                    <span>Use a strong password with at least 6 characters</span>
                  </div>
                  <div class="tip-item">
                    <q-icon name="check_circle" color="positive" size="16px" class="q-mr-sm" />
                    <span>Include numbers and special characters</span>
                  </div>
                  <div class="tip-item">
                    <q-icon name="check_circle" color="positive" size="16px" class="q-mr-sm" />
                    <span>Don't use the same password elsewhere</span>
                  </div>
                  <div class="tip-item">
                    <q-icon name="check_circle" color="positive" size="16px" class="q-mr-sm" />
                    <span>Change your password regularly</span>
                  </div>
                </div>
              </div>

              <div class="account-warning-card q-mt-md">
                <q-icon name="info" size="24px" color="info" class="q-mb-md" />
                <div class="text-subtitle2 text-weight-bold q-mb-sm">Important Notice</div>
                <p class="text-body2 text-grey-7 q-mb-none">
                  After changing your password, you will need to log in again with your new credentials.
                  Make sure to remember your new password.
                </p>
              </div>
            </div>
          </div>
        </q-tab-panel>

        <!-- Remote Management Tab -->
        <q-tab-panel name="remote">
          <div class="row q-col-gutter-lg">
            <div class="col-12 col-md-6">
              <div class="text-subtitle1 text-weight-bold text-grey-9 q-mb-md">Remote Management</div>
              <div class="settings-form">
                <div class="setting-item">
                  <q-toggle
                    v-model="remoteConfig.enabled"
                    label="Enable Remote Management"
                  />
                  <div class="text-caption text-grey-6 q-mt-xs">
                    Allow this device to be managed remotely
                  </div>
                </div>

                <q-separator class="q-my-md" />

                <div class="setting-item">
                  <div class="text-caption text-grey-7 q-mb-xs">Device Token</div>
                  <q-input
                    :model-value="remoteConfig.device_token_preview || 'Not generated'"
                    outlined
                    dense
                    readonly
                    class="modern-input"
                  >
                    <template v-slot:append>
                      <q-btn flat dense icon="refresh" @click="regenerateToken" :loading="regeneratingToken">
                        <q-tooltip>Regenerate Token</q-tooltip>
                      </q-btn>
                      <q-btn flat dense icon="content_copy" @click="copyToken">
                        <q-tooltip>Copy Full Token</q-tooltip>
                      </q-btn>
                    </template>
                  </q-input>
                </div>

                <div class="setting-item">
                  <div class="text-caption text-grey-7 q-mb-xs">Management Server URL</div>
                  <q-input
                    v-model="remoteConfig.server_url"
                    outlined
                    dense
                    class="modern-input"
                    :disable="!remoteConfig.enabled"
                  />
                </div>

                <div class="setting-item">
                  <div class="text-caption text-grey-7 q-mb-xs">API Key</div>
                  <q-input
                    v-model="remoteConfig.api_key"
                    type="password"
                    outlined
                    dense
                    class="modern-input"
                    :disable="!remoteConfig.enabled"
                    placeholder="Enter API key from management server"
                  />
                </div>

                <q-separator class="q-my-md" />

                <div class="text-subtitle2 text-weight-bold text-grey-8 q-mb-sm">Permissions</div>

                <div class="setting-item">
                  <q-toggle
                    v-model="remoteConfig.allow_remote_config"
                    label="Allow Remote Configuration"
                    :disable="!remoteConfig.enabled"
                  />
                </div>

                <div class="setting-item">
                  <q-toggle
                    v-model="remoteConfig.allow_remote_reboot"
                    label="Allow Remote Reboot"
                    :disable="!remoteConfig.enabled"
                  />
                </div>

                <div class="setting-item">
                  <q-toggle
                    v-model="remoteConfig.allow_remote_commands"
                    label="Allow Remote Commands"
                    :disable="!remoteConfig.enabled"
                  />
                  <div class="text-caption text-negative q-mt-xs">
                    Warning: This allows execution of system commands
                  </div>
                </div>
              </div>

              <div class="q-mt-lg q-gutter-sm">
                <q-btn color="primary" label="Save Remote Settings" icon="save" @click="saveRemoteConfig" :loading="savingRemote" class="btn-modern" />
                <q-btn color="info" label="Register Device" icon="cloud_upload" @click="registerDevice" :loading="registering" :disable="!remoteConfig.enabled || !remoteConfig.api_key" class="btn-modern" />
              </div>
            </div>

            <div class="col-12 col-md-6">
              <div class="text-subtitle1 text-weight-bold text-grey-9 q-mb-md">Status</div>
              <div class="remote-status-card">
                <div class="status-row">
                  <span class="status-label">Registration Status</span>
                  <q-badge :color="remoteConfig.is_registered ? 'positive' : 'warning'" :label="remoteConfig.is_registered ? 'Registered' : 'Not Registered'" />
                </div>
                <div class="status-row">
                  <span class="status-label">Last Heartbeat</span>
                  <span class="status-value">{{ remoteConfig.last_heartbeat || 'Never' }}</span>
                </div>
                <div class="status-row">
                  <span class="status-label">Heartbeat Status</span>
                  <q-badge :color="remoteConfig.last_heartbeat_status === 'success' ? 'positive' : 'grey'" :label="remoteConfig.last_heartbeat_status || 'N/A'" />
                </div>
                <div class="status-row">
                  <span class="status-label">Last Sync</span>
                  <span class="status-value">{{ remoteConfig.last_sync || 'Never' }}</span>
                </div>
              </div>

              <div class="text-subtitle1 text-weight-bold text-grey-9 q-mb-md q-mt-lg">Access Tokens</div>
              <q-card flat bordered class="q-mb-md">
                <q-card-section>
                  <div class="row items-center justify-between q-mb-md">
                    <div class="text-subtitle2">API Access Tokens</div>
                    <q-btn size="sm" color="primary" icon="add" label="Generate" @click="showGenerateTokenDialog" />
                  </div>
                  <q-list separator v-if="accessTokens.length > 0">
                    <q-item v-for="token in accessTokens" :key="token.id">
                      <q-item-section>
                        <q-item-label>{{ token.name }}</q-item-label>
                        <q-item-label caption>
                          <q-badge size="xs" :color="token.can_admin ? 'negative' : token.can_write ? 'warning' : 'info'" class="q-mr-xs">
                            {{ token.can_admin ? 'Admin' : token.can_write ? 'Write' : 'Read' }}
                          </q-badge>
                          Used {{ token.use_count }} times
                        </q-item-label>
                      </q-item-section>
                      <q-item-section side>
                        <q-btn flat round dense icon="delete" color="negative" @click="revokeToken(token.id)" />
                      </q-item-section>
                    </q-item>
                  </q-list>
                  <div v-else class="text-grey-6 text-center q-pa-md">
                    No access tokens generated
                  </div>
                </q-card-section>
              </q-card>
            </div>
          </div>
        </q-tab-panel>

        <!-- Rate Plans Tab -->
        <q-tab-panel name="plans">
          <div class="row items-center justify-between q-mb-md">
            <div class="text-subtitle1 text-weight-bold text-grey-9">Rate Plans</div>
            <q-btn color="primary" icon="add" label="Add Plan" @click="showAddPlanDialog" class="btn-modern" />
          </div>

          <q-table
            :rows="ratePlans"
            :columns="planColumns"
            row-key="id"
            :loading="loading"
            flat
            class="modern-table"
          >
            <template v-slot:body-cell-price_peso="props">
              <q-td :props="props">
                <div class="text-h6 text-weight-bold text-positive">₱{{ props.row.price_peso }}</div>
              </q-td>
            </template>

            <template v-slot:body-cell-duration="props">
              <q-td :props="props">
                <div class="text-weight-medium">{{ formatDuration(props.row.duration_minutes) }}</div>
              </q-td>
            </template>

            <template v-slot:body-cell-is_active="props">
              <q-td :props="props">
                <q-toggle v-model="props.row.is_active" @update:model-value="updatePlan(props.row)" />
              </q-td>
            </template>

            <template v-slot:body-cell-is_default="props">
              <q-td :props="props">
                <q-radio v-model="defaultPlanId" :val="props.row.id" @update:model-value="setDefaultPlan(props.row.id)" />
              </q-td>
            </template>

            <template v-slot:body-cell-actions="props">
              <q-td :props="props">
                <q-btn flat round dense icon="edit" color="primary" @click="editPlan(props.row)">
                  <q-tooltip>Edit</q-tooltip>
                </q-btn>
                <q-btn flat round dense icon="delete" color="negative" @click="deletePlan(props.row)">
                  <q-tooltip>Delete</q-tooltip>
                </q-btn>
              </q-td>
            </template>
          </q-table>
        </q-tab-panel>
      </q-tab-panels>
    </q-card>

    <!-- Add/Edit Plan Dialog -->
    <q-dialog v-model="planDialog">
      <q-card style="min-width: 420px" class="modern-card">
        <q-card-section class="row items-center q-pb-none">
          <div class="text-h6 text-weight-bold">{{ editingPlan ? 'Edit' : 'Add' }} Rate Plan</div>
          <q-space />
          <q-btn icon="close" flat round dense v-close-popup />
        </q-card-section>

        <q-card-section class="q-gutter-md">
          <q-form ref="planFormRef" @submit.prevent="savePlan">
            <div class="row q-col-gutter-md">
              <div class="col-6">
                <div class="text-caption text-grey-7 q-mb-xs">Price (₱) <span class="text-negative">*</span></div>
                <q-input
                  v-model.number="planForm.price_peso"
                  type="number"
                  step="0.5"
                  min="1"
                  outlined
                  dense
                  class="modern-input"
                  :rules="[val => val > 0 || 'Price must be greater than 0', val => val <= 1000 || 'Max ₱1,000']"
                  aria-label="Price in pesos"
                  aria-required="true"
                  lazy-rules
                >
                  <template v-slot:prepend>
                    <span class="text-grey-7">₱</span>
                  </template>
                </q-input>
              </div>
              <div class="col-6">
                <div class="text-caption text-grey-7 q-mb-xs">Duration (minutes) <span class="text-negative">*</span></div>
                <q-input
                  v-model.number="planForm.duration_minutes"
                  type="number"
                  min="1"
                  outlined
                  dense
                  class="modern-input"
                  :rules="[val => val > 0 || 'Duration must be greater than 0', val => val <= 10080 || 'Max 7 days (10080 min)']"
                  aria-label="Duration in minutes"
                  aria-required="true"
                  lazy-rules
                >
                  <template v-slot:append>
                    <span class="text-grey-7">min</span>
                  </template>
                </q-input>
              </div>
            </div>
            <div class="text-caption text-grey-6 q-mt-sm">
              Preview: <strong>₱{{ planForm.price_peso }}</strong> for <strong>{{ formatDuration(planForm.duration_minutes) }}</strong>
            </div>
          </q-form>
        </q-card-section>

        <q-card-actions align="right" class="q-pa-md">
          <q-btn flat label="Cancel" color="grey-7" v-close-popup :disable="savingPlan" />
          <q-btn
            color="primary"
            :label="editingPlan ? 'Update' : 'Create'"
            icon="save"
            @click="savePlan"
            :loading="savingPlan"
            :disable="savingPlan"
            class="btn-modern"
            aria-label="Save rate plan"
          />
        </q-card-actions>
      </q-card>
    </q-dialog>
  </q-page>
</template>

<script>
import { mapGetters, mapActions } from 'vuex'

export default {
  name: 'SettingsPage',

  data() {
    return {
      activeTab: 'device',
      config: {},
      originalConfig: {},
      saving: false,
      applying: false,
      restartingServices: false,
      showPassword: false,
      // Account settings
      accountInfo: {
        username: '',
        email: '',
        date_joined: null
      },
      accountForm: {
        current_password: '',
        new_username: '',
        new_password: '',
        confirm_password: ''
      },
      showCurrentPassword: false,
      showNewPassword: false,
      showConfirmPassword: false,
      savingAccount: false,
      channelOptions: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11].map(c => ({ label: `Channel ${c}`, value: c })),
      planColumns: [
        { name: 'price_peso', label: 'Price', field: 'price_peso', align: 'left' },
        { name: 'duration', label: 'Duration', field: 'duration_minutes', align: 'left' },
        { name: 'is_active', label: 'Active', field: 'is_active', align: 'center' },
        { name: 'is_default', label: 'Default', field: 'is_default', align: 'center' },
        { name: 'actions', label: '', field: 'actions', align: 'right' }
      ],
      planDialog: false,
      editingPlan: null,
      savingPlan: false,
      runningSpeedtest: false,
      planForm: {
        name: '',
        description: '',
        price_peso: 5,
        plan_type: 'time',
        duration_minutes: 60
      },
      defaultPlanId: null,
      // Remote Management
      remoteConfig: {
        enabled: false,
        server_url: 'https://manage.pisowifi.cloud',
        api_key: '',
        device_token_preview: '',
        is_registered: false,
        last_heartbeat: null,
        last_heartbeat_status: '',
        last_sync: null,
        allow_remote_config: true,
        allow_remote_reboot: false,
        allow_remote_commands: false
      },
      accessTokens: [],
      savingRemote: false,
      registering: false,
      regeneratingToken: false,
      tokenDialog: false,
      newTokenForm: {
        name: '',
        can_read: true,
        can_write: false,
        can_admin: false,
        expires_days: null
      },
      generatedToken: null
    }
  },

  computed: {
    ...mapGetters('dashboard', ['ratePlans', 'loading']),

    hasUnsavedChanges() {
      return JSON.stringify(this.config) !== JSON.stringify(this.originalConfig)
    },

    activeClientCount() {
      // Get from store if available, otherwise default to 1
      return this.$store.state.dashboard?.summary?.active_sessions || 1
    },

    calculatePerClientSpeed() {
      // Use speedtest download speed if available, otherwise use configured bandwidth
      const bandwidth = parseFloat(this.config.speedtest_last_download) || parseFloat(this.config.source_bandwidth_mbps) || 20
      const clients = this.activeClientCount || 1
      const perClient = bandwidth / clients
      return perClient.toFixed(2)
    }
  },

  methods: {
    ...mapActions('dashboard', ['fetchConfig', 'updateConfig', 'applyWifiSettings', 'fetchRatePlans', 'createRatePlan', 'updateRatePlan', 'deleteRatePlan', 'runSpeedtest']),

    // Validation helper
    isValidIP(ip) {
      if (!ip) return false
      const pattern = /^(\d{1,3})\.(\d{1,3})\.(\d{1,3})\.(\d{1,3})$/
      const match = ip.match(pattern)
      if (!match) return false
      return match.slice(1).every(octet => parseInt(octet, 10) <= 255)
    },

    async loadConfig() {
      await this.fetchConfig()
      this.config = { ...this.$store.state.dashboard.config }
      this.originalConfig = JSON.parse(JSON.stringify(this.config))
      const defaultPlan = this.ratePlans.find(p => p.is_default)
      if (defaultPlan) this.defaultPlanId = defaultPlan.id
    },

    discardChanges() {
      this.$q.dialog({
        title: 'Discard Changes',
        message: 'Are you sure you want to discard all unsaved changes?',
        cancel: { label: 'Keep Editing', flat: true },
        ok: { label: 'Discard', color: 'negative' },
        persistent: true
      }).onOk(() => {
        this.config = JSON.parse(JSON.stringify(this.originalConfig))
        this.$q.notify({ type: 'info', message: 'Changes discarded', icon: 'undo', position: 'top' })
      })
    },

    async saveConfig() {
      this.saving = true
      try {
        await this.updateConfig(this.config)
        this.originalConfig = JSON.parse(JSON.stringify(this.config))
        this.$q.notify({
          type: 'positive',
          message: 'Settings saved successfully',
          icon: 'check_circle',
          position: 'top'
        })
      } catch (error) {
        const errorMsg = error.response?.data?.detail || error.response?.data?.message || error.message
        this.$q.notify({
          type: 'negative',
          message: 'Failed to save settings',
          caption: errorMsg || 'Please check your input and try again',
          icon: 'error',
          position: 'top',
          timeout: 5000
        })
      } finally {
        this.saving = false
      }
    },

    handleApplyWifi() {
      this.$q.dialog({
        title: 'Restart WiFi Access Point',
        message: 'This will restart the WiFi access point. All connected clients will be temporarily disconnected. Continue?',
        cancel: { label: 'Cancel', flat: true },
        ok: { label: 'Restart WiFi', color: 'warning', icon: 'restart_alt' },
        persistent: true
      }).onOk(async () => {
        this.applying = true
        try {
          await this.saveConfig()
          await this.$store.dispatch('dashboard/applyWifiSettings')
          this.$q.notify({
            type: 'positive',
            message: 'WiFi settings applied successfully',
            caption: 'Access point is restarting. Clients will reconnect shortly.',
            icon: 'check_circle',
            position: 'top',
            timeout: 5000
          })
        } catch (error) {
          const errorMsg = error.response?.data?.detail || error.response?.data?.message || error.message
          this.$q.notify({
            type: 'negative',
            message: 'Failed to apply WiFi settings',
            caption: errorMsg || 'Please try again or check system logs',
            icon: 'error',
            position: 'top',
            timeout: 5000
          })
        } finally {
          this.applying = false
        }
      })
    },

    formatDuration(minutes) {
      if (!minutes) return '0 min'
      if (minutes < 60) return `${minutes} min`
      if (minutes < 1440) {
        const hours = Math.floor(minutes / 60)
        const mins = minutes % 60
        return mins > 0 ? `${hours}h ${mins}m` : `${hours} hour${hours > 1 ? 's' : ''}`
      }
      const days = Math.floor(minutes / 1440)
      const remainingHours = Math.floor((minutes % 1440) / 60)
      return remainingHours > 0 ? `${days}d ${remainingHours}h` : `${days} day${days > 1 ? 's' : ''}`
    },

    formatSpeedtestTime(timestamp) {
      if (!timestamp) return ''
      const date = new Date(timestamp)
      const now = new Date()
      const diffMs = now - date
      const diffMins = Math.floor(diffMs / 60000)
      if (diffMins < 1) return 'just now'
      if (diffMins < 60) return `${diffMins} min ago`
      const diffHours = Math.floor(diffMins / 60)
      if (diffHours < 24) return `${diffHours} hour${diffHours > 1 ? 's' : ''} ago`
      const diffDays = Math.floor(diffHours / 24)
      return `${diffDays} day${diffDays > 1 ? 's' : ''} ago`
    },

    async handleRunSpeedtest() {
      this.runningSpeedtest = true
      try {
        const result = await this.runSpeedtest()
        this.$q.notify({
          type: 'positive',
          message: 'Speedtest completed',
          caption: `Download: ${result.data.download_mbps} Mbps | Upload: ${result.data.upload_mbps} Mbps`,
          icon: 'speed',
          position: 'top'
        })
        // Reload config to get updated values
        await this.loadConfig()
      } catch (err) {
        this.$q.notify({
          type: 'negative',
          message: 'Speedtest failed',
          caption: err.response?.data?.message || 'Could not complete speedtest',
          icon: 'error',
          position: 'top'
        })
      } finally {
        this.runningSpeedtest = false
      }
    },

    showAddPlanDialog() {
      this.editingPlan = null
      this.planForm = {
        name: '',
        description: '',
        price_peso: 5,
        plan_type: 'time',
        duration_minutes: 60
      }
      this.planDialog = true
    },

    editPlan(plan) {
      this.editingPlan = plan
      this.planForm = { ...plan }
      this.planDialog = true
    },

    async savePlan() {
      // Validate form first
      const isValid = await this.$refs.planFormRef?.validate()
      if (!isValid) {
        this.$q.notify({ type: 'warning', message: 'Please fix the validation errors', icon: 'warning' })
        return
      }

      // Auto-generate name and description from price and duration
      const durationText = this.formatDuration(this.planForm.duration_minutes)
      this.planForm.name = `₱${this.planForm.price_peso} - ${durationText}`
      this.planForm.description = `${durationText} internet access for ₱${this.planForm.price_peso}`

      this.savingPlan = true
      try {
        if (this.editingPlan) {
          await this.updateRatePlan({ id: this.editingPlan.id, data: this.planForm })
          this.$q.notify({ type: 'positive', message: 'Plan updated successfully', icon: 'check_circle' })
        } else {
          await this.createRatePlan(this.planForm)
          this.$q.notify({ type: 'positive', message: 'Plan created successfully', icon: 'check_circle' })
        }
        this.planDialog = false
      } catch (error) {
        this.$q.notify({ type: 'negative', message: error.response?.data?.message || 'Failed to save plan', icon: 'error' })
      } finally {
        this.savingPlan = false
      }
    },

    async updatePlan(plan) {
      try {
        await this.updateRatePlan({ id: plan.id, data: { is_active: plan.is_active } })
      } catch (error) {
        this.$q.notify({ type: 'negative', message: 'Failed to update plan' })
        this.fetchRatePlans()
      }
    },

    async setDefaultPlan(planId) {
      try {
        const token = this.$store.getters['auth/token']
        await this.$api.post(`/api/dashboard/rate-plans/${planId}/set_default/`, {}, {
          headers: { Authorization: `Bearer ${token}` }
        })
        this.$q.notify({ type: 'positive', message: 'Default plan updated', icon: 'check_circle' })
        this.fetchRatePlans()
      } catch (error) {
        this.$q.notify({ type: 'negative', message: 'Failed to set default plan' })
      }
    },

    deletePlan(plan) {
      this.$q.dialog({
        title: 'Delete Plan',
        message: `Are you sure you want to delete "${plan.name}"? This cannot be undone.`,
        cancel: { label: 'Cancel', flat: true },
        ok: { label: 'Delete', color: 'negative' },
        persistent: true
      }).onOk(async () => {
        try {
          await this.deleteRatePlan(plan.id)
          this.$q.notify({ type: 'positive', message: 'Plan deleted', icon: 'check_circle' })
        } catch (error) {
          this.$q.notify({ type: 'negative', message: 'Failed to delete plan' })
        }
      })
    },

    async handleRestartServices() {
      this.$q.dialog({
        title: 'Restart Services',
        message: 'This will restart all PisoWiFi services. Users may experience brief disconnection. Continue?',
        cancel: { label: 'Cancel', flat: true },
        ok: { label: 'Restart', color: 'warning' },
        persistent: true
      }).onOk(async () => {
        this.restartingServices = true
        try {
          const token = this.$store.getters['auth/token']
          await this.$api.post('/api/dashboard/config/1/restart_services/', {}, {
            headers: { Authorization: `Bearer ${token}` }
          })
          this.$q.notify({ type: 'positive', message: 'Services restarted successfully', icon: 'check_circle' })
        } catch (error) {
          this.$q.notify({ type: 'negative', message: 'Failed to restart services' })
        } finally {
          this.restartingServices = false
        }
      })
    },

    handleReboot() {
      this.$q.dialog({
        title: 'Reboot Device',
        message: 'Are you sure you want to reboot the device? This will disconnect all users and take about 1-2 minutes.',
        cancel: { label: 'Cancel', flat: true },
        ok: { label: 'Reboot', color: 'negative' },
        persistent: true
      }).onOk(async () => {
        try {
          const token = this.$store.getters['auth/token']
          await this.$api.post('/api/dashboard/config/1/reboot/', {}, {
            headers: { Authorization: `Bearer ${token}` }
          })
          this.$q.notify({ type: 'info', message: 'Device is rebooting...', icon: 'restart_alt', timeout: 10000 })
        } catch (error) {
          this.$q.notify({ type: 'negative', message: 'Failed to reboot device' })
        }
      })
    },

    handleShutdown() {
      this.$q.dialog({
        title: 'Shutdown Device',
        message: 'Are you sure you want to shutdown the device? You will need physical access to turn it back on.',
        cancel: { label: 'Cancel', flat: true },
        ok: { label: 'Shutdown', color: 'dark' },
        persistent: true
      }).onOk(async () => {
        try {
          const token = this.$store.getters['auth/token']
          await this.$api.post('/api/dashboard/config/1/shutdown/', {}, {
            headers: { Authorization: `Bearer ${token}` }
          })
          this.$q.notify({ type: 'info', message: 'Device is shutting down...', icon: 'power_settings_new', timeout: 10000 })
        } catch (error) {
          this.$q.notify({ type: 'negative', message: 'Failed to shutdown device' })
        }
      })
    },

    // Remote Management Methods
    async loadRemoteConfig() {
      try {
        const token = this.$store.getters['auth/token']
        const response = await this.$api.get('/api/dashboard/remote/config/', {
          headers: { Authorization: `Bearer ${token}` }
        })
        this.remoteConfig = response.data
      } catch (error) {
        console.error('Failed to load remote config:', error)
      }
    },

    async loadAccessTokens() {
      try {
        const token = this.$store.getters['auth/token']
        const response = await this.$api.get('/api/dashboard/remote/tokens/', {
          headers: { Authorization: `Bearer ${token}` }
        })
        this.accessTokens = response.data
      } catch (error) {
        console.error('Failed to load access tokens:', error)
      }
    },

    async saveRemoteConfig() {
      this.savingRemote = true
      try {
        const token = this.$store.getters['auth/token']
        await this.$api.put('/api/dashboard/remote/config/1/', this.remoteConfig, {
          headers: { Authorization: `Bearer ${token}` }
        })
        this.$q.notify({ type: 'positive', message: 'Remote settings saved', icon: 'check_circle' })
      } catch (error) {
        this.$q.notify({ type: 'negative', message: 'Failed to save remote settings' })
      } finally {
        this.savingRemote = false
      }
    },

    async registerDevice() {
      this.registering = true
      try {
        const token = this.$store.getters['auth/token']
        const response = await this.$api.post('/api/dashboard/remote/config/register/', {
          api_key: this.remoteConfig.api_key
        }, {
          headers: { Authorization: `Bearer ${token}` }
        })
        if (response.data.status === 'success') {
          this.$q.notify({ type: 'positive', message: 'Device registered successfully', icon: 'check_circle' })
          await this.loadRemoteConfig()
        } else {
          this.$q.notify({ type: 'negative', message: response.data.message || 'Registration failed' })
        }
      } catch (error) {
        this.$q.notify({ type: 'negative', message: 'Failed to register device' })
      } finally {
        this.registering = false
      }
    },

    async regenerateToken() {
      this.$q.dialog({
        title: 'Regenerate Device Token',
        message: 'This will invalidate the current token and create a new one. The device will need to be re-registered. Continue?',
        cancel: { label: 'Cancel', flat: true },
        ok: { label: 'Regenerate', color: 'warning' },
        persistent: true
      }).onOk(async () => {
        this.regeneratingToken = true
        try {
          const token = this.$store.getters['auth/token']
          await this.$api.post('/api/dashboard/remote/config/regenerate_token/', {}, {
            headers: { Authorization: `Bearer ${token}` }
          })
          this.$q.notify({ type: 'positive', message: 'Token regenerated', icon: 'check_circle' })
          await this.loadRemoteConfig()
        } catch (error) {
          this.$q.notify({ type: 'negative', message: 'Failed to regenerate token' })
        } finally {
          this.regeneratingToken = false
        }
      })
    },

    copyToken() {
      navigator.clipboard.writeText(this.remoteConfig.device_token_preview || '')
      this.$q.notify({ type: 'info', message: 'Token preview copied (full token not available for security)', icon: 'content_copy' })
    },

    showGenerateTokenDialog() {
      this.newTokenForm = {
        name: '',
        can_read: true,
        can_write: false,
        can_admin: false,
        expires_days: null
      }
      this.generatedToken = null
      this.tokenDialog = true
    },

    async generateAccessToken() {
      try {
        const token = this.$store.getters['auth/token']
        const response = await this.$api.post('/api/dashboard/remote/tokens/generate/', this.newTokenForm, {
          headers: { Authorization: `Bearer ${token}` }
        })
        this.generatedToken = response.data.token
        this.$q.notify({ type: 'positive', message: 'Token generated. Copy it now - it won\'t be shown again!', icon: 'check_circle', timeout: 10000 })
        await this.loadAccessTokens()
      } catch (error) {
        this.$q.notify({ type: 'negative', message: 'Failed to generate token' })
      }
    },

    async revokeToken(tokenId) {
      this.$q.dialog({
        title: 'Revoke Token',
        message: 'Are you sure you want to revoke this access token? It will no longer be able to access this device.',
        cancel: { label: 'Cancel', flat: true },
        ok: { label: 'Revoke', color: 'negative' },
        persistent: true
      }).onOk(async () => {
        try {
          const token = this.$store.getters['auth/token']
          await this.$api.post(`/api/dashboard/remote/tokens/${tokenId}/revoke/`, {}, {
            headers: { Authorization: `Bearer ${token}` }
          })
          this.$q.notify({ type: 'positive', message: 'Token revoked', icon: 'check_circle' })
          await this.loadAccessTokens()
        } catch (error) {
          this.$q.notify({ type: 'negative', message: 'Failed to revoke token' })
        }
      })
    },

    // Account Methods
    async loadAccountInfo() {
      try {
        const token = this.$store.getters['auth/token']
        const response = await this.$api.get('/auth/account/', {
          headers: { Authorization: `Bearer ${token}` }
        })
        this.accountInfo = response.data
      } catch (error) {
        console.error('Failed to load account info:', error)
      }
    },

    formatAccountDate(dateStr) {
      if (!dateStr) return 'Unknown'
      const date = new Date(dateStr)
      return date.toLocaleDateString('en-US', {
        year: 'numeric',
        month: 'long',
        day: 'numeric'
      })
    },

    resetAccountForm() {
      this.accountForm = {
        current_password: '',
        new_username: '',
        new_password: '',
        confirm_password: ''
      }
      this.showCurrentPassword = false
      this.showNewPassword = false
      this.showConfirmPassword = false
    },

    async saveAccountCredentials() {
      // Validate form first
      const isValid = await this.$refs.accountFormRef?.validate()
      if (!isValid) {
        this.$q.notify({
          type: 'warning',
          message: 'Please fix the validation errors',
          icon: 'warning'
        })
        return
      }

      // Confirm with user
      const changes = []
      if (this.accountForm.new_username) changes.push('username')
      if (this.accountForm.new_password) changes.push('password')

      this.$q.dialog({
        title: 'Confirm Changes',
        message: `You are about to change your ${changes.join(' and ')}. ${this.accountForm.new_password ? 'You will be logged out after changing your password.' : ''} Continue?`,
        cancel: { label: 'Cancel', flat: true },
        ok: { label: 'Save Changes', color: 'primary', icon: 'save' },
        persistent: true
      }).onOk(async () => {
        this.savingAccount = true
        try {
          const token = this.$store.getters['auth/token']
          const response = await this.$api.put('/auth/account/', {
            current_password: this.accountForm.current_password,
            new_username: this.accountForm.new_username || undefined,
            new_password: this.accountForm.new_password || undefined,
            confirm_password: this.accountForm.confirm_password || undefined
          }, {
            headers: { Authorization: `Bearer ${token}` }
          })

          this.$q.notify({
            type: 'positive',
            message: response.data.message || 'Account updated successfully',
            icon: 'check_circle',
            timeout: 3000
          })

          // If password was changed, log out the user
          if (this.accountForm.new_password) {
            setTimeout(() => {
              this.$store.dispatch('auth/logout')
              this.$router.push('/login?reason=password_changed')
            }, 1500)
          } else {
            // Just reload account info if only username changed
            await this.loadAccountInfo()
            this.resetAccountForm()
          }
        } catch (error) {
          const errorMsg = error.response?.data?.error || error.response?.data?.message || 'Failed to update account'
          this.$q.notify({
            type: 'negative',
            message: errorMsg,
            icon: 'error',
            timeout: 5000
          })
        } finally {
          this.savingAccount = false
        }
      })
    }
  },

  mounted() {
    this.loadConfig()
    this.fetchRatePlans()
    this.loadRemoteConfig()
    this.loadAccessTokens()
    this.loadAccountInfo()
  },

  watch: {
    ratePlans: {
      handler(plans) {
        const defaultPlan = plans.find(p => p.is_default)
        if (defaultPlan) this.defaultPlanId = defaultPlan.id
      },
      immediate: true
    }
  },

  beforeRouteLeave(to, from, next) {
    if (this.hasUnsavedChanges) {
      this.$q.dialog({
        title: 'Unsaved Changes',
        message: 'You have unsaved changes. Do you want to leave without saving?',
        cancel: { label: 'Stay', flat: true },
        ok: { label: 'Leave', color: 'negative' },
        persistent: true
      }).onOk(() => {
        next()
      }).onCancel(() => {
        next(false)
      })
    } else {
      next()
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

.unsaved-banner {
  border: 1px solid #f59e0b;
  background: #fffbeb !important;
}

.settings-tabs {
  :deep(.q-tabs__content) {
    overflow-x: auto;
  }

  :deep(.q-tab) {
    padding: 0 16px;
    min-width: auto;

    @media (max-width: 768px) {
      padding: 0 12px;
      font-size: 12px;
    }
  }

  :deep(.q-tab__icon) {
    @media (max-width: 768px) {
      display: none;
    }
  }
}

@media (max-width: 600px) {
  .settings-tabs {
    :deep(.q-tab__label) {
      font-size: 11px;
    }
  }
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

.settings-form {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.setting-item {
  // Individual setting item styling
}

.toggle-setting {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  padding: 12px 16px;
  background: #f8fafc;
  border-radius: 10px;
  border: 1px solid #e2e8f0;
  transition: all 0.2s ease;

  &:hover {
    border-color: #cbd5e1;
    background: #f1f5f9;
  }

  .toggle-label {
    flex: 1;
  }
}

.wifi-info-card {
  background: #f0f9ff;
  border: 1px solid #bae6fd;
  border-radius: 12px;
  padding: 20px;

  p {
    margin: 0 0 12px;

    &:last-child {
      margin-bottom: 0;
    }
  }
}

.wifi-warning-card {
  background: #fffbeb;
  border: 1px solid #fcd34d;
  border-radius: 12px;
  padding: 20px;

  p {
    margin: 0;
  }
}

.network-status-card {
  background: #f8fafc;
  border-radius: 12px;
  padding: 20px;
}

.status-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 10px 0;
  border-bottom: 1px solid #e2e8f0;

  &:last-child {
    border-bottom: none;
  }
}

.status-label {
  color: #64748b;
  font-size: 14px;
}

.status-value {
  font-weight: 600;
  color: #1e293b;
}

.qos-info-card {
  background: #f0fdf4;
  border: 1px solid #bbf7d0;
  border-radius: 12px;
  padding: 20px;

  p {
    margin: 0 0 12px;

    &:last-child {
      margin-bottom: 0;
    }
  }
}

.load-balance-info-card {
  background: #eff6ff;
  border: 1px solid #bfdbfe;
  border-radius: 12px;
  padding: 20px;

  p {
    margin: 0 0 12px;

    &:last-child {
      margin-bottom: 0;
    }
  }
}

.load-balance-preview {
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  border-radius: 12px;
  padding: 16px;
}

.speedtest-results {
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  border-radius: 12px;
  padding: 16px;
}

.speedtest-stats {
  display: flex;
  gap: 16px;
  justify-content: space-around;

  .stat-item {
    text-align: center;
    flex: 1;

    .stat-value {
      font-size: 24px;
      font-weight: 700;
      margin: 4px 0;
    }

    .stat-label {
      font-size: 11px;
      color: #64748b;
    }
  }
}

.preview-grid {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  flex-wrap: wrap;
}

.preview-item {
  text-align: center;
  flex: 1;
  min-width: 60px;

  .preview-value {
    font-size: 18px;
    font-weight: 700;
    color: #1e293b;
  }

  .preview-label {
    font-size: 11px;
    color: #64748b;
    margin-top: 4px;
  }

  &.highlight {
    background: #dbeafe;
    border-radius: 8px;
    padding: 8px;

    .preview-value {
      color: #1d4ed8;
    }
  }
}

.action-card {
  border-radius: 12px;
  transition: all 0.2s ease;

  &:hover {
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
  }
}

.remote-status-card {
  background: #fef3c7;
  border: 1px solid #fcd34d;
  border-radius: 12px;
  padding: 20px;
}

// Account Tab Styles
.current-account-info {
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  border-radius: 12px;
  padding: 16px;

  .info-row {
    display: flex;
    align-items: center;
  }
}

.account-security-card {
  background: #f0fdf4;
  border: 1px solid #bbf7d0;
  border-radius: 12px;
  padding: 20px;

  .security-tips {
    display: flex;
    flex-direction: column;
    gap: 10px;

    .tip-item {
      display: flex;
      align-items: flex-start;
      font-size: 13px;
      color: #374151;

      span {
        flex: 1;
      }
    }
  }
}

.account-warning-card {
  background: #eff6ff;
  border: 1px solid #bfdbfe;
  border-radius: 12px;
  padding: 20px;
}
</style>
