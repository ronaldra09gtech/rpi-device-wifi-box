<template>
  <section class="q-pt-xl q-pb-lg footer">
    <div class="section-container">
      <div :class="`row ${$q.screen.lt.sm ? `q-gutter-xs q-col-gutter` : ''}`">
        <div class="col-sm-4 col-xs-12" style="order: 1">
          <ul>
            <li v-for="(directory, index) in directories" :key="index"><a class="text-h5" href="#">{{ directory.title
            }}</a></li>
          </ul>
        </div>
        <div class="col-sm-2 col-xs-12" style="order: 2">
          <q-icon size="lg" name="facebook"></q-icon>
        </div>
        <div class="col-sm-6 col-xs-12 bg-white rounded-borders" :style="`order: ${isSMorder}`">
          <q-form class="q-gutter-sm q-pa-md">
            <q-input required dense flat v-model="form.name" label="Name *" />
            <q-input dense flat v-model="form.name" label="Email *" />
            <q-input dense flat v-model="form.name" label="Orginaztion Name *" />
            <q-input dense flat v-model="form.name" label="I want to *" />
            <q-input type="textarea" dense flat v-model="form.name" label="Message *" />
            <div class="q-pb-xl">
              <q-btn class="float-right" label="Submit" type="submit" color="primary" />
              <!-- <q-btn label="Reset" type="reset" color="primary" flat class="q-ml-sm" /> -->
            </div>
          </q-form>
        </div>
      </div>

      <div class="row q-mt-lg ">
        <div class="col-sm-2 col-xs-12">
          <q-img no-spinner class="medians-nav-logo" src="../../assets/login/logo2.png" fit="contain"></q-img>
        </div>
        <div :class="`col-sm-8 col-xs-12 ${$q.screen.gt.sm ? 'text-center': '' }`">
          <ul class="horizontal-list">
            <li>© 2022 Medians</li>
            <li>PRIVACY POLICY</li>
            <li>TERMS</li>
            <li>Site Produced by Earthrise Media</li>
          </ul>
        </div>
      </div>
    </div>
  </section>
</template>

<script>
export default {
  // name: 'ComponentName',
  data() {
    return {

      directories: [
        { url: '#', title: 'Lorem Ipsum 1' },
        { url: '#', title: 'Lorem Ipsum 2' },
        { url: '#', title: 'Lorem Ipsum 3' },
        { url: '#', title: 'Lorem Ipsum 4' },
        { url: '#', title: 'Lorem Ipsum 5' },
        { url: '#', title: 'Lorem Ipsum 6' },
        { url: '#', title: 'Lorem Ipsum 7' },
        { url: '#', title: 'Lorem Ipsum 8' }
      ],
      form: {
        name: ''
      }
    }
  },
  computed: {
    isSMorder() {
      return this.$q.screen.gt.sm ? 3 : 0
    }
  },
}
</script>


<style scoped>
.footer ul {
  list-style-type: none;
  margin: 0;
  padding: 0;
}

.footer a {
  color: #fff;
}

.footer ul.horizontal-list {
  list-style: none;
}

ul.horizontal-list li {
  display: inline-block;
}

ul.horizontal-list li:not(:last-child) {
  border-right: 1px solid #fff;
  padding: 0 0.5rem;
  min-width: 12rem;
}
</style>
