
const routes = [
  {
    path: '/',
    component: () => import('layouts/HomeLayout.vue'),
    children: [
      { path: '', component: () => import('pages/Index.vue') },
    ]
  },
  {
    path: '/',
    component: () => import('layouts/EmptyLayout.vue'),
    children: [
      { path: 'login', component: () => import('pages/Login.vue') },
      { path: 'sign-up', component: () => import('pages/SignUp.vue') },
      { path: 'forgot-password', component: () => import('pages/ForgotPassword.vue') },
      { path: 'new-password', component: () => import('pages/NewPassword.vue') },
      { path: 'msg', component: () => import('pages/Msg.vue') },
      { path: 'email-verify', component: () => import('pages/msg/email-verify.vue') },
      { path: 'request-password', component: () => import('pages/msg/password-request.vue') },
      { path: 'request-email', component: () => import('pages/msg/success-register.vue') },
      { path: 'sign-out', component: () => import('pages/SignOut.vue') },
    ]
  },
  {
    path: '/dashboard',
    component: () => import('layouts/DashLayout.vue'),
    children: [
      { path: '', component: () => import('pages/dashboard/Route.vue') },
      { path: 'home', component: () => import('pages/dashboard/Index.vue') },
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
