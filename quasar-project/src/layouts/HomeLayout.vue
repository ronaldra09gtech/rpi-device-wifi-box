<template>
  <q-layout view="hHh Lpr fFf">
    <q-header elevated class="text-white" style="background: #24292e" height-hint="61.59">
      <q-toolbar class="q-py-sm q-px-md">
        <q-btn round dense flat :ripple="false" :icon="fabGithub" size="19px" color="white" class="q-mr-sm" no-caps />

        <q-select
          ref="search" dark dense standout use-input hide-selected
          class="GL__toolbar-select"
          color="black" :stack-label="false" label="Search or jump to..."
          v-model="text" :options="filteredOptions" @filter="filter"
          style="width: 300px"
        >

          <template v-slot:append>
            <img src="https://cdn.quasar.dev/img/layout-gallery/img-github-search-key-slash.svg">
          </template>

          <template v-slot:no-option>
            <q-item>
              <q-item-section>
                <div class="text-center">
                  <q-spinner-pie
                    color="grey-5"
                    size="24px"
                  />
                </div>
              </q-item-section>
            </q-item>
          </template>

          <template v-slot:option="scope">
            <q-item
              v-bind="scope.itemProps"
              class="GL__select-GL__menu-link"
            >
              <q-item-section side>
                <q-icon name="collections_bookmark" />
              </q-item-section>
              <q-item-section>
                <q-item-label v-html="scope.opt.label" />
              </q-item-section>
              <q-item-section side :class="{ 'default-type': !scope.opt.type }">
                <q-btn outline dense no-caps text-color="blue-grey-5" size="12px" class="bg-grey-1 q-px-sm">
                  {{ scope.opt.type || 'Jump to' }}
                  <q-icon name="subdirectory_arrow_left" size="14px" />
                </q-btn>
              </q-item-section>
            </q-item>
          </template>
        </q-select>

        <div v-if="$q.screen.gt.sm" class="GL__toolbar-link q-ml-xs q-gutter-md text-body2 text-weight-bold row items-center no-wrap">
          <a href="javascript:void(0)" class="text-white">
            Pull requests
          </a>
          <a href="javascript:void(0)" class="text-white">
            Issues
          </a>
          <a href="javascript:void(0)" class="text-white">
            Marketplace
          </a>
          <a href="javascript:void(0)" class="text-white">
            Explore
          </a>
        </div>

        <q-space />

        <div class="q-pl-sm q-gutter-sm row items-center no-wrap">
          <q-btn stretch flat to="/login" v-if="!isAuthenticated">Login</q-btn>
        <q-btn stretch flat to="/sign-up" v-if="!isAuthenticated">Sign Up</q-btn>
        <q-btn dense flat no-wrap v-else>
          <q-avatar rounded size="20px">
            <img src="https://cdn.quasar.dev/img/boy-avatar.png">
          </q-avatar>
          <q-tooltip>Account</q-tooltip>
          <q-icon name="arrow_drop_down" size="16px" />

          <q-menu auto-close>
            <q-list dense>
              <q-item class="GL__menu-link-signed-in">
                <q-item-section>
                  <div>Signed in as <strong>Mary</strong></div>
                </q-item-section>
              </q-item>
              <q-separator />
              <q-item clickable class="GL__menu-link">
                <q-item-section>Your profile</q-item-section>
              </q-item>
              <q-separator />
              <q-item clickable class="GL__menu-link">
                <q-item-section>Help</q-item-section>
              </q-item>
              <q-item clickable class="GL__menu-link">
                <q-item-section>Settings</q-item-section>
              </q-item>
              <q-separator />
              <q-item clickable class="GL__menu-link" to="sign-out">
                <q-item-section>Sign out</q-item-section>
              </q-item>
            </q-list>
          </q-menu>
        </q-btn>
        </div>
      </q-toolbar>
    </q-header>
    <q-page-container>

      <router-view />
    </q-page-container>
<!--    <main-header></main-header>-->
<!--    <banner />-->
<!--    <section-one></section-one>-->
<!--    <section-chart class="bg-grey-11" idName="pie1" :order1="1" :order2="2" title="Title 1"></section-chart>-->
<!--    <section-chart class="" :order1="2" idName="pie2" :order2="1" title="Title 2"></section-chart>-->
<!--    <section-chart class="bg-grey-11" idName="pie3" :order1="1" :order2="2" title="Title 3"></section-chart>-->
<!--    <section-partner></section-partner>-->
<!--    <section-footer class="bg-primary text-white"></section-footer>-->
<!--    <q-banner v-if="!isAccept" dense class="bg-primary text-white fixed-bottom" style="z-index: 900;">-->
<!--      <h2 class="text-h6">Cookies & Privacy</h2>-->
<!--      <p class="">-->
<!--        Lorem ipsum dolor sit amet consectetur adipisicing elit. Rem enim, voluptatum veritatis illo aperiam est, quos-->
<!--        necessitatibus repellendus aliquid fugit culpa! Inventore placeat necessitatibus earum recusandae voluptatum-->
<!--        quas, facere blanditiis!-->
<!--        Sed consectetur praesentium soluta labore similique eius exercitationem. Architecto aspernatur iste sapiente-->
<!--        officia eum, ad dolore veritatis? Velit optio eveniet inventore, amet voluptatum repellat ea ipsa facilis atque-->
<!--        placeat. Fugit.-->
<!--        Distinctio, aliquid repellat facilis consectetur ut repudiandae animi eligendi quis nam ipsam, labore nostrum-->
<!--        libero itaque iure quos numquam adipisci minima soluta aspernatur! Eum enim sequi beatae ratione laboriosam-->
<!--        expedita.-->
<!--      </p>-->
<!--      <template v-slot:action>-->
<!--        <q-btn flat @click="cookiesPrivacy" color="primary" class="text-white" label="Accept" />-->
<!--      </template>-->
<!--    </q-banner>-->
  </q-layout>
</template>
<script>
import { ref } from 'vue'
import { fabGithub } from '@quasar/extras/fontawesome-v6'
import { mapGetters } from 'vuex'

const stringOptions = [
  'quasarframework/quasar',
  'quasarframework/quasar-awesome'
]
export default {
  name: 'MyLayout',
  setup () {
    const text = ref('')
    const options = ref(null)
    const filteredOptions = ref([])
    const search = ref(null) // $refs.search
    function filter (val, update) {
      if (options.value === null) {
        // load data
        setTimeout(() => {
          options.value = stringOptions
          search.value.filter('')
        }, 2000)
        update()
        return
      }
      if (val === '') {
        update(() => {
          filteredOptions.value = options.value.map(op => ({ label: op }))
        })
        return
      }
      update(() => {
        filteredOptions.value = [
          {
            label: val,
            type: 'In this repository'
          },
          {
            label: val,
            type: 'All GitHub'
          },
          ...options.value
            .filter(op => op.toLowerCase().includes(val.toLowerCase()))
            .map(op => ({ label: op }))
        ]
      })
    }
    return {
      fabGithub,
      text,
      options,
      filteredOptions,
      search,
      filter
    }
  },
  computed: {
    ...mapGetters('auth', ['isAuthenticated'])
  }
}
</script>

<style lang="sass">
.GL
  &__select-GL__menu-link
    .default-type
      visibility: hidden
    &:hover
      background: #0366d6
      color: white
      .q-item__section--side
        color: white
      .default-type
        visibility: visible
  &__toolbar-link
    a
      color: white
      text-decoration: none
      &:hover
        opacity: 0.7
  &__menu-link:hover
    background: #0366d6
    color: white
  &__menu-link-signed-in,
  &__menu-link-status
    &:hover
      & > div
        background: white !important
  &__menu-link-status
    color: $blue-grey-6
    &:hover
      color: $light-blue-9
  &__toolbar-select.q-field--focused
    width: 450px !important
    .q-field__append
      display: none
</style>
