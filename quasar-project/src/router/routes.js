
const routes = [
  // Captive Portal - Main entry point for WiFi users
  {
    path: '/',
    component: () => import('layouts/PortalLayout.vue'),
    children: [
      { path: '', component: () => import('pages/Portal.vue') },
      { path: 'portal', component: () => import('pages/Portal.vue') },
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
  {
    path: '/dashboard',
    component: () => import('layouts/DashLayout.vue'),
    meta: { requiresAuth: true },
    children: [
      { path: '', redirect: '/dashboard/home' },
      { path: 'home', component: () => import('pages/dashboard/Index.vue') },
      { path: 'sessions', component: () => import('pages/dashboard/Sessions.vue') },
      { path: 'vouchers', component: () => import('pages/dashboard/Vouchers.vue') },
      { path: 'analytics', component: () => import('pages/dashboard/Analytics.vue') },
      { path: 'logs', component: () => import('pages/dashboard/Logs.vue') },
      { path: 'devices', component: () => import('pages/dashboard/Devices.vue') },
      { path: 'settings', component: () => import('pages/dashboard/Settings/Index.vue') },
    ]
  },

  // Always leave this as last one,
  // but you can also remove it
  {
    path: '/:catchAll(.*)*',
    component: () => import('pages/ErrorNotFound.vue')
  }
]

export default routes
