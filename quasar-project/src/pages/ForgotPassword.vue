<template>
  <q-page class="
      bg-primary
      window-height window-width
      row
      justify-center
      items-center
      bg-image
    ">

    <div class="column ">
      <div class="row text-center">
        <a href="/">
<!--          <img src="../assets/login/logo2.png" class="logo-header" alt="logo">-->
        </a>
      </div>

      <div class="row ">
        <q-card bordered class="q-pa-md shadow-1 container-box">
          <q-form @submit="onSubmit" class="q-gutter-sm container-login">
            <div class="text-center">
              <!--              <a href="/">-->
              <!--                <img src="../assets/login/logo.png" height="180" alt="logo">-->
              <!--              </a>-->

              <h6 class="items-center">Recover your password</h6>
            </div>

            <q-card-section>
              <q-input required square filled v-model=payload.email type="Email" label="Email"
                :rules="[$rules.required('Email is required')]" />
            </q-card-section>
            <q-card-actions class="q-px-md">
              <q-btn type="submit" unelevated color="light-blue-7" size="lg" class="full-width"
                label="Reset Password" />
            </q-card-actions>
            <q-card-section class="text-center q-pa-none">
              <p class="text-grey-6"><a href="javascript:void(0)" @click="this.$router.push('/')">Go back to sign in
                  page</a></p>
            </q-card-section>
          </q-form>
        </q-card>
      </div>
    </div>
  </q-page>
</template>

<script>
/* eslint-disable */
import { mapGetters } from "vuex";
import { api } from "boot/axios";
import { Cookies } from "quasar";

export default {
  name: "ForgotPassword",
  data() {
    return {
      payload: {
        email: '',
        redirect_url: window.location.origin
      }

    }
  },
  computed: {
    ...mapGetters('auth', ['isAuthenticated']),

  },
  methods: {
    onSubmit: function () {
      this.$q.loading.show()
      setTimeout(() => {
        api.post('/auth/password-reset-request/', this.payload,).then(response => {
          const data = response.data
          this.$q.notify({
            type: 'positive',
            message: data.success
          })
          this.$q.loading.hide()
          // const toPath = this.$route.query.to || '/request-password'
          // this.$router.push(toPath)

        }).catch(error => {
          this.$q.loading.hide()
          this.$q.notify({
            type: 'negative',
            message: error.response.data.warning
          })
        });
      }, 1000)


      // const token = localStorage.getItem('token')
      // if (token) {
      //   // this.$router.push('/dashboard')
      //   // this.$router.push('/dashboard')
      //   this.path = 'dashboard'
      //   this.link = '/dashboard'
      // } else {
      //   this.path = 'sign in'
      //   this.link = '/login'
      // }
    }
  },
  created() {
    const token = localStorage.getItem('token')
    console.log(token)
    if (token) {
      this.$router.push('/dashboard')
      // this.$q.notify({
      //         type: 'positive',
      //         message: 'Already login in account please sign out first'
      //       })
    }
  },
}
</script>

<style>

</style>

