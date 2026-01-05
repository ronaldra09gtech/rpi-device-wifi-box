<template>
  <router-view />
</template>

<script>
import { defineComponent } from 'vue'

export default defineComponent({
  name: 'App',
  beforeCreate () {
    try {
      this.$store.dispatch('auth/init')
    }catch (err){
      this.$router.push('/login')
    }

  }
})
</script>
