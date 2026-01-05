<template>
  <router-view v-if="initialized" />
  <div v-else class="flex flex-center" style="min-height: 100vh;">
    <q-spinner color="primary" size="48px" />
  </div>
</template>

<script>
import { defineComponent, ref } from 'vue'

export default defineComponent({
  name: 'App',
  setup() {
    const initialized = ref(false)
    return { initialized }
  },
  async created() {
    try {
      await this.$store.dispatch('auth/init')
    } catch (err) {
      console.error('Auth init error:', err)
    } finally {
      this.initialized = true
    }
  }
})
</script>
