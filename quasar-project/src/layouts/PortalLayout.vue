<template>
  <q-layout view="hHh lpR fFf" class="portal-layout">
    <q-page-container>
      <router-view />
    </q-page-container>
  </q-layout>
</template>

<script>
export default {
  name: 'PortalLayout'
}
</script>

<style lang="scss">
.portal-layout {
  background: linear-gradient(135deg, #1a237e 0%, #0d47a1 50%, #01579b 100%);
  min-height: 100vh;
}
</style>
