<template>
  <section style="height: 100%;">
    <div class="section-container">
      <div class="row ">
        <div class="col-12 text-center ">
          <h2 class="text-h6">Partners</h2>
          <hr class="style-two" />
        </div>
      </div>
    </div>
    <div class="row">
      <!-- {{ logoChunked }} -->
      <div class="col-12 ">
        <q-carousel v-model="slide" transition-prev="slide-right" transition-next="slide-left" swipeable animated
          control-color="grey-5" :padding="this.$q.screen.gt.sm ? true : false" navigation arrows height="230px">
          <template v-for="(logos, i) in logoChunked" :key="`partners-${i}`">
            <q-carousel-slide :name="i" class="">
              <div class="row q-gutter-xs q-col-gutter">
                <div v-for="(logo) in logos" :key="logo.alt" class="col ">
                  <a :href="logo.link" target="_blank">
                    <q-img style="max-width: 300px; height: 150px;" :src="getImage(logo.src)" :alt="logo.alt"
                      fit="contain" />
                  </a>
                </div>
              </div>
            </q-carousel-slide>
          </template>
        </q-carousel>
      </div>
    </div>
  </section>
</template>

<script>
export default {
  // name: 'ComponentName',
  data() {
    return {
      slide: 0,
      no: 4,
      logos: [
        { src: 'DoE.png', alt: 'Department of Energy', link: 'https://www.doe.gov.ph/' },
        { src: 'DOST.png', alt: 'DOST', link: 'https://www.dost.gov.ph/' },
        { src: 'ITS.png', alt: 'ITS', link: 'https://itslab.ncts.upd.edu.ph/' },
        { src: 'marina.png', alt: 'Marina', link: 'https://marina.gov.ph/' },
        { src: 'NCTS.png', alt: 'NCTS', link: 'http://ncts.upd.edu.ph/main/' },
        { src: 'Philippine_Coast_Guard_(PCG).png', alt: 'Philippine Coast Guard', link: 'https://coastguard.gov.ph/' },
        { src: 'SheaShore.png', alt: 'SeaShore', link: 'https://seashore.tech/' },
      ]
    }
  },
  watch: {
    no: function () {
      this.slide = 0
    }
  },
  methods: {
    getImage(src) {
      return require(`../../../assets/partners/${src}`)
    }
  },
  computed: {
    logoChunked() {
      this.no = this.$q.screen.gt.sm ? 4 : 2
      return this.$_.chunk(this.logos, this.no)
    },
  },
}
</script>
