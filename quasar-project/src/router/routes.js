
const routes = [
  // Captive Portal - Root path for WiFi customers (wlan0)
  {
    path: '/',
    component: () => import('layouts/PortalLayout.vue'),
    children: [
      { path: '', component: () => import('pages/Portal.vue') },
    ]
  },
  // Admin Login
  {
    path: '/login',
    component: () => import('layouts/EmptyLayout.vue'),
    children: [
      { path: '', component: () => import('pages/Login.vue') },
    ]
  },
  // RPi Local Dashboard (Admin) - renamed from /dashboard to /portal
  {
    path: '/portal',
    component: () => import('layouts/DashLayout.vue'),
    meta: { requiresAuth: true },
    children: [
      { path: '', redirect: '/portal/home' },
      { path: 'home', component: () => import('pages/dashboard/Index.vue') },
      { path: 'devices', component: () => import('pages/dashboard/ConnectedDevices.vue') },
      { path: 'sessions', component: () => import('pages/dashboard/Sessions.vue') },
      { path: 'transactions', component: () => import('pages/dashboard/Transactions.vue') },
      { path: 'vouchers', component: () => import('pages/dashboard/Vouchers.vue') },
      { path: 'analytics', component: () => import('pages/dashboard/Analytics.vue') },
      { path: 'logs', component: () => import('pages/dashboard/Logs.vue') },
      { path: 'settings', component: () => import('pages/dashboard/Settings/Index.vue') },
      { path: 'branding', component: () => import('pages/dashboard/Branding.vue') },
    ]
  },

  // Always leave this as last one
  {
    path: '/:catchAll(.*)*',
    component: () => import('pages/ErrorNotFound.vue')
  }
]

export default routes
