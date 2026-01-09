<template>
  <q-page class="login-page flex flex-center">
    <div class="login-container" role="main" aria-labelledby="login-title">
      <!-- Logo/Header -->
      <div class="text-center q-mb-xl">
        <div class="logo-wrapper q-mb-lg">
          <q-avatar size="96px" color="white" text-color="primary" class="logo-avatar">
            <q-icon name="wifi" size="56px" />
          </q-avatar>
          <div class="logo-pulse"></div>
        </div>
        <h1 id="login-title" class="text-h4 text-weight-bold text-white q-mb-xs">PesoWiFi Box</h1>
        <p class="text-body1 text-white-7 q-mb-none">Admin Dashboard</p>
      </div>

      <!-- Login Card -->
      <q-card class="login-card">
        <q-card-section class="q-pa-lg">
          <!-- Error Banner -->
          <transition name="shake">
            <q-banner
              v-if="loginError"
              class="error-banner q-mb-md"
              rounded
              dense
            >
              <template v-slot:avatar>
                <q-icon name="error" color="negative" size="24px" />
              </template>
              <div class="text-weight-medium text-negative">{{ loginError }}</div>
              <template v-slot:action>
                <q-btn flat dense round icon="close" size="sm" @click="loginError = ''" />
              </template>
            </q-banner>
          </transition>

          <q-form
            id="login-form"
            @submit.prevent="onSubmit"
            class="q-gutter-lg"
            aria-label="Login form"
            ref="loginForm"
          >
            <!-- Username Field -->
            <div class="form-field">
              <label class="field-label" for="username">
                <q-icon name="person" size="16px" class="q-mr-xs" />
                Username
              </label>
              <q-input
                id="username"
                v-model="login.username"
                placeholder="Enter your username"
                outlined
                class="modern-input"
                :rules="[val => !!val || 'Username is required']"
                autocomplete="username"
                aria-required="true"
                :error="usernameError"
                :error-message="usernameErrorMsg"
                @focus="usernameError = false"
                lazy-rules
              >
                <template v-slot:prepend>
                  <q-icon name="person_outline" color="grey-6" aria-hidden="true" />
                </template>
              </q-input>
            </div>

            <!-- Password Field -->
            <div class="form-field">
              <label class="field-label" for="password">
                <q-icon name="lock" size="16px" class="q-mr-xs" />
                Password
              </label>
              <q-input
                id="password"
                v-model="login.password"
                :type="showPassword ? 'text' : 'password'"
                placeholder="Enter your password"
                outlined
                class="modern-input"
                :rules="[val => !!val || 'Password is required']"
                autocomplete="current-password"
                aria-required="true"
                :error="passwordError"
                :error-message="passwordErrorMsg"
                @focus="passwordError = false"
                lazy-rules
              >
                <template v-slot:prepend>
                  <q-icon name="lock_outline" color="grey-6" aria-hidden="true" />
                </template>
                <template v-slot:append>
                  <q-btn
                    flat
                    round
                    dense
                    size="sm"
                    :icon="showPassword ? 'visibility_off' : 'visibility'"
                    :color="showPassword ? 'primary' : 'grey-6'"
                    @click="showPassword = !showPassword"
                    :aria-label="showPassword ? 'Hide password' : 'Show password'"
                    tabindex="0"
                    class="password-toggle"
                  >
                    <q-tooltip>{{ showPassword ? 'Hide password' : 'Show password' }}</q-tooltip>
                  </q-btn>
                </template>
              </q-input>
            </div>

            <!-- Remember Me -->
            <div class="form-field">
              <div class="row items-center justify-between">
                <q-checkbox
                  v-model="remember"
                  label="Remember me"
                  color="primary"
                  dense
                  class="remember-checkbox"
                  aria-describedby="remember-hint"
                />
                <span id="remember-hint" class="sr-only">Check this to stay logged in on this device</span>
              </div>
            </div>

            <!-- Sign In Button -->
            <div class="form-field">
              <q-btn
                type="submit"
                color="primary"
                class="full-width btn-signin"
                size="lg"
                :loading="loading"
                :disabled="loading"
                no-caps
                unelevated
                aria-label="Sign in to your account"
              >
                <q-icon name="login" class="q-mr-sm" v-if="!loading" />
                <span v-if="!loading">Sign In</span>
                <template v-slot:loading>
                  <q-spinner-dots color="white" size="24px" />
                  <span class="q-ml-sm">Signing in...</span>
                </template>
              </q-btn>
            </div>

          </q-form>
        </q-card-section>
      </q-card>

      <!-- Footer -->
      <div class="text-center q-mt-lg">
        <p class="text-caption text-white-5 q-mb-none">
          PesoWiFi Box Admin v1.0.0
        </p>
        <p class="text-caption text-white-4 q-mt-xs q-mb-none">
          Developed by I-Charj Corporation
        </p>
      </div>
    </div>
  </q-page>
</template>

<script>
import { Cookies } from 'quasar'
import { mapActions, mapGetters } from 'vuex'

export default {
  name: 'LoginPage',

  data() {
    return {
      login: {
        username: '',
        password: ''
      },
      remember: false,
      showPassword: false,
      loading: false,
      loginError: '',
      usernameError: false,
      usernameErrorMsg: '',
      passwordError: false,
      passwordErrorMsg: ''
    }
  },

  computed: {
    ...mapGetters('auth', ['isAuthenticated'])
  },

  methods: {
    ...mapActions('auth', ['doLogin']),

    async onSubmit() {
      // Validate form first
      const isValid = await this.$refs.loginForm.validate()
      if (!isValid) {
        return
      }

      this.loading = true
      this.loginError = ''
      this.usernameError = false
      this.passwordError = false

      try {
        await this.doLogin(this.login)

        // Save credentials if remember me is checked
        if (this.remember) {
          const expireIn = new Date(new Date().getTime() + 30 * 86400000)
          Cookies.set('credential', {
            user: window.btoa(this.login.username),
            pass: window.btoa(this.login.password)
          }, { expires: expireIn })
        } else {
          Cookies.remove('credential')
        }

        // Show success notification
        this.$q.notify({
          type: 'positive',
          message: 'Login successful',
          caption: 'Welcome back!',
          icon: 'check_circle',
          position: 'top',
          timeout: 2000
        })

        const toPath = this.$route.query.to || '/portal'
        this.$router.push(toPath)
      } catch (err) {
        const message = err.response?.data?.detail || 'Invalid username or password'

        // Set the visible error banner
        this.loginError = message

        // Also show specific field errors if possible
        if (message.toLowerCase().includes('username')) {
          this.usernameError = true
          this.usernameErrorMsg = 'Please check your username'
        } else if (message.toLowerCase().includes('password')) {
          this.passwordError = true
          this.passwordErrorMsg = 'Please check your password'
        }

        // Also show toast notification for visibility
        this.$q.notify({
          type: 'negative',
          message: 'Login Failed',
          caption: message,
          icon: 'error',
          position: 'top',
          timeout: 5000,
          actions: [
            { label: 'Dismiss', color: 'white', handler: () => {} }
          ]
        })
      } finally {
        this.loading = false
      }
    }
  },

  created() {
    // Redirect if already authenticated
    if (this.isAuthenticated) {
      this.$router.push('/portal')
      return
    }

    // Check for session expired message
    if (this.$route.query.session === 'expired') {
      this.loginError = 'Your session has expired. Please sign in again.'
      this.$q.notify({
        type: 'warning',
        message: 'Session Expired',
        caption: 'Please sign in again to continue.',
        icon: 'schedule',
        position: 'top',
        timeout: 5000
      })
    }

    // Load saved credentials
    const cred = Cookies.get('credential')
    if (cred) {
      this.login.username = window.atob(cred.user)
      this.login.password = window.atob(cred.pass)
      this.remember = true
    }
  }
}
</script>

<style lang="scss" scoped>
.login-page {
  min-height: 100vh;
  background: linear-gradient(135deg, #6366f1 0%, #8b5cf6 50%, #a855f7 100%);
  position: relative;
  overflow: hidden;

  &::before {
    content: '';
    position: absolute;
    top: -50%;
    left: -50%;
    width: 200%;
    height: 200%;
    background: radial-gradient(circle, rgba(255,255,255,0.1) 0%, transparent 50%);
    animation: pulse-bg 15s ease-in-out infinite;
  }
}

@keyframes pulse-bg {
  0%, 100% {
    transform: translate(0, 0);
  }
  50% {
    transform: translate(5%, 5%);
  }
}

.login-container {
  width: 100%;
  max-width: 420px;
  padding: 24px;
  position: relative;
  z-index: 1;
}

.logo-wrapper {
  position: relative;
  display: inline-block;
}

.logo-avatar {
  box-shadow: 0 8px 32px rgba(99, 102, 241, 0.4);
  position: relative;
  z-index: 2;
}

.logo-pulse {
  position: absolute;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  width: 96px;
  height: 96px;
  border-radius: 50%;
  background: rgba(255, 255, 255, 0.2);
  animation: pulse 2s ease-in-out infinite;
}

@keyframes pulse {
  0%, 100% {
    transform: translate(-50%, -50%) scale(1);
    opacity: 0.6;
  }
  50% {
    transform: translate(-50%, -50%) scale(1.3);
    opacity: 0;
  }
}

.login-card {
  border-radius: 20px;
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.2);
  background: white;
  backdrop-filter: blur(10px);
}

.error-banner {
  background: #fef2f2;
  border: 1px solid #fecaca;
  animation: shake 0.5s ease-in-out;
}

.shake-enter-active {
  animation: shake 0.5s ease-in-out;
}

.shake-leave-active {
  animation: fadeOut 0.3s ease-out;
}

@keyframes shake {
  0%, 100% { transform: translateX(0); }
  10%, 30%, 50%, 70%, 90% { transform: translateX(-5px); }
  20%, 40%, 60%, 80% { transform: translateX(5px); }
}

@keyframes fadeOut {
  from { opacity: 1; }
  to { opacity: 0; }
}

.form-field {
  .field-label {
    display: flex;
    align-items: center;
    font-size: 13px;
    font-weight: 600;
    color: #374151;
    margin-bottom: 8px;
  }
}

.modern-input {
  :deep(.q-field__control) {
    border-radius: 12px;
    height: 48px;
  }

  :deep(.q-field__control:before) {
    border-color: #e5e7eb;
  }

  :deep(.q-field__control:hover:before) {
    border-color: #6366f1;
  }

  :deep(.q-field--focused .q-field__control:before) {
    border-color: #6366f1;
    border-width: 2px;
  }

  :deep(input) {
    font-size: 15px;
  }

  :deep(input::placeholder) {
    color: #9ca3af;
  }
}

.password-toggle {
  transition: all 0.2s ease;

  &:hover {
    background: rgba(99, 102, 241, 0.1);
  }
}

.remember-checkbox {
  :deep(.q-checkbox__label) {
    font-size: 14px;
    color: #6b7280;
  }
}

.btn-signin {
  height: 52px;
  border-radius: 12px;
  font-size: 16px;
  font-weight: 600;
  letter-spacing: 0.5px;
  transition: all 0.3s ease;

  &:hover:not(:disabled) {
    transform: translateY(-2px);
    box-shadow: 0 8px 25px rgba(99, 102, 241, 0.4);
  }

  &:active:not(:disabled) {
    transform: translateY(0);
  }
}


// Screen reader only content
.sr-only {
  position: absolute;
  width: 1px;
  height: 1px;
  padding: 0;
  margin: -1px;
  overflow: hidden;
  clip: rect(0, 0, 0, 0);
  white-space: nowrap;
  border: 0;
}

// Text colors for dark background
.text-white-7 {
  color: rgba(255, 255, 255, 0.7);
}

.text-white-5 {
  color: rgba(255, 255, 255, 0.5);
}

.text-white-4 {
  color: rgba(255, 255, 255, 0.4);
}

// Mobile responsiveness
@media (max-width: 480px) {
  .login-container {
    padding: 16px;
  }

  .login-card {
    border-radius: 16px;

    :deep(.q-card__section) {
      padding: 20px !important;
    }
  }

  .logo-avatar {
    width: 80px !important;
    height: 80px !important;

    :deep(.q-icon) {
      font-size: 44px !important;
    }
  }

  .logo-pulse {
    width: 80px;
    height: 80px;
  }

  h1 {
    font-size: 1.5rem !important;
  }

  .btn-signin {
    height: 48px;
  }

  .credentials-hint {
    flex-direction: column;
    align-items: center;
    text-align: center;

    .q-icon {
      margin-bottom: 8px;
    }
  }
}

// Reduced motion preference
@media (prefers-reduced-motion: reduce) {
  .logo-pulse,
  .login-page::before {
    animation: none;
  }

  .btn-signin {
    transition: none;

    &:hover:not(:disabled) {
      transform: none;
    }
  }
}
</style>
