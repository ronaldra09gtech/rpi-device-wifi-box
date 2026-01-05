<template>
  <q-page
    class="
      bg-primary
      window-height window-width
      row
      justify-center
      items-center
      bg-image
    "
    v-if="!isAuthenticated"
  >

    <div class="column ">
      <div class="row text-center">
        <a href="/">
          <img src="../assets/login/logo2.png" class="logo-header" alt="logo">
        </a>
      </div>
      <div class="row ">
        <q-card bordered class="q-pa-md shadow-1 container-box">
          <q-form @submit="onSubmit" class="q-gutter-sm container-login">
            <div class="text-center">
              <h5 class="items-center">Choose a new password</h5>
						</div>

            <q-card-section>
              <q-input
                required
                square
                filled
                v-model="newPassword.password"
                type="password"
                label="Password"
                :rules="[$rules.required('Password is required'),
                $rules.minLength(8,'Use 8 characters or more for your password'),]"
              />
              <q-input
                required
                square
                filled
                v-model="newPassword.retype_password"
                type="password"
                label="Retype Password"
                :rules="[$rules.required('Retype Password is required'),
                $rules.sameAs(newPassword.password,'Those passwords didn’t match. Try again.')]"
              />
            </q-card-section>
            <q-card-actions class="q-px-md">
              <q-btn
                type="submit"
                unelevated
                color="light-blue-7"
                size="lg"
                class="full-width"
                label="Change password"

              />
            </q-card-actions>
            <q-card-section class="text-center q-pa-none">
              <p class="text-grey-6"><a href="javascript:void(0)" @click="this.$router.push('/')">Go back to sign in page</a></p>
            </q-card-section>
          </q-form>
        </q-card>
      </div>
    </div>
  </q-page>
</template>

<script>
/* eslint-disable */
import {mapGetters} from "vuex";
import {api} from "boot/axios";

export default {
  name : "NewPassword",
  data () {
    return {

    newPassword : {
      password: '',
      retype_password: '',
      token:this.$route.query.token,
      uidb64:this.$route.query.uidb64
    }

    }
  },
    computed: {
    ...mapGetters('auth', ['isAuthenticated']),

  },
  methods:{
    async onSubmit() {
      api.patch('/auth/password-reset-complete/', this.newPassword,).then(response => {
        const data = response.data
        this.$q.notify({
              type: 'positive',
              message: data.message
            })
        // const toPath = this.$route.query.to || '/login'
        // this.$router.push(toPath)
        this.$router.push('/')
      }).catch(error => {
        this.$q.notify({
              type: 'negative',
              message: 'The reset link is invalid or expired.'
            })
        this.$router.push('/forgot-password')
      });
    },
  },
  created () {
    const token = localStorage.getItem('token')
    if (token) {
      this.$router.push('/dashboard')
    }
  },
}
</script>

<style>
</style>

