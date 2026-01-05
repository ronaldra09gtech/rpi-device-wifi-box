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

    <div class="column ">
      <div class="row ">
        <q-card bordered class="q-pa-sm shadow-1 container-box">
          <q-form @submit="onSubmit" class="q-gutter-sm">
            <div class="text-center">
              <a href="javascript:void(0)" @click="this.$router.push('/')">
                <img src="../../assets/login/logo.png" height="180" alt="logo">
              </a>
              <h5 class="items-center">We are almost done</h5>
              <h6 class="items-center">Kindly check your email for the instructions on how to verify your account.</h6>
            </div>
            <q-card-section class="text-center q-pa-none">
              <p class="text-grey-6"><a href="javascript:void(0)" @click="this.$router.push('/')">Go back to home page</a></p>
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

export default {
  name : "ForgotPassword",
  data () {
    return {
      email: '',
    }
  },
    computed: {
    ...mapGetters('auth', ['isAuthenticated']),

  },
  // created () {
  //   const token = localStorage.getItem('token')
  //   console.log(token)
  //   if (token) {
  //     this.$router.push('/dashboard')
  //   }
  // },
}
</script>

<style>
</style>

