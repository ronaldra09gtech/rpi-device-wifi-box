<template>
  <q-page padding>
    Sign Out...
  </q-page>
</template>

<script>
export default {
  // name: 'PageName',
  created () {
    this.$store.dispatch('auth/signOut')
  }
}
</script>
