<template>
  <q-page class="login-page flex flex-center">
    <div class="login-container">
      <!-- Logo/Header -->
      <div class="text-center q-mb-lg">
        <q-avatar size="80px" color="primary" text-color="white" class="q-mb-md">
          <q-icon name="wifi" size="48px" />
        </q-avatar>
        <h1 class="text-h5 text-weight-bold text-grey-9 q-mb-xs">PisoWiFi Admin</h1>
        <p class="text-body2 text-grey-6 q-mb-none">Sign in to manage your device</p>
      </div>

      <!-- Login Card -->
      <q-card class="login-card" flat bordered>
        <q-card-section>
          <q-form @submit.prevent="onSubmit" class="q-gutter-md">
            <q-input
              v-model="login.username"
              label="Username"
              outlined
              dense
              :rules="[val => !!val || 'Username is required']"
            >
              <template v-slot:prepend>
                <q-icon name="person" color="grey-6" />
              </template>
            </q-input>

            <q-input
              v-model="login.password"
              :type="showPassword ? 'text' : 'password'"
              label="Password"
              outlined
              dense
              :rules="[val => !!val || 'Password is required']"
            >
              <template v-slot:prepend>
                <q-icon name="lock" color="grey-6" />
              </template>
              <template v-slot:append>
                <q-icon
                  :name="showPassword ? 'visibility_off' : 'visibility'"
                  class="cursor-pointer"
                  color="grey-6"
                  @click="showPassword = !showPassword"
                />
              </template>
            </q-input>

            <q-checkbox
              v-model="remember"
              label="Remember me"
              color="primary"
              dense
              class="text-grey-7"
            />

            <q-btn
              type="submit"
              color="primary"
              label="Sign In"
              class="full-width"
              size="lg"
              :loading="loading"
              no-caps
            />
          </q-form>
        </q-card-section>
      </q-card>

      <!-- Footer -->
      <div class="text-center q-mt-lg">
        <p class="text-caption text-grey-5 q-mb-none">
          PisoWiFi Admin Dashboard v1.0.0
        </p>
      </div>
    </div>
  </q-page>
</template>

<script>
import { ref } from 'vue'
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
      loading: false
    }
  },

  computed: {
    ...mapGetters('auth', ['isAuthenticated'])
  },

  methods: {
    ...mapActions('auth', ['doLogin']),

    async onSubmit() {
      this.loading = true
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

        const toPath = this.$route.query.to || '/dashboard'
        this.$router.push(toPath)
      } catch (err) {
        const message = err.response?.data?.detail || 'Invalid username or password'
        this.$q.notify({
          type: 'negative',
          message: message,
          icon: 'error'
        })
      } finally {
        this.loading = false
      }
    }
  },

  created() {
    // Redirect if already authenticated
    if (this.isAuthenticated) {
      this.$router.push('/dashboard')
      return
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
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
}

.login-container {
  width: 100%;
  max-width: 400px;
  padding: 20px;
}

.login-card {
  border-radius: 16px;
  box-shadow: 0 10px 40px rgba(0, 0, 0, 0.15);
}

.q-avatar {
  box-shadow: 0 4px 20px rgba(102, 126, 234, 0.4);
}
</style>
