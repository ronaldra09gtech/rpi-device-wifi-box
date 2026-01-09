<template>
  <q-layout view="lHh LpR lff" class="bg-grey-1">
    <!-- Header -->
    <q-header elevated class="bg-white text-grey-8">
      <q-toolbar class="q-py-sm">
        <q-btn
          flat
          dense
          round
          icon="menu"
          class="text-grey-7"
          aria-label="Toggle navigation menu"
          @click="toggleLeftDrawer"
        />

        <q-toolbar-title class="text-weight-bold">
          <span class="text-primary">Peso</span>WiFi Box
        </q-toolbar-title>

        <q-space />

        <!-- Breadcrumb (Desktop) -->
        <div class="breadcrumb-nav desktop-only q-mr-lg">
          <q-breadcrumbs active-color="primary" class="text-grey-6">
            <q-breadcrumbs-el icon="home" to="/portal/home" aria-label="Dashboard Home" />
            <q-breadcrumbs-el :label="currentPageTitle" />
          </q-breadcrumbs>
        </div>

        <!-- Quick Actions -->
        <q-btn
          flat
          round
          dense
          class="q-mr-sm"
          aria-label="View notifications"
        >
          <q-icon name="notifications_none" color="grey-7" />
          <q-badge v-if="notificationCount > 0" color="red" floating>{{ notificationCount }}</q-badge>
          <q-tooltip>Notifications</q-tooltip>
          <q-menu anchor="bottom right" self="top right" :offset="[0, 8]">
            <q-card style="min-width: 300px" class="notification-menu">
              <q-card-section class="row items-center q-pb-sm">
                <div class="text-subtitle1 text-weight-bold">Notifications</div>
                <q-space />
                <q-btn flat dense size="sm" color="primary" label="Mark all read" @click="markAllRead" />
              </q-card-section>
              <q-separator />
              <q-list v-if="notifications.length > 0">
                <q-item v-for="(notif, index) in notifications" :key="index" clickable v-close-popup>
                  <q-item-section avatar>
                    <q-icon :name="notif.icon" :color="notif.color" />
                  </q-item-section>
                  <q-item-section>
                    <q-item-label>{{ notif.title }}</q-item-label>
                    <q-item-label caption>{{ notif.time }}</q-item-label>
                  </q-item-section>
                </q-item>
              </q-list>
              <q-card-section v-else class="text-center text-grey-6">
                <q-icon name="notifications_off" size="32px" class="q-mb-sm" />
                <div>No new notifications</div>
              </q-card-section>
            </q-card>
          </q-menu>
        </q-btn>

        <q-btn
          flat
          round
          dense
          @click="refreshDashboard"
          class="q-mr-sm"
          :disabled="refreshing"
          aria-label="Refresh dashboard data"
        >
          <q-icon name="sync" color="grey-7" :class="{ 'rotate-icon': refreshing }" />
          <q-tooltip>Refresh Data</q-tooltip>
        </q-btn>

        <!-- User Menu -->
        <q-btn flat round dense aria-label="User menu">
          <q-avatar size="36px" color="primary" text-color="white">
            <span class="text-weight-medium">A</span>
          </q-avatar>
          <q-menu anchor="bottom right" self="top right" :offset="[0, 8]">
            <q-card class="user-menu-card" style="min-width: 220px">
              <q-card-section class="bg-primary text-white">
                <div class="text-subtitle1 text-weight-medium">Administrator</div>
                <div class="text-caption text-white-7">admin@pisowifi.local</div>
              </q-card-section>
              <q-list>
                <q-item clickable v-close-popup @click="showProfileDialog = true">
                  <q-item-section avatar>
                    <q-icon name="person_outline" color="grey-7" />
                  </q-item-section>
                  <q-item-section>Profile Settings</q-item-section>
                </q-item>
                <q-item clickable v-close-popup @click="showHelpDialog = true">
                  <q-item-section avatar>
                    <q-icon name="help_outline" color="grey-7" />
                  </q-item-section>
                  <q-item-section>Help & Support</q-item-section>
                </q-item>
                <q-separator />
                <q-item clickable v-close-popup @click="confirmLogout">
                  <q-item-section avatar>
                    <q-icon name="logout" color="negative" />
                  </q-item-section>
                  <q-item-section class="text-negative">Sign Out</q-item-section>
                </q-item>
              </q-list>
            </q-card>
          </q-menu>
        </q-btn>
      </q-toolbar>

      <!-- Mobile Breadcrumb -->
      <div class="mobile-breadcrumb mobile-only bg-grey-2 q-px-md q-py-xs">
        <q-breadcrumbs active-color="primary" class="text-grey-6 text-caption">
          <q-breadcrumbs-el icon="home" to="/portal/home" />
          <q-breadcrumbs-el :label="currentPageTitle" />
        </q-breadcrumbs>
      </div>
    </q-header>

    <!-- Sidebar -->
    <q-drawer
      v-model="leftDrawerOpen"
      show-if-above
      :width="260"
      :breakpoint="600"
      bordered
      class="bg-white sidebar-drawer"
      :mini="miniState && $q.screen.gt.sm"
      @mouseover="miniState = false"
      @mouseout="miniState = $q.screen.gt.md ? miniState : false"
      :behavior="$q.screen.lt.sm ? 'mobile' : 'desktop'"
      :overlay="$q.screen.lt.sm"
    >
      <q-scroll-area class="fit">
        <!-- Brand -->
        <div class="q-pa-lg q-pb-md">
          <div class="row items-center no-wrap">
            <q-avatar size="42px" color="primary" text-color="white" class="q-mr-md">
              <q-icon name="wifi" size="24px" />
            </q-avatar>
            <div v-show="!miniState">
              <div class="text-h6 text-weight-bold text-grey-9">PesoWiFi Box</div>
              <div class="text-caption text-grey-6">Admin Dashboard</div>
            </div>
          </div>
        </div>

        <q-separator class="q-mb-md" />

        <!-- Navigation -->
        <q-list padding>
          <q-item-label header class="text-grey-7 text-weight-medium q-pb-sm" v-show="!miniState">
            MAIN MENU
          </q-item-label>

          <NavItem
            v-for="item in mainMenuItems"
            :key="item.to"
            :icon="item.icon"
            :label="item.label"
            :to="item.to"
            :badge="item.badge"
            :badge-color="item.badgeColor"
            :mini="miniState"
            :active="isActiveRoute(item.to)"
          />

          <q-item-label header class="text-grey-7 text-weight-medium q-pt-lg q-pb-sm" v-show="!miniState">
            MANAGEMENT
          </q-item-label>

          <NavItem
            v-for="item in managementItems"
            :key="item.to"
            :icon="item.icon"
            :label="item.label"
            :to="item.to"
            :mini="miniState"
            :active="isActiveRoute(item.to)"
          />
        </q-list>

        <!-- Quick Stats Card -->
        <div class="q-pa-md" v-show="!miniState">
          <q-card class="bg-gradient-primary text-white" flat>
            <q-card-section>
              <div class="text-overline text-white-7">TODAY'S EARNINGS</div>
              <div class="text-h4 text-weight-bold q-my-sm">
                ₱{{ formatNumber(summary?.today_revenue) || '0.00' }}
              </div>
              <div class="row items-center">
                <q-icon name="trending_up" size="18px" class="q-mr-xs" />
                <span class="text-caption">{{ summary?.active_sessions || 0 }} active sessions</span>
              </div>
            </q-card-section>
          </q-card>
        </div>

        <!-- Device Status -->
        <div class="q-pa-md q-pt-none" v-show="!miniState">
          <div class="row items-center justify-between q-mb-sm">
            <div class="text-caption text-grey-6">DEVICE STATUS</div>
            <div class="text-caption text-grey-5" v-if="lastUpdated">
              <q-icon name="schedule" size="12px" class="q-mr-xs" />
              {{ lastUpdated }}
            </div>
          </div>
          <div class="row q-col-gutter-sm">
            <div class="col-6">
              <div class="status-chip bg-positive-soft text-positive">
                <q-icon name="wifi" size="16px" class="q-mr-xs" />
                AP Online
              </div>
            </div>
            <div class="col-6">
              <div class="status-chip bg-info-soft text-info">
                <q-icon name="people" size="16px" class="q-mr-xs" />
                {{ summary?.connected_clients || 0 }} Clients
              </div>
            </div>
          </div>
          <q-btn
            flat
            dense
            size="sm"
            color="grey-6"
            icon="refresh"
            label="Refresh"
            class="full-width q-mt-sm"
            @click="refreshDashboard"
            :loading="refreshing"
          />
        </div>

        <!-- Version Info -->
        <div class="q-pa-md text-center text-caption text-grey-5" v-show="!miniState">
          Version 1.0.0
        </div>
      </q-scroll-area>
    </q-drawer>

    <!-- Main Content -->
    <q-page-container>
      <router-view v-slot="{ Component }">
        <transition name="fade" mode="out-in">
          <component :is="Component" />
        </transition>
      </router-view>
    </q-page-container>

    <!-- Help Dialog -->
    <q-dialog v-model="showHelpDialog">
      <q-card style="min-width: 400px" class="modern-card">
        <q-card-section class="row items-center q-pb-none">
          <div class="text-h6 text-weight-bold">Help & Support</div>
          <q-space />
          <q-btn icon="close" flat round dense v-close-popup aria-label="Close" />
        </q-card-section>
        <q-card-section>
          <q-list>
            <q-item>
              <q-item-section avatar>
                <q-icon name="menu_book" color="primary" />
              </q-item-section>
              <q-item-section>
                <q-item-label>Documentation</q-item-label>
                <q-item-label caption>View user guides and tutorials</q-item-label>
              </q-item-section>
            </q-item>
            <q-item>
              <q-item-section avatar>
                <q-icon name="support_agent" color="primary" />
              </q-item-section>
              <q-item-section>
                <q-item-label>Contact Support</q-item-label>
                <q-item-label caption>support@pisowifi.local</q-item-label>
              </q-item-section>
            </q-item>
            <q-item>
              <q-item-section avatar>
                <q-icon name="bug_report" color="warning" />
              </q-item-section>
              <q-item-section>
                <q-item-label>Report Issue</q-item-label>
                <q-item-label caption>Submit bug reports or feedback</q-item-label>
              </q-item-section>
            </q-item>
          </q-list>
        </q-card-section>
        <q-card-actions align="right" class="q-pa-md">
          <q-btn flat label="Close" color="grey-7" v-close-popup />
        </q-card-actions>
      </q-card>
    </q-dialog>

    <!-- Profile Dialog -->
    <q-dialog v-model="showProfileDialog">
      <q-card style="min-width: 400px" class="modern-card">
        <q-card-section class="row items-center q-pb-none">
          <div class="text-h6 text-weight-bold">Profile Settings</div>
          <q-space />
          <q-btn icon="close" flat round dense v-close-popup aria-label="Close" />
        </q-card-section>
        <q-card-section>
          <div class="text-center q-mb-md">
            <q-avatar size="80px" color="primary" text-color="white">
              <span class="text-h4">A</span>
            </q-avatar>
          </div>
          <q-list>
            <q-item>
              <q-item-section>
                <q-item-label caption>Username</q-item-label>
                <q-item-label>admin</q-item-label>
              </q-item-section>
            </q-item>
            <q-item>
              <q-item-section>
                <q-item-label caption>Email</q-item-label>
                <q-item-label>admin@pisowifi.local</q-item-label>
              </q-item-section>
            </q-item>
            <q-item>
              <q-item-section>
                <q-item-label caption>Role</q-item-label>
                <q-item-label>Administrator</q-item-label>
              </q-item-section>
            </q-item>
          </q-list>
        </q-card-section>
        <q-card-actions align="right" class="q-pa-md">
          <q-btn flat label="Change Password" color="primary" />
          <q-btn flat label="Close" color="grey-7" v-close-popup />
        </q-card-actions>
      </q-card>
    </q-dialog>
  </q-layout>
</template>

<script>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { mapGetters, mapActions } from 'vuex'
import { useRoute } from 'vue-router'
import NavItem from 'src/components/NavItem.vue'

export default {
  name: 'DashLayout',
  components: { NavItem },

  setup() {
    const route = useRoute()
    const leftDrawerOpen = ref(true)
    const searchQuery = ref('')
    const refreshing = ref(false)
    const miniState = ref(false)
    const showHelpDialog = ref(false)
    const showProfileDialog = ref(false)
    const lastUpdatedTime = ref(new Date())

    const lastUpdated = computed(() => {
      const now = new Date()
      const diff = Math.floor((now - lastUpdatedTime.value) / 1000)
      if (diff < 60) return 'Just now'
      if (diff < 3600) return `${Math.floor(diff / 60)}m ago`
      if (diff < 86400) return `${Math.floor(diff / 3600)}h ago`
      return lastUpdatedTime.value.toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit' })
    })

    const mainMenuItems = [
      { icon: 'dashboard', label: 'Dashboard', to: '/portal/home' },
      { icon: 'devices', label: 'Connected Devices', to: '/portal/devices' },
      { icon: 'wifi_tethering', label: 'Sessions', to: '/portal/sessions' },
      { icon: 'receipt_long', label: 'Transactions', to: '/portal/transactions' },
      { icon: 'confirmation_number', label: 'Vouchers', to: '/portal/vouchers' },
      { icon: 'insights', label: 'Analytics', to: '/portal/analytics' },
      { icon: 'history', label: 'Logs', to: '/portal/logs' }
    ]

    const managementItems = [
      { icon: 'palette', label: 'Branding', to: '/portal/branding' },
      { icon: 'tune', label: 'Settings', to: '/portal/settings' }
    ]

    const notifications = ref([
      { icon: 'wifi', color: 'positive', title: 'New session started', time: '2 min ago' },
      { icon: 'attach_money', color: 'primary', title: 'Payment received - ₱10.00', time: '5 min ago' },
      { icon: 'warning', color: 'warning', title: 'Session expiring soon', time: '10 min ago' }
    ])

    const notificationCount = computed(() => notifications.value.length)

    const currentPageTitle = computed(() => {
      const path = route.path
      const allItems = [...mainMenuItems, ...managementItems]
      const item = allItems.find(i => i.to === path)
      return item?.label || 'Dashboard'
    })

    const isActiveRoute = (to) => {
      return route.path === to
    }

    return {
      leftDrawerOpen,
      searchQuery,
      refreshing,
      miniState,
      showHelpDialog,
      showProfileDialog,
      mainMenuItems,
      managementItems,
      notifications,
      notificationCount,
      currentPageTitle,
      isActiveRoute,
      lastUpdated,
      lastUpdatedTime,
      toggleLeftDrawer() {
        leftDrawerOpen.value = !leftDrawerOpen.value
      },
      markAllRead() {
        notifications.value = []
      }
    }
  },

  computed: {
    ...mapGetters('dashboard', ['summary']),
    ...mapGetters('auth', ['isAuthenticated'])
  },

  methods: {
    ...mapActions('dashboard', ['fetchSummary']),

    formatNumber(value) {
      if (!value) return '0.00'
      return parseFloat(value).toFixed(2)
    },

    async refreshDashboard() {
      this.refreshing = true
      try {
        await this.fetchSummary()
        this.lastUpdatedTime = new Date()
        this.$q.notify({
          type: 'positive',
          message: 'Dashboard refreshed',
          icon: 'check_circle',
          timeout: 1500,
          position: 'top'
        })
      } catch (error) {
        this.$q.notify({
          type: 'negative',
          message: 'Failed to refresh dashboard',
          icon: 'error',
          position: 'top'
        })
      } finally {
        setTimeout(() => {
          this.refreshing = false
        }, 1000)
      }
    },

    confirmLogout() {
      this.$q.dialog({
        title: 'Sign Out',
        message: 'Are you sure you want to sign out?',
        cancel: { label: 'Cancel', flat: true },
        ok: { label: 'Sign Out', color: 'negative' },
        persistent: true
      }).onOk(() => {
        this.logout()
      })
    },

    logout() {
      this.$store.dispatch('auth/signOut')
      this.$router.push('/login')
    }
  },

  mounted() {
    if (!this.isAuthenticated) {
      this.$router.push('/login')
      return
    }
    this.fetchSummary()
    this.refreshInterval = setInterval(() => {
      this.fetchSummary()
    }, 60000)
  },

  beforeUnmount() {
    if (this.refreshInterval) {
      clearInterval(this.refreshInterval)
    }
  }
}
</script>

<style lang="scss" scoped>
.bg-gradient-primary {
  background: linear-gradient(135deg, #6366f1 0%, #8b5cf6 100%);
}

.text-white-7 {
  color: rgba(255, 255, 255, 0.7);
}

.status-chip {
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 6px 10px;
  border-radius: 8px;
  font-size: 11px;
  font-weight: 600;
}

.bg-positive-soft {
  background: rgba(16, 185, 129, 0.12);
}

.bg-info-soft {
  background: rgba(59, 130, 246, 0.12);
}

.rotate-icon {
  animation: rotate 1s linear infinite;
}

@keyframes rotate {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
}

.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.15s ease;
}

.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}

.user-menu-card {
  border-radius: 12px;
  overflow: hidden;
}

.modern-card {
  border-radius: 16px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.08);
  border: 1px solid rgba(0, 0, 0, 0.05);
}

.notification-menu {
  border-radius: 12px;
  overflow: hidden;
}

.breadcrumb-nav {
  font-size: 14px;
}

.mobile-breadcrumb {
  border-bottom: 1px solid rgba(0, 0, 0, 0.05);
}

// Mobile specific styles
@media (max-width: 599px) {
  .mobile-only {
    display: block !important;
  }
  .desktop-only {
    display: none !important;
  }
}

@media (min-width: 600px) {
  .mobile-only {
    display: none !important;
  }
}

// Skip link for accessibility
.skip-link {
  position: absolute;
  top: -40px;
  left: 0;
  background: #6366f1;
  color: white;
  padding: 8px;
  z-index: 100;

  &:focus {
    top: 0;
  }
}
</style>
