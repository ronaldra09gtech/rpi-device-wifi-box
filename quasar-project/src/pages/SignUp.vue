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
        <q-card bordered class="q-pa-md shadow-1 container-box">
          <q-form @submit="onSubmit" class="q-gutter-sm container-login">
            <div class="text-center">
<!--              <a href="/">-->
<!--                <img src="../assets/login/logo.png" height="180" alt="logo">-->
<!--              </a>-->

              <p class="items-center">Create new account</p>
            </div>
            <q-scroll-area style="height: 400px; max-width: 100%;">
              <q-card-section>
                <q-card-section class="q-pa-none row q-gutter-md">
                  <q-card style="box-shadow: none" class="my-card">
                    <q-input
                      required
                      square
                      filled
                      v-model="register.first_name"
                      label="First name"
                      color="primary"
                    >
                      <template v-if="register.first_name" v-slot:append>
                        <q-icon name="cancel" @click.stop="register.first_name = null" class="cursor-pointer"/>
                      </template>
                    </q-input>
                  </q-card>
                  <q-card style="box-shadow: none" class="my-card">
                    <q-input
                      required
                      square
                      filled
                      v-model="register.last_name"
                      type="text"
                      label="Last name"
                      :rules="[$rules.required('Last Name is required')]"
                      color="primary"
                    >
                      <template v-if="register.last_name" v-slot:append>
                        <q-icon name="cancel" @click.stop="register.last_name = null" class="cursor-pointer"/>
                      </template>
                    </q-input>
                  </q-card>
                </q-card-section>

                <q-input
                  required
                  square
                  filled
                  v-model="register.email"
                  type="email"
                  label="Email"
                  :rules="[$rules.required('Email is required')]"
                  color="primary"
                >
                  <template v-if="register.email" v-slot:append>
                    <q-icon name="cancel" @click.stop="register.email = null" class="cursor-pointer"/>
                  </template>
                </q-input>
                <q-input
                  required
                  square
                  filled
                  v-model="register.username"
                  type="text"
                  label="Phone number"
                  mask="#"
                  reverse-fill-mask
                  :rules="[$rules.required('Phone No. is required')]"
                  color="primary"
                >
                  <template v-if="register.username" v-slot:append>
                    <q-icon name="cancel" @click.stop="register.username = null" class="cursor-pointer"/>
                  </template>
                </q-input>
                <q-input
                  required
                  square
                  filled
                  v-model="register.affiliation"
                  type="text"
                  label="Affiliation"
                  :rules="[$rules.required('Affiliation is required')]"
                  color="primary"
                >
                  <template v-if="register.username" v-slot:append>
                    <q-icon name="cancel" @click.stop="register.username = null" class="cursor-pointer"/>
                  </template>
                </q-input>

                <q-card-section class="q-pa-none row q-gutter-md">
                  <q-card style="box-shadow: none" class="my-card">
                    <q-input
                      required
                      square
                      filled
                      v-model="register.password"
                      label="Password"
                      :rules="[$rules.required('Password is required'),
                              $rules.minLength(8,'Use 8 characters or more for your password'),]"
                      color="primary"
                      :type="isPwd ? 'password' : 'text'"
                    >
                      <template v-slot:append>
                        <q-icon
                          :name="isPwd ? 'visibility_off' : 'visibility'"
                          class="cursor-pointer"
                          @click="isPwd = !isPwd"
                        />
                      </template>
                    </q-input>
                  </q-card>
                  <q-card style="box-shadow: none" class="my-card">
                    <q-input
                      required
                      square
                      filled
                      v-model="register.retype_password"
                      label="Retype-Password"
                      :rules="[$rules.required('Retype-Password is required'),
                      $rules.sameAs(register.password,'Those passwords didn’t match. Try again.'),]"
                      color="primary"
                      :type="isPwd ? 'password' : 'text'"
                    >
                      <template v-slot:append>
                        <q-icon
                          :name="isPwd ? 'visibility_off' : 'visibility'"
                          class="cursor-pointer"
                          @click="isPwd = !isPwd"
                        />
                      </template>
                    </q-input>
                  </q-card>
                </q-card-section>

              </q-card-section>
            </q-scroll-area>
            <q-card-actions class="q-px-md">
              <q-toggle
                v-model="accept"
                @click="license = true, accept = false"
                label="I accept the ">
                <a>Terms and Conditions</a>
              </q-toggle>
              <q-btn
                type="submit"
                unelevated
                color="light-blue-7"
                size="lg"
                class="full-width"
                label="Sign up"
              />
            </q-card-actions>
            <q-card-section class="text-center q-pa-none">
              <p class="text-grey-6">Already have an account? <a href="javascript:void(0)"
                                                                 @click="this.$router.push('/login')">Login</a></p>
            </q-card-section>
          </q-form>
        </q-card>
      </div>
    </div>
  </q-page>

  <!--  Dialog-->
  <q-dialog v-model="license">
    <q-card>
      <q-card-section>
        <div class="text-h6">Terms of Agreement</div>
      </q-card-section>

      <q-separator/>

      <q-card-section style="max-height: 50vh" class="scroll">
        <p v-for="n in 15" :key="n">Lorem ipsum dolor sit amet consectetur adipisicing elit. Rerum repellendus sit
          voluptate voluptas eveniet porro. Rerum blanditiis perferendis totam, ea at omnis vel numquam exercitationem
          aut, natus minima, porro labore.</p>
      </q-card-section>

      <q-separator/>

      <q-card-actions align="right">
        <q-btn flat label="Decline" color="primary" @click="accept = false" v-close-popup/>
        <q-btn flat label="Accept" color="primary" @click="accept = true" v-close-popup/>
      </q-card-actions>
    </q-card>
  </q-dialog>
</template>

<script>
/* eslint-disable */
import {mapActions, mapGetters} from "vuex";
import {ref} from 'vue'

export default {
  name: "SignUp",
  setup() {
    return {
      license: ref(false),
      accept: ref(false),
      token_id: ref(''),
      valid: ref(''),
      expired: ref(''),
      register: ref({}),
      isPwd: ref(true),

    }
  },
  methods: {
    ...mapActions('auth', ['doRegister']),
    async onSubmit() {
      if (this.accept) {
        try {
          this.$q.loading.show()
          await this.doRegister(this.register)
          const toPath = this.$route.query.to || '/request-email'
          this.$q.loading.hide()
          this.$router.push(toPath)
        } catch (err) {
          this.$q.loading.hide()
          let msg = ''
          if (err.response.data.username && err.response.data.email) {
            msg = 'phone number & email address already exist.'
          } else if (err.response.data.username) {
            msg = "A user with that phone number already exists."
            console.log(msg)
          } else {
            msg = err.response.data.email
            console.log(msg)
          }
          this.$q.notify({
            type: 'negative',
            message: msg
          })
        }
      } else {
        this.$q.loading.hide()
        this.$q.notify({
          type: 'negative',
          message: 'Please accept license and term'
        })
      }
    },
  },
}
</script>

<style>

</style>

