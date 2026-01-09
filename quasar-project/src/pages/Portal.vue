<template>
  <q-page class="portal-page" :style="portalStyle">
    <!-- Background overlay -->
    <div
      v-if="branding.background_image_url && branding.background_overlay"
      class="portal-overlay"
      :style="{ opacity: branding.background_overlay_opacity }"
    ></div>

    <div class="portal-container">
      <!-- Header with Logo and Branding -->
      <div class="portal-header text-center q-mb-lg">
        <img
          v-if="branding.logo_url"
          :src="branding.logo_url"
          :style="{ width: branding.logo_width + 'px', maxHeight: '100px' }"
          class="portal-logo q-mb-sm"
          alt="Logo"
        />
        <q-icon v-else name="wifi" size="64px" color="white" class="q-mb-sm" />
        <h1 class="text-h4 text-white text-weight-bold q-mb-none">
          {{ branding.business_name || deviceConfig.businessName || 'Piso WiFi' }}
        </h1>
        <p class="text-white text-subtitle1 q-mb-none" style="opacity: 0.8;">
          {{ branding.tagline || deviceConfig.ssid || 'Fast & Affordable Internet' }}
        </p>
      </div>

      <!-- Session Active Card -->
      <q-card v-if="session.active || session.paused" class="portal-card session-card q-mb-lg" flat>
        <q-card-section class="text-center">
          <q-icon
            :name="session.paused ? 'pause_circle' : 'check_circle'"
            size="48px"
            :color="session.paused ? 'warning' : 'positive'"
            class="q-mb-sm"
          />
          <div class="text-h6" :class="session.paused ? 'text-warning' : 'text-positive'">
            {{ session.paused ? 'Session Paused' : 'Connected' }}
          </div>

          <div class="session-timer q-my-md" :class="{ 'paused': session.paused }">
            <div class="text-h3 text-weight-bold" :class="session.paused ? 'text-warning' : 'text-primary'">
              {{ formatTime(session.remainingTime) }}
            </div>
            <div class="text-caption text-grey-7">
              {{ session.paused ? 'Time Saved' : 'Time Remaining' }}
            </div>
          </div>

          <div v-if="session.dataLimit" class="data-usage q-mb-md">
            <q-linear-progress
              :value="session.dataUsedPercent"
              size="8px"
              rounded
              color="primary"
              class="q-mb-xs"
            />
            <div class="text-caption text-grey-7">
              {{ formatData(session.dataUsed) }} / {{ formatData(session.dataLimit) }} used
            </div>
          </div>

          <!-- Pause/Resume and Disconnect buttons -->
          <div class="row q-col-gutter-sm q-mb-sm">
            <div class="col-6">
              <q-btn
                v-if="!session.paused"
                color="warning"
                label="Pause"
                icon="pause"
                @click="pauseSession"
                :loading="pauseLoading"
                class="full-width"
              />
              <q-btn
                v-else
                color="positive"
                label="Resume"
                icon="play_arrow"
                @click="resumeSession"
                :loading="pauseLoading"
                class="full-width"
              />
            </div>
            <div class="col-6">
              <q-btn
                color="negative"
                label="End"
                icon="power_settings_new"
                @click="disconnect"
                :loading="loading"
                class="full-width"
              />
            </div>
          </div>

          <div v-if="session.paused" class="text-caption text-grey-6 q-mt-sm">
            Your time is saved. Resume when ready to continue.
          </div>
        </q-card-section>
      </q-card>

      <!-- Main Portal Card (Not Connected) -->
      <q-card v-else class="portal-card q-mb-lg" flat>
        <q-tabs
          v-model="tab"
          dense
          class="text-grey-7"
          active-color="primary"
          indicator-color="primary"
          align="justify"
        >
          <q-tab name="coin" icon="monetization_on" label="Insert Coin" />
          <q-tab name="voucher" icon="confirmation_number" label="Voucher" />
        </q-tabs>

        <q-separator />

        <q-tab-panels v-model="tab" animated>
          <!-- Coin Insert Tab -->
          <q-tab-panel name="coin" class="q-pa-md">
            <!-- Initial State: Show Insert Coin Button -->
            <div v-if="!insertionMode">
              <div class="text-center q-mb-md">
                <q-icon name="monetization_on" size="64px" color="amber-8" />
                <div class="text-h6 q-mt-sm">Insert Coin to Connect</div>
                <p class="text-grey-7 q-mb-none">
                  Press the button below to start
                </p>
              </div>

              <!-- Rate Plans (for reference) -->
              <div class="text-subtitle2 text-grey-7 q-mb-sm">Available Rates:</div>
              <div class="rate-plans q-mb-md">
                <div
                  v-for="plan in ratePlans"
                  :key="plan.id"
                  class="rate-plan-item q-pa-sm q-mb-xs"
                >
                  <div class="row items-center">
                    <div class="col">
                      <div class="text-weight-medium">₱{{ plan.price_peso }}</div>
                    </div>
                    <div class="col text-right">
                      <span v-if="plan.plan_type === 'time'">
                        {{ plan.duration_minutes }} min
                      </span>
                      <span v-else-if="plan.plan_type === 'data'">
                        {{ plan.data_limit_mb }} MB
                      </span>
                      <span v-else>Unlimited</span>
                    </div>
                  </div>
                </div>
              </div>

              <q-btn
                color="amber-8"
                label="Insert Coin"
                icon="monetization_on"
                @click="startInsertionMode"
                class="full-width"
                size="lg"
              />
            </div>

            <!-- Insertion Mode: Timer + Coin Amount + Connect -->
            <div v-else>
              <div class="text-center q-mb-md">
                <q-icon name="timer" size="48px" color="primary" class="timer-icon" />
                <div class="text-h6 q-mt-sm">Insert Coins Now</div>
              </div>

              <!-- Timer Countdown -->
              <div class="insertion-timer text-center q-pa-md q-mb-md">
                <q-circular-progress
                  :value="(insertionTimer / 45) * 100"
                  size="120px"
                  :thickness="0.15"
                  color="primary"
                  track-color="grey-3"
                  class="q-mb-sm"
                >
                  <div class="text-h4 text-weight-bold">{{ insertionTimer }}</div>
                  <div class="text-caption text-grey-7">seconds</div>
                </q-circular-progress>
              </div>

              <!-- Coin Amount Display -->
              <div class="coin-amount-display text-center q-pa-md q-mb-md">
                <div class="text-caption text-grey-7">Total Inserted</div>
                <div class="text-h3 text-weight-bold text-positive">
                  ₱{{ coinAmount.toFixed(2) }}
                </div>
                <div v-if="lastCoinDetected" class="text-caption text-positive q-mt-xs">
                  <q-icon name="check_circle" size="16px" /> Coin detected!
                </div>
              </div>

              <!-- Connect Button -->
              <q-btn
                color="primary"
                label="Connect"
                icon="wifi"
                @click="connectWithCoins"
                :loading="coinLoading"
                :disable="coinAmount <= 0"
                class="full-width q-mb-sm"
                size="lg"
              />

              <q-btn
                flat
                color="grey-7"
                label="Cancel"
                @click="cancelInsertionMode"
                class="full-width"
              />

              <div class="text-caption text-grey-6 text-center q-mt-sm">
                Session will auto-start when timer ends
              </div>
            </div>
          </q-tab-panel>

          <!-- Voucher Tab -->
          <q-tab-panel name="voucher" class="q-pa-md">
            <div class="text-center q-mb-md">
              <q-icon name="confirmation_number" size="48px" color="primary" />
              <div class="text-h6 q-mt-sm">Redeem Voucher</div>
              <p class="text-grey-7 q-mb-none">
                Enter your voucher code below
              </p>
            </div>

            <q-input
              v-model="voucherCode"
              label="Voucher Code"
              outlined
              dense
              class="q-mb-md"
              :error="!!voucherError"
              :error-message="voucherError"
              @keyup.enter="redeemVoucher"
            >
              <template v-slot:prepend>
                <q-icon name="vpn_key" />
              </template>
            </q-input>

            <q-btn
              color="primary"
              label="Connect"
              icon="wifi"
              @click="redeemVoucher"
              :loading="loading"
              :disable="!voucherCode"
              class="full-width"
            />
          </q-tab-panel>
        </q-tab-panels>
      </q-card>

      <!-- Welcome Message (when not connected) -->
      <div v-if="!session.active && !session.paused && branding.welcome_message" class="welcome-message q-mb-md">
        <h4 class="text-white text-center q-mb-sm">{{ branding.welcome_title }}</h4>
        <p class="text-white text-center" style="opacity: 0.9;">{{ branding.welcome_message }}</p>
      </div>

      <!-- Instructions -->
      <div v-if="!session.active && !session.paused && branding.show_instructions" class="instructions-box q-mb-md">
        <pre class="text-white" style="white-space: pre-wrap; font-family: inherit; margin: 0; opacity: 0.85;">{{ branding.instructions_text }}</pre>
      </div>

      <!-- Contact Info -->
      <div v-if="branding.show_contact && (branding.contact_phone || branding.contact_email)" class="contact-info text-center q-mb-md">
        <div v-if="branding.contact_phone" class="text-white text-caption" style="opacity: 0.8;">
          <q-icon name="phone" size="14px" class="q-mr-xs" />{{ branding.contact_phone }}
        </div>
        <div v-if="branding.contact_email" class="text-white text-caption" style="opacity: 0.8;">
          <q-icon name="email" size="14px" class="q-mr-xs" />{{ branding.contact_email }}
        </div>
      </div>

      <!-- Social Media Links -->
      <div v-if="branding.show_social" class="social-links text-center q-mb-md">
        <q-btn
          v-if="branding.facebook_url"
          flat
          round
          dense
          color="white"
          icon="fab fa-facebook"
          :href="branding.facebook_url"
          target="_blank"
        />
        <q-btn
          v-if="branding.instagram_url"
          flat
          round
          dense
          color="white"
          icon="fab fa-instagram"
          :href="branding.instagram_url"
          target="_blank"
        />
      </div>

      <!-- Info Footer -->
      <div v-if="branding.show_footer" class="portal-footer text-center">
        <p class="text-white text-caption q-mb-none" style="opacity: 0.6;">
          {{ branding.footer_text || 'Powered by Piso WiFi' }}
        </p>
      </div>
    </div>

    <!-- Success Dialog -->
    <q-dialog v-model="showSuccess" persistent>
      <q-card class="text-center" style="min-width: 280px;">
        <q-card-section class="q-pt-lg">
          <q-icon name="check_circle" size="64px" color="positive" />
          <div class="text-h6 q-mt-md">Connected!</div>
          <p class="text-grey-7">
            You now have internet access for {{ successMessage }}
          </p>
        </q-card-section>
        <q-card-actions align="center" class="q-pb-lg">
          <q-btn
            color="primary"
            label="OK"
            @click="showSuccess = false; checkStatus()"
            v-close-popup
          />
        </q-card-actions>
      </q-card>
    </q-dialog>
  </q-page>
</template>

<script>
import { ref, reactive, computed, onMounted, onUnmounted } from 'vue'
import { api } from 'boot/axios'

// Multi-language translations
const translations = {
  en: {
    insertCoin: 'Insert Coin',
    voucher: 'Voucher',
    connected: 'Connected',
    sessionPaused: 'Session Paused',
    timeRemaining: 'Time Remaining',
    timeSaved: 'Time Saved',
    pause: 'Pause',
    resume: 'Resume',
    end: 'End',
    addMoreTime: 'Add More Time',
    insertCoinToConnect: 'Insert Coin to Connect',
    insertCoinsIntoSlot: 'Insert coins into the slot below',
    coinDetected: 'Coin Detected!',
    waitingForCoin: 'Waiting for coin...',
    availableRates: 'Available Rates:',
    redeemVoucher: 'Redeem Voucher',
    enterVoucherCode: 'Enter your voucher code below',
    voucherCode: 'Voucher Code',
    connect: 'Connect',
    yourTimeSaved: 'Your time is saved. Resume when ready to continue.',
    connectedSuccess: 'Connected!',
    youNowHaveAccess: 'You now have internet access for',
    ok: 'OK',
    min: 'min',
    unlimited: 'Unlimited',
    dataUsed: 'used'
  },
  fil: {
    insertCoin: 'Maglagay ng Barya',
    voucher: 'Voucher',
    connected: 'Konektado',
    sessionPaused: 'Naka-pause ang Session',
    timeRemaining: 'Natitirang Oras',
    timeSaved: 'Na-save na Oras',
    pause: 'I-pause',
    resume: 'Ituloy',
    end: 'Tapusin',
    addMoreTime: 'Magdagdag ng Oras',
    insertCoinToConnect: 'Maglagay ng Barya para Kumonekta',
    insertCoinsIntoSlot: 'Ilagay ang barya sa slot sa ibaba',
    coinDetected: 'May Barya na!',
    waitingForCoin: 'Naghihintay ng barya...',
    availableRates: 'Mga Rate:',
    redeemVoucher: 'Gamitin ang Voucher',
    enterVoucherCode: 'Ilagay ang voucher code sa ibaba',
    voucherCode: 'Voucher Code',
    connect: 'Kumonekta',
    yourTimeSaved: 'Na-save ang oras mo. Ituloy kapag handa ka na.',
    connectedSuccess: 'Konektado na!',
    youNowHaveAccess: 'Mayroon ka nang internet access para sa',
    ok: 'OK',
    min: 'min',
    unlimited: 'Walang Limit',
    dataUsed: 'nagamit'
  }
}

export default {
  name: 'PortalPage',

  setup() {
    const tab = ref('coin')
    const loading = ref(false)
    const pauseLoading = ref(false)
    const voucherCode = ref('')
    const voucherError = ref('')
    const coinInserted = ref(false)
    const coinAmount = ref(0)
    const selectedPlan = ref(null)
    const coinLoading = ref(false)
    const showSuccess = ref(false)
    const successMessage = ref('')
    const macAddress = ref('')
    const showAddTime = ref(false)
    const currentLang = ref(localStorage.getItem('portal_lang') || 'en')

    // Coin insertion mode state
    const insertionMode = ref(false)
    const insertionTimer = ref(45)
    const lastCoinDetected = ref(false)
    let insertionInterval = null
    let coinDetectionInterval = null
    let statusInterval = null
    let coinPollInterval = null

    // Audio context for tick sound
    let audioContext = null

    const playTickSound = () => {
      try {
        if (!audioContext) {
          audioContext = new (window.AudioContext || window.webkitAudioContext)()
        }
        const oscillator = audioContext.createOscillator()
        const gainNode = audioContext.createGain()

        oscillator.connect(gainNode)
        gainNode.connect(audioContext.destination)

        oscillator.frequency.value = 1000
        oscillator.type = 'sine'

        gainNode.gain.setValueAtTime(0.3, audioContext.currentTime)
        gainNode.gain.exponentialRampToValueAtTime(0.01, audioContext.currentTime + 0.1)

        oscillator.start(audioContext.currentTime)
        oscillator.stop(audioContext.currentTime + 0.1)
      } catch (e) {
        console.log('Audio not supported')
      }
    }

    // Computed translations
    const t = computed(() => translations[currentLang.value] || translations.en)

    // Toggle language
    const toggleLanguage = () => {
      currentLang.value = currentLang.value === 'en' ? 'fil' : 'en'
      localStorage.setItem('portal_lang', currentLang.value)
    }

    const deviceConfig = reactive({
      businessName: 'PesoWiFi Box',
      ssid: 'PesoWiFi_Hotspot',
      ownerName: '',
      contact: ''
    })

    const session = reactive({
      active: false,
      paused: false,
      remainingTime: 0,
      dataUsed: 0,
      dataLimit: 0,
      dataUsedPercent: 0
    })

    const ratePlans = ref([])

    // Branding settings
    const branding = reactive({
      business_name: 'PesoWiFi Box',
      tagline: 'Fast & Affordable Internet',
      logo_url: null,
      logo_width: 150,
      background_image_url: null,
      background_overlay: true,
      background_overlay_opacity: 0.5,
      primary_color: '#1976D2',
      secondary_color: '#424242',
      accent_color: '#FF5722',
      background_color: '#1976D2',
      text_color: '#212121',
      welcome_title: 'Welcome!',
      welcome_message: '',
      show_instructions: false,
      instructions_text: '',
      footer_text: 'Powered by PesoWiFi Box | Developed by I-Charj Corporation',
      show_footer: true,
      contact_phone: '',
      contact_email: '',
      show_contact: false,
      facebook_url: '',
      instagram_url: '',
      show_social: false,
      custom_css: ''
    })

    // Computed portal style based on branding
    const portalStyle = computed(() => {
      const style = {
        backgroundColor: branding.primary_color,
        '--primary-color': branding.primary_color,
        '--secondary-color': branding.secondary_color,
        '--accent-color': branding.accent_color,
        '--text-color': branding.text_color
      }
      if (branding.background_image_url) {
        style.backgroundImage = `url(${branding.background_image_url})`
        style.backgroundSize = 'cover'
        style.backgroundPosition = 'center'
        style.backgroundRepeat = 'no-repeat'
      } else {
        // Default gradient if no background image
        style.background = `linear-gradient(135deg, ${branding.primary_color} 0%, ${adjustColor(branding.primary_color, -30)} 100%)`
      }
      return style
    })

    // Helper to adjust color brightness
    const adjustColor = (hex, percent) => {
      const num = parseInt(hex.replace('#', ''), 16)
      const amt = Math.round(2.55 * percent)
      const R = (num >> 16) + amt
      const G = (num >> 8 & 0x00FF) + amt
      const B = (num & 0x0000FF) + amt
      return '#' + (
        0x1000000 +
        (R < 255 ? R < 1 ? 0 : R : 255) * 0x10000 +
        (G < 255 ? G < 1 ? 0 : G : 255) * 0x100 +
        (B < 255 ? B < 1 ? 0 : B : 255)
      ).toString(16).slice(1)
    }

    // Fetch branding settings
    const fetchBranding = async () => {
      try {
        const response = await api.get('/api/dashboard/portal/branding/')
        Object.assign(branding, response.data)

        // Inject custom CSS if provided
        if (branding.custom_css) {
          const styleEl = document.createElement('style')
          styleEl.id = 'portal-custom-css'
          styleEl.textContent = branding.custom_css
          document.head.appendChild(styleEl)
        }
      } catch (error) {
        console.error('Error fetching branding:', error)
      }
    }

    // Get MAC address from local storage or generate placeholder
    const getMacAddress = () => {
      let mac = localStorage.getItem('device_mac')
      if (!mac) {
        // In production, this would come from the backend based on IP
        mac = 'AUTO'
      }
      return mac
    }

    const checkStatus = async () => {
      try {
        const response = await api.get('/api/dashboard/portal/status/')
        const data = response.data

        if (data.mac_address) {
          macAddress.value = data.mac_address
          localStorage.setItem('device_mac', data.mac_address)
        }

        // Check for session using has_session or session object (handles both active and paused)
        if ((data.has_session || data.authorized) && data.session) {
          session.active = data.session.status === 'active'
          session.paused = data.session.is_paused || data.session.status === 'paused'
          session.remainingTime = data.session.time_remaining_seconds || 0
          session.dataUsed = data.session.data_used_bytes || 0
          session.dataLimit = data.session.data_limit_bytes || 0
          if (session.dataLimit > 0) {
            session.dataUsedPercent = session.dataUsed / session.dataLimit
          }
        } else {
          session.active = false
          session.paused = false
          if (data.rate_plans) {
            ratePlans.value = data.rate_plans
          }
        }

        if (data.device_config) {
          Object.assign(deviceConfig, data.device_config)
        }
      } catch (error) {
        console.error('Error checking status:', error)
      }
    }

    const redeemVoucher = async () => {
      if (!voucherCode.value) return

      loading.value = true
      voucherError.value = ''

      try {
        const mac = macAddress.value || getMacAddress()
        const response = await api.post('/api/dashboard/portal/redeem/', {
          code: voucherCode.value.toUpperCase(),
          mac_address: mac
        })

        if (response.data.success) {
          const plan = response.data.session?.rate_plan
          successMessage.value = plan
            ? `${plan.duration_minutes} minutes`
            : 'your session'
          showSuccess.value = true
          voucherCode.value = ''
        } else {
          voucherError.value = response.data.error || 'Failed to redeem voucher'
        }
      } catch (error) {
        voucherError.value = error.response?.data?.error || 'Invalid voucher code'
      } finally {
        loading.value = false
      }
    }

    const disconnect = async () => {
      loading.value = true

      try {
        const mac = macAddress.value || getMacAddress()
        await api.post('/api/dashboard/portal/disconnect/', {
          mac_address: mac
        })
        session.active = false
        session.paused = false
        await checkStatus()
      } catch (error) {
        console.error('Error disconnecting:', error)
      } finally {
        loading.value = false
      }
    }

    const pauseSession = async () => {
      pauseLoading.value = true

      try {
        const mac = macAddress.value || getMacAddress()
        const response = await api.post('/api/dashboard/portal/pause/', {
          mac_address: mac
        })

        if (response.data.success) {
          session.active = false
          session.paused = true
          session.remainingTime = response.data.time_remaining_seconds
        }
      } catch (error) {
        console.error('Error pausing session:', error)
      } finally {
        pauseLoading.value = false
      }
    }

    const resumeSession = async () => {
      pauseLoading.value = true

      try {
        const mac = macAddress.value || getMacAddress()
        const response = await api.post('/api/dashboard/portal/resume/', {
          mac_address: mac
        })

        if (response.data.success) {
          session.active = true
          session.paused = false
          session.remainingTime = response.data.time_remaining_seconds
        }
      } catch (error) {
        console.error('Error resuming session:', error)
      } finally {
        pauseLoading.value = false
      }
    }

    // Start coin insertion mode with 45-sec timer
    const startInsertionMode = async () => {
      // Clear any existing pending coins first
      try {
        await api.post('/api/dashboard/portal/coin-clear/')
      } catch (error) {
        console.error('Error clearing coins:', error)
      }

      insertionMode.value = true
      insertionTimer.value = 45
      coinAmount.value = 0
      lastCoinDetected.value = false

      // Start countdown timer
      insertionInterval = setInterval(() => {
        insertionTimer.value--
        if (insertionTimer.value <= 0) {
          // Timer expired - auto-start session if coins were inserted
          if (coinAmount.value > 0) {
            connectWithCoins()
          } else {
            cancelInsertionMode()
          }
        }
      }, 1000)

      // Start polling for coin detection
      startCoinDetection()
    }

    // Cancel insertion mode
    const cancelInsertionMode = async () => {
      insertionMode.value = false
      insertionTimer.value = 45
      coinAmount.value = 0
      lastCoinDetected.value = false

      if (insertionInterval) {
        clearInterval(insertionInterval)
        insertionInterval = null
      }
      if (coinDetectionInterval) {
        clearInterval(coinDetectionInterval)
        coinDetectionInterval = null
      }

      // Clear pending coins on server
      try {
        const mac = macAddress.value || getMacAddress()
        await api.post('/api/dashboard/portal/coin-clear/', {
          mac_address: mac
        })
      } catch (error) {
        console.error('Error clearing coins:', error)
      }
    }

    // Poll for coin detection during insertion mode
    const startCoinDetection = () => {
      let lastAmount = 0

      coinDetectionInterval = setInterval(async () => {
        try {
          const response = await api.get('/api/dashboard/portal/coin-status/')
          const currentAmount = response.data.amount || 0

          // Store MAC address if returned (for use when connecting)
          if (response.data.mac_address && !macAddress.value) {
            macAddress.value = response.data.mac_address
            localStorage.setItem('device_mac', response.data.mac_address)
          }

          if (currentAmount > lastAmount) {
            // New coin detected!
            coinAmount.value = currentAmount
            lastAmount = currentAmount
            lastCoinDetected.value = true
            playTickSound()

            // Reset timer to 45 seconds
            insertionTimer.value = 45

            // Hide "coin detected" message after 2 seconds
            setTimeout(() => {
              lastCoinDetected.value = false
            }, 2000)
          }
        } catch (error) {
          console.error('Error checking coin status:', error)
        }
      }, 500) // Poll every 500ms
    }

    // Connect with inserted coins
    const connectWithCoins = async () => {
      if (coinAmount.value <= 0) return

      coinLoading.value = true

      // Stop timers
      if (insertionInterval) {
        clearInterval(insertionInterval)
        insertionInterval = null
      }
      if (coinDetectionInterval) {
        clearInterval(coinDetectionInterval)
        coinDetectionInterval = null
      }

      try {
        const mac = macAddress.value || getMacAddress()
        const response = await api.post('/api/dashboard/portal/coin-insert/', {
          mac_address: mac,
          amount: coinAmount.value
        })

        if (response.data.success) {
          const plan = response.data.session?.rate_plan
          successMessage.value = plan
            ? (plan.duration_minutes
              ? `${plan.duration_minutes} minutes`
              : plan.data_limit_mb
                ? `${plan.data_limit_mb} MB`
                : 'unlimited access')
            : 'your session'
          showSuccess.value = true
          insertionMode.value = false
          coinAmount.value = 0
          coinInserted.value = false
        } else {
          console.error('Coin insert failed:', response.data.error)
        }
      } catch (error) {
        console.error('Error inserting coin:', error)
      } finally {
        coinLoading.value = false
      }
    }

    const formatTime = (seconds) => {
      if (!seconds || seconds <= 0) return '00:00'
      const hrs = Math.floor(seconds / 3600)
      const mins = Math.floor((seconds % 3600) / 60)
      const secs = seconds % 60

      if (hrs > 0) {
        return `${hrs}:${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`
      }
      return `${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`
    }

    const formatData = (bytes) => {
      if (!bytes) return '0 MB'
      const mb = bytes / (1024 * 1024)
      if (mb >= 1024) {
        return `${(mb / 1024).toFixed(1)} GB`
      }
      return `${mb.toFixed(1)} MB`
    }

    // Update timer every second when session is active (not paused)
    const startTimer = () => {
      statusInterval = setInterval(() => {
        if (session.active && !session.paused && session.remainingTime > 0) {
          session.remainingTime--
          if (session.remainingTime <= 0) {
            session.active = false
            session.paused = false
            checkStatus()
          }
        }
      }, 1000)
    }

    onMounted(() => {
      fetchBranding()
      checkStatus()
      startTimer()
      // Poll status every 30 seconds
      coinPollInterval = setInterval(checkStatus, 30000)
    })

    onUnmounted(() => {
      if (statusInterval) clearInterval(statusInterval)
      if (coinPollInterval) clearInterval(coinPollInterval)
      if (insertionInterval) clearInterval(insertionInterval)
      if (coinDetectionInterval) clearInterval(coinDetectionInterval)
    })

    return {
      tab,
      loading,
      pauseLoading,
      voucherCode,
      voucherError,
      coinInserted,
      coinAmount,
      selectedPlan,
      coinLoading,
      showSuccess,
      successMessage,
      showAddTime,
      deviceConfig,
      session,
      ratePlans,
      t,
      currentLang,
      toggleLanguage,
      // Branding
      branding,
      portalStyle,
      // Insertion mode
      insertionMode,
      insertionTimer,
      lastCoinDetected,
      startInsertionMode,
      cancelInsertionMode,
      connectWithCoins,
      // Other functions
      checkStatus,
      redeemVoucher,
      disconnect,
      pauseSession,
      resumeSession,
      formatTime,
      formatData
    }
  }
}
</script>

<style lang="scss" scoped>
.portal-page {
  min-height: 100vh;
  padding: 20px;
  display: flex;
  align-items: center;
  justify-content: center;
  position: relative;
}

.portal-overlay {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: #000;
  pointer-events: none;
  z-index: 0;
}

.portal-logo {
  object-fit: contain;
}

.portal-container {
  width: 100%;
  max-width: 400px;
  position: relative;
  z-index: 1;
}

.welcome-message {
  h4 {
    font-size: 20px;
    font-weight: 600;
    margin: 0;
  }
  p {
    font-size: 14px;
    margin: 0;
  }
}

.instructions-box {
  background: rgba(255, 255, 255, 0.1);
  border-radius: 12px;
  padding: 16px;
  backdrop-filter: blur(4px);
}

.contact-info {
  padding: 8px 0;
}

.social-links {
  .q-btn {
    margin: 0 4px;
  }
}

.portal-header {
  animation: fadeInDown 0.5s ease;
}

.portal-card {
  border-radius: 16px;
  animation: fadeInUp 0.5s ease;

  &.session-card {
    background: linear-gradient(135deg, #e8f5e9 0%, #c8e6c9 100%);
  }
}

.session-timer {
  background: rgba(255, 255, 255, 0.8);
  border-radius: 12px;
  padding: 16px;

  &.paused {
    background: rgba(255, 193, 7, 0.15);
    animation: pulse 2s infinite;
  }
}

@keyframes pulse {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.7; }
}

.coin-indicator {
  background: #f5f5f5;
  border-radius: 12px;
  border: 2px dashed #e0e0e0;
}

.insertion-timer {
  background: linear-gradient(135deg, #e3f2fd 0%, #bbdefb 100%);
  border-radius: 16px;
}

.coin-amount-display {
  background: linear-gradient(135deg, #e8f5e9 0%, #c8e6c9 100%);
  border-radius: 12px;
}

.timer-icon {
  animation: pulse-icon 1s ease-in-out infinite;
}

@keyframes pulse-icon {
  0%, 100% { transform: scale(1); }
  50% { transform: scale(1.1); }
}

.rate-plans {
  background: #fafafa;
  border-radius: 8px;
  padding: 8px;
}

.rate-plan-item {
  background: white;
  border-radius: 6px;
  border: 1px solid #e0e0e0;
  transition: all 0.2s ease;

  &:hover {
    border-color: #1976d2;
    background: #e3f2fd;
  }

  &.selected {
    border-color: #1976d2;
    background: #e3f2fd;
    box-shadow: 0 0 0 2px rgba(25, 118, 210, 0.2);
  }
}

.portal-footer {
  margin-top: 24px;
}

@keyframes fadeInDown {
  from {
    opacity: 0;
    transform: translateY(-20px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

@keyframes fadeInUp {
  from {
    opacity: 0;
    transform: translateY(20px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}
</style>
