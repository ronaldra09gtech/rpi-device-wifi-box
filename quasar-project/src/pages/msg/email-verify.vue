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
    >
<!--    v-if="!isAuthenticated"-->
<!--  >-->

    <div class="column ">
      <div class="row ">
        <q-card bordered class="q-pa-sm shadow-1 container-box">
          <q-form @submit="onSubmit" class="q-gutter-sm">
            <div class="text-center">
              <a hhref="/">
                <img src="../../assets/login/logo.png" height="180" alt="logo">
              </a>
              <h5 class="items-center">{{ this.msg }}</h5>
<!--              <h6 class="items-center">Check your email. We have sent you the necessary <br/> instructions to-->
<!--                to recover your password.</h6>-->
            </div>
            <q-card-section class="text-center q-pa-none">
              <p class="text-grey-6"><a href="javascript:void(0)" @click="this.$router.push(this.link)">({{ seconds }}) Go back to {{ this.path }} page</a></p>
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
  name : "Email-Verify",
  data () {
    return {
      token: this.$route.query.token,
      msg: null,
      path : null,
      link : null,
      intervalId: 0,
      minutes: '00',
      seconds: '05'
    }
  },
    computed: {
    ...mapGetters('auth', ['isAuthenticated']),

  },
  methods: {
    getVerify: function () {
      api.get('/auth/email-verify/?token=' + this.token).then((res) => {
        // console.log(res.data)
        this.msg = res.data.email
      }).catch(error => {
        this.errorMessage = error.message;
        // console.error("There was an error!", error.response.data.error);
        this.msg = error.response.data.error
      });

      const token = localStorage.getItem('token')
      if (token) {
        // this.$router.push('/dashboard')
        // this.$router.push('/dashboard')
        this.path = 'dashboard'
        this.link = '/dashboard'
      } else {
        this.path = 'login'
        this.link = '/login'
      }
    },
    startTimer (duration, display) {
      var timer = duration,
        minutes,
        seconds
      this.intervalId = setInterval(() => {
        this.minutes = parseInt(timer / 60, 10)
        this.seconds = parseInt(timer % 60, 10)

        this.minutes = this.minutes < 10 ? "0" + this.minutes : this.minutes
        this.seconds = this.seconds < 10 ? "0" + this.seconds : this.seconds

        if (--timer < 0) {
          timer = duration
          this.$router.push('/login')
        }
      }, 1000)
    }
  },
  beforeMount() {
    this.getVerify()
  },
  beforeDestroy () {
    clearInterval(this.intervalId)
  },
  mounted () {
    this.startTimer( 5)
  },
  created() {
    this.getVerify()

    // setTimeout(() => {
    //   const token = localStorage.getItem('token')
    //   if (token) {
    //     // this.$router.push('/dashboard')
    //     // this.$router.push('/dashboard')
    //     this.path = 'dashboard'
    //   }else {
    //     this.path = 'sign in'
    //   }
    //   },5000
    //
    // )
  }
}
</script>

<style>
</style>

