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
      <div class="row ">
        <q-card bordered class="q-pa-xl shadow-1 container-box">
          <q-form @submit.prevent="onSubmit" class="q-gutter-sm container-login">
            <div class="text-center">
              <!--              <a href="/">-->
              <!--                <img src="../assets/login/logo.png" height="180" alt="logo">-->
              <!--              </a>-->

              <p class="items-center">Sign In to your account</p>
            </div>


            <q-card-section>
              <q-input required square filled v-model="login.username" type="text" label="Username"
                       :rules="[$rules.required('Username is required')]"/>
              <q-input required square filled v-model="login.password" type="password" label="Password"
                       :rules="[$rules.required('Password is required')]"/>
              <q-checkbox v-model="remember" label="Remember me"/>

            </q-card-section>
            <q-card-actions class="q-px-xl">
              <q-btn type="submit" unelevated rounded color="light-blue-7" size="lg" class="full-width" label="Login"/>
            </q-card-actions>
            <q-card-section class="text-center q-pa-none">
              <a href="javascript:void(0)" @click="this.$router.push('/forgot-password')"
                 class="text-right f-w-600">Forget Password?</a>
              <!--              <p class="text-grey-6">Not registered? <a  href="javascript:void(0)" @click="this.$router.push('/sign-up')">Create an Account</a></p>-->
            </q-card-section>
            <div class="separator">or</div>
            <q-card-actions class="q-px-xl">
              <q-btn outline rounded color="light-blue-7" size="md" class="full-width" @click="glogin">
                <q-icon left size="1.5em" name="fa-solid fa-brands fa-google"/>
                <div>Sign in with Google</div>
              </q-btn>
              <!--              <GoogleLogin-->
              <!--                :callback="callback"-->
              <!--                outline-->
              <!--                color="light-blue-7"-->
              <!--                size="md"-->
              <!--                class="full-width"-->
              <!--              />-->

              <!--              <GoogleLogin :callback="callback" ></GoogleLogin>-->
            </q-card-actions>
            <q-card-section class="text-center q-pa-none text-weight-medium">
              <p class="text-grey-6">Not registered? <a href="javascript:void(0)"
                                                        @click="this.$router.push('/sign-up')">Create an Account</a></p>
            </q-card-section>
          </q-form>
        </q-card>
      </div>
    </div>
  </q-page>

</template>

<script>
import {Cookies, useQuasar} from 'quasar'
import {mapActions, mapGetters} from 'vuex'
import {ref} from "vue";
import axios from 'axios'
import {
  googleSdkLoaded,
  googleOneTap,
  googleLogout,
  decodeCredential,
  googleAuthCodeLogin,
  googleTokenLogin,
  CallbackTypes
} from "vue3-google-login"
import {api} from "boot/axios";

// const callback = async (response) => {
//   // This callback will be triggered when the user selects or login to
//   // his Google account from the popup
//   // console.log("Handle the response", response)
//   console.log("Handle the response", response)
//   const userData = decodeCredential(response.credential)
//   console.log("Handle the userData", userData)
//   // return response
// }

// const gauthlogin = () => {
//   // googleTokenLogin().then((response) => {
//   //   console.log("Handle the response", response)
//   // })
//
//   // googleSdkLoaded((google) => {
//   //   google.accounts.oauth2.initCodeClient({
//   //     client_id: '587303713609-m9mpmgufra1l7m3qfa1dffa58ni1ub40.apps.googleusercontent.com',
//   //     scope: 'email profile https://www.googleapis.com/auth/userinfo.email',
//   //     callback: (response) => {
//   //       console.log("Handle the response", response)
//   //     }
//   //   }).requestCode()
//   // })
//
//   googleTokenLogin().then((response) => {
//     console.log("Handle the response", response)
//   })
// }

// const gauthlogin = () => {
//   googleTokenLogin().then(async (response) => {
//     await api.post('auth/google/', response)
//       .then(response => {
//         if (response.status === 200) {
//           this.$q.loading.show()
//           const toPath = this.$route.query.to || '/dashboard'
//           this.$q.loading.hide()
//           this.$router.push(toPath)
//         } else {
//           this.$q.notify({
//             type: 'negative',
//             message: response.data.detail
//           })
//         }
//       })
//       .catch(error => {
//         this.$q.notify({
//           type: 'negative',
//           message: 'Please try again later'
//         })
//       })
//     // async function verifyToken(token) {
//     //   await axios.get(`https://www.googleapis.com/oauth2/v3/userinfo`, {
//     //     headers: {
//     //       Authorization: `Bearer ${token}`
//     //     }
//     //   })
//     //     .then(response => {
//     //       console.log(response.data)
//     //     })
//     //     .catch(error => {
//     //       console.log(error)
//     //     })
//     // }
//     // verifyToken(response.access_token)
//   })
// }

export default {
  name: "Login",
  data() {
    return {
      remember: ref(false),
      login: {
        username: '',
        password: ''
      },
    }
  },
  methods: {
    ...mapActions('auth', ['doLogin']),
    ...mapActions('auth', ['doGLogin']),
    async onSubmit() {
      try {
        this.$q.loading.show()
        await this.doLogin(this.login)
        const toPath = this.$route.query.to || '/dashboard'
        this.$q.loading.hide()

        if (this.remember === true) {
          var expireIn = new Date(new Date().getTime() + 30 * 86400000);
          Cookies.set('credential', {
              'user': window.btoa(this.login.username),
              'pass': window.btoa(this.login.password)
            },
            {expires: expireIn})
        }
        this.$router.push(toPath)
      } catch (err) {
        this.$q.loading.hide()
        if (err.response.data.detail) {
          this.$q.notify({
            type: 'negative',
            message: err.response.data.detail
          })
        }
      }
    },

    glogout() {
      console.log(googleLogout())
    },
    glogin() {
      googleTokenLogin().then(async (response) => {
        await api.post('auth/google/', response)
          .then(async response => {
            if (response.status === 200) {
              await this.doGLogin(response)
              this.$q.loading.show()
              const toPath = this.$route.query.to || '/dashboard'
              this.$q.loading.hide()
              this.$router.push(toPath)

            } else {
              this.$q.notify({
                type: 'negative',
                message: response.data.detail
              })
            }
          })
          .catch(error => {
            this.$q.notify({
              type: 'negative',
              message: 'Please try again later'
            })
          })
      })
    },
  },
  computed: {
    ...mapGetters('auth', ['isAuthenticated']),

  },
  created() {
    const token = localStorage.getItem('token')
    if (token) {
      this.$router.push('/dashboard')
    }

    const cred = Cookies.get('credential')
    if (cred) {
      this.login.username = window.atob(cred.user)
      this.login.password = window.atob(cred.pass)
    }
  },
  mounted() {
    // googleOneTap()
    //   .then((response) => {
    //     // This promise is resolved when user selects an account from the the One Tap prompt
    //     console.log("Handle the response", response)
    //   })
    //   .catch((error) => {
    //     console.log("Handle the error", error)
    //   })
    const $this = this
  }
}
</script>

<style>
g-sign-in-button {
  /* This is where you control how the button looks. Be creative! */
  display: inline-block;
  padding: 4px 8px;
  border-radius: 3px;
  background-color: #3c82f7;
  color: #fff;
  box-shadow: 0 3px 0 #0f69ff;
}

google-signin-button {
  color: white;
  background-color: red;
  height: 50px;
  font-size: 16px;
  border-radius: 10px;
  padding: 10px 20px 25px 20px;
  box-shadow: 0 4px 8px 0 rgba(0, 0, 0, 0.2), 0 6px 20px 0 rgba(0, 0, 0, 0.19);
}
</style>

