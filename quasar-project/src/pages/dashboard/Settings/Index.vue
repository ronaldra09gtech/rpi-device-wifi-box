<template>
  <div class="q-pa-md" v-if="getMe">
    <q-card class="q-pa-xl">
      <q-tabs
        v-model="tab"
        dense
        no-caps
        inline-label
        class="bg-grey text-white shadow-2"
      >
        <q-tab name="profile" label="Profile" @click="isEdit = false, isReadOnly = true, isDisable = true"/>
        <q-tab name="password" label="Change Password" v-if="getMe.provider === 'email'"
               @click="isEdit = false, isReadOnly = true, isDisable = true"/>
      </q-tabs>

      <q-separator/>

      <q-tab-panels v-model="tab" animated>
        <q-tab-panel name="profile">
          <q-form class="q-gutter-md" @submit.prevent="onSubmitProfile">
            <q-input required square filled v-model="user.first_name" type="text" label="First Name"
                     :rules="[$rules.required('First Name is required')]" clearable clear-icon="close"
                     :readonly="isReadOnly" :disable="isDisable"/>

            <q-input filled v-model="user.last_name" label="Last Name"
                     :rules="[$rules.required('Last Name is required')]" clearable clear-icon="close"
                     :readonly="isReadOnly" :disable="isDisable"/>

            <q-input filled v-model="user.affiliation" label="Affiliation"
                     :rules="[$rules.required('Affiliation is required')]" clearable clear-icon="close"
                     :readonly="isReadOnly" :disable="isDisable"/>

            <q-input filled v-model="user.provider" label="Provider"
                     :rules="[$rules.required('Provider is required')]" clearable clear-icon="close"
                     :readonly="isReadOnly" :disable="isDisable" v-if="isEdit === false"/>
            <div>
              <q-btn unelevated color="red" size="lg" label="Edit" style="width: 160px"
                     v-on:click="isEdit = true, isReadOnly = false, isDisable = false" v-if="!isEdit"/>

              <div v-else class="q-gutter-xs">
                <q-btn type="submit" unelevated color="primary" size="lg" label="Update" style="width: 160px"
                />
                <q-btn unelevated color="red" size="lg" label="cancel" style="width: 160px"
                       v-on:click="isEdit = false, isReadOnly = true, isDisable = true"/>
              </div>
            </div>
          </q-form>
        </q-tab-panel>

        <q-tab-panel name="password">
          <div>
            <q-form class="q-gutter-md q-pa-lg" @submit.prevent="changePassword">
              <q-input v-model="security.old_password" required square filled type="password" label="Old Password"
                       :readonly="isReadOnly" :disable="isDisable"
                       :error="errors.hasOwnProperty('old_password')"
                       :error-message="$checkErrors(errors, 'old_password')"
                       :rules="[$rules.required('Old password is required'), $rules.minLength(8, 'Use 8 characters or more for your password'),]">
              </q-input>
              <q-input required square filled v-model="security.password" type="password" label="New Password"
                       :readonly="isReadOnly" :disable="isDisable"
                       :error="errors.hasOwnProperty('password')" :error-message="$checkErrors(errors, 'password')"
                       :rules="[$rules.required('New password is required'), $rules.minLength(8, 'Use 8 characters or more for your password'),]"/>
              <q-input required square filled v-model="security.password2" type="password" label="Confirm Password"
                       :readonly="isReadOnly" :disable="isDisable"
                       :error="errors.hasOwnProperty('password2')"
                       :error-message="$checkErrors(errors, 'password2')"
                       :rules="[$rules.required('Confirm password is required'), $rules.sameAs(security.password, 'Those passwords didn’t match. Try again.'),]"/>
              <div>
                <q-btn unelevated color="red" size="lg" label="Edit" style="width: 160px"
                       v-on:click="isEdit = true, isReadOnly = false, isDisable = false" v-if="!isEdit"/>
                <div v-else class="q-gutter-xs">
                  <q-btn type="submit" unelevated color="primary" size="lg" label="Update" style="width: 160px"
                  />
                  <q-btn unelevated color="red" size="lg" label="cancel" style="width: 160px"
                         v-on:click="isEdit = false, isReadOnly = true, isDisable = true"/>
                </div>

              </div>
            </q-form>
          </div>


        </q-tab-panel>
      </q-tab-panels>
    </q-card>
  </div>
</template>

<script>
import {ref} from 'vue'

export default {
  setup() {
    return {
      tab: ref('profile'),
      security: ref({}),
      errors: ref({}),
      isDisable: ref(true),
      isEdit: ref(false),
      isReadOnly: ref(true),
      user: ref({})
    }
  },
  methods: {
    changePassword() {
      this.errors = {}
      this.$q.loading.show()
      this.$api.put(`/auth/change_password/${this.getMe.other.id}/`, this.security, {parse: true}).then((res) => {
        this.$q.notify({
          message: 'Password has been changed.',
          caption: 'Message',
          color: 'positive'
        })
        this.isDisable = true
        this.isEdit = false
        this.isReadOnly = true

        this.security = {}
        this.$q.loading.hide()
        // setTimeout(() => {
        //   this.$store.dispatch('auth/signOut')
        //   window.location.reload()
        // }, 3000)
      }).catch((error) => {
        if (error.response.status === 400) {
          this.errors = error.response.data
        }
        this.$q.loading.hide()
      })
      return
    },
    loadMe() {
      setTimeout(() => {
        const account = this.getMe
        console.log(account)
        this.user = {
          id: account.other.id,
          first_name: account?.other?.first_name,
          last_name: account?.other?.last_name,
          affiliation: account.affiliation,
          provider: account.provider,
        }
      }, 200)
    },
    async onSubmitProfile() {
      const id = this.user.id
      await this.$api.put('/auth/users/' + id + '/', this.user,).then((res) => {
        this.loading('positive', 'Profile successfully updated', 'Profile updating.')
        this.isEdit = !this.isEdit
        this.isReadOnly = true
        this.isDisable = true
      })
    },
    loading(type, msg, loadmsg) {
      this.$q.loading.show({
        message: loadmsg + 'Hang on...'
      })
      this.timer = setTimeout(() => {
        this.$q.loading.hide()
        this.$q.notify({
          type: type,
          message: msg
        })
        this.timer = void 0
      }, 2000)

    },

  },
  created() {
    this.loadMe()
  }

}
</script>
