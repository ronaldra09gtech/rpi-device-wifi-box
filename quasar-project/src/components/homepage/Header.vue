<template>
  <div>
    <q-header reveal elevated class="text-white" style="background: #082e52" height-hint="61.59">
      <q-toolbar class="q-py-sm q-px-md medians-menu">
        <a to="/">
          <q-img no-spinner class="medians-nav-logo" src="../../assets/login/logo2.png"></q-img>
        </a>
        <q-btn v-if="$q.screen.gt.sm" flat label="Home" />
        <q-btn-dropdown v-if="$q.screen.gt.sm" flat label="About">
          <q-list>
            <!-- <q-item-label header>Other Page</q-item-label> -->
            <q-item clickable v-close-popup tabindex="0">
              <q-item-section>
                <q-item-label>ITS</q-item-label>
              </q-item-section>
            </q-item>
            <q-item clickable v-close-popup tabindex="0">
              <q-item-section>
                <q-item-label>Medians</q-item-label>
              </q-item-section>
            </q-item>
            <q-item clickable v-close-popup tabindex="0">
              <q-item-section>
                <q-item-label>OUR Approach</q-item-label>
              </q-item-section>
            </q-item>
          </q-list>
        </q-btn-dropdown>
        <q-btn v-if="$q.screen.gt.sm" flat label="Contact" />
        <q-space />
        <q-btn @click="toggleDrawer" v-if="!$q.screen.gt.sm" shrink flat dense round aria-label="Menu" icon="menu"
          class="q-mr-sm" />
        <q-btn flat to="/login" v-if="!isAuthenticated && $q.screen.gt.sm">Login</q-btn>
        <q-btn flat to="/sign-up" v-if="!isAuthenticated && $q.screen.gt.sm">Sign Up</q-btn>
        <!--  -->
      </q-toolbar>
    </q-header>
    <q-drawer v-model="drawerOpen" side="right" :width="200" elevated class="bg-white text-black">
      <q-scroll-area class="fit">
        <div class="q-pa-sm">
          <div class="row">
            <div class="col-12">
              <span class="text-h5">Menu</span>
            </div>
          </div>
        </div>
        <q-list>
          <q-item v-for="n in 3" :key="`x.${n}`" clickable v-close-popup tabindex="0">
            <q-item-section>
              <q-item-label>Page {{ n }}</q-item-label>
            </q-item-section>
          </q-item>
        </q-list>
      </q-scroll-area>
    </q-drawer>
  </div>
</template>

<script>
import { ref } from 'vue'
export default {
  setup() {
    const drawerOpen = ref(false)
    function toggleDrawer() {
      drawerOpen.value = !drawerOpen.value
    }
    return {
      toggleDrawer,
      drawerOpen
    }
  }
}
</script>

<style scoped>
.medians-menu {
  max-width: 1080px;
  margin: 0 auto;
}

@media screen and (max-width: 940px) {
  .container {
    max-width: none;
    margin: 0 20px;
  }
}

.medians-menu .medians-nav-logo {
  width: 170px;
}
</style>
