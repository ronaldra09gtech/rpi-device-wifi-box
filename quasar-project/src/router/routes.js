
const routes = [
  // Root redirect - go to login (eth0 admin access)
  {
    path: '/',
    redirect: '/login'
  },
  // Captive Portal - Only for WiFi users (wlan0)
  {
    path: '/portal',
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
  // Admin Dashboard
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
      { path: 'settings', component: () => import('pages/dashboard/Settings/Index.vue') },
    ]
  },

  // Always leave this as last one
  {
    path: '/:catchAll(.*)*',
    component: () => import('pages/ErrorNotFound.vue')
  }
]

export default routes
