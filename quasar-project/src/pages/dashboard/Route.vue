<template>
</template>

<script>
import {Cookies, useMeta} from "quasar";
import {mapGetters, mapMutations, mapState} from "vuex";
import {onMounted} from "vue";
import {api} from "boot/axios";

const metaData = {
  title: ''
}
export default {
  beforeCreate() {
    const toPath = this.$route.query.to || '/dashboard'
    this.$router.push(toPath)

  }
}
</script>

<style scoped>

</style>
