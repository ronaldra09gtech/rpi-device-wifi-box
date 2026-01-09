import {boot} from 'quasar/wrappers'
import axios from 'axios'
import { Cookies } from 'quasar'
import GAuth from 'vue3-google-oauth2';
import vue3GoogleLogin from 'vue3-google-login'
import gAuth from 'vue3-google-auth';

// Be careful when using SSR for cross-request state pollution
// due to creating a Singleton instance here;
// If any client changes this (global) instance, it might be a
// good idea to move this instance creation inside of the
// "export default () => {}" function below (which runs individually
// for each client)
export let BackendURL
if (process.env.NODE_ENV == 'production') {
  // Use relative URL in production (same origin)
  BackendURL = ''
} else {
  BackendURL = 'http://127.0.0.1:8000'
}
const api = axios.create({baseURL: BackendURL})
api.defaults.xsrfCookieName = 'csrftoken'
api.defaults.xsrfHeaderName = 'X-CSRFToken'
api.defaults.withCredentials = true

// Token refresh state management
let isRefreshing = false
let failedQueue = []
const MAX_QUEUE_SIZE = 50  // Prevent memory issues from too many queued requests
const REFRESH_TIMEOUT = 10000  // 10 second timeout for refresh

const processQueue = (error, token = null) => {
  const queue = [...failedQueue]  // Copy to avoid issues during iteration
  failedQueue = []  // Clear immediately to prevent memory leaks

  queue.forEach(prom => {
    if (error) {
      prom.reject(error)
    } else {
      prom.resolve(token)
    }
  })
}

const resetRefreshState = () => {
  isRefreshing = false
  failedQueue = []
}

// Response interceptor for handling 401 errors and token refresh
api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config

    // If error is 401 and we haven't tried to refresh yet
    if (error.response?.status === 401 && !originalRequest._retry) {
      // Skip refresh for login/logout/refresh endpoints
      if (originalRequest.url?.includes('/auth/login') ||
          originalRequest.url?.includes('/auth/logout') ||
          originalRequest.url?.includes('/auth/token-refresh')) {
        return Promise.reject(error)
      }

      if (isRefreshing) {
        // Prevent queue from growing too large (memory protection)
        if (failedQueue.length >= MAX_QUEUE_SIZE) {
          return Promise.reject(new Error('Too many pending requests'))
        }

        // If already refreshing, queue this request
        return new Promise((resolve, reject) => {
          failedQueue.push({ resolve, reject })
        }).then(token => {
          originalRequest.headers['Authorization'] = 'Bearer ' + token
          return api(originalRequest)
        }).catch(err => {
          return Promise.reject(err)
        })
      }

      originalRequest._retry = true
      isRefreshing = true

      const refreshToken = Cookies.get('refresh_token')

      if (!refreshToken) {
        resetRefreshState()
        window.location.href = '/login?session=expired'
        return Promise.reject(error)
      }

      try {
        // Decode refresh token with error handling
        let decodedRefresh
        try {
          decodedRefresh = window.atob(refreshToken)
        } catch (decodeError) {
          console.error('Failed to decode refresh token:', decodeError)
          throw new Error('Invalid refresh token format')
        }

        // Add timeout to refresh request
        const controller = new AbortController()
        const timeoutId = setTimeout(() => controller.abort(), REFRESH_TIMEOUT)

        const response = await axios.post(`${BackendURL}/auth/token-refresh/`, {
          refresh: decodedRefresh
        }, {
          signal: controller.signal
        })

        clearTimeout(timeoutId)

        if (response.data.access) {
          const newToken = response.data.access
          api.defaults.headers.common['Authorization'] = 'Bearer ' + newToken
          originalRequest.headers['Authorization'] = 'Bearer ' + newToken

          processQueue(null, newToken)
          isRefreshing = false

          return api(originalRequest)
        } else {
          throw new Error('No access token in refresh response')
        }
      } catch (refreshError) {
        processQueue(refreshError, null)
        resetRefreshState()

        // Clear auth and redirect to login
        Cookies.remove('refresh_token')
        api.defaults.headers.common['Authorization'] = ''

        // Don't redirect if it was an abort (timeout)
        if (refreshError.name !== 'AbortError') {
          window.location.href = '/login?session=expired'
        }

        return Promise.reject(refreshError)
      }
    }

    return Promise.reject(error)
  }
)

// You have created a new client application that uses libraries
// for user authentication or authorization that will soon be deprecated.
// New clients must use the new libraries instead; existing clients must also migrate before these libraries are deprecated

export default boot(({app}) => {
  const gAuthOption = {
    clientId: '136056785726-gn72i7vb1on5hqkk24vmg0q383tcfmnc.apps.googleusercontent.com',
  }
  // const $gAuth = gAuth.createGAuth({
  //   clientId: '587303713609-m9mpmgufra1l7m3qfa1dffa58ni1ub40.apps.googleusercontent.com',
  //   scope: 'email',
  //   prompt: 'select_account',
  // });

  // for use inside Vue files (Options API) through this.$axios and this.$api

  app.config.globalProperties.$axios = axios
  // ^ ^ ^ this will allow you to use this.$axios (for Vue Options API form)
  //       so you won't necessarily have to import axios in each vue file

  app.config.globalProperties.$api = api
  // ^ ^ ^ this will allow you to use this.$api (for Vue Options API form)
  //       so you can easily perform requests against your app's API

  // app.config.globalProperties.$gAuth = GAuth
  app.use(vue3GoogleLogin, gAuthOption)
  // app.use(GAuth,gAuthOption)
  // app.use($gAuth)
})


export {api}
