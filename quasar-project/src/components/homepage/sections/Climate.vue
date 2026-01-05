<template>
  <section :class="`${$q.screen.gt.sm ? 'section-container' : '' } `">
    <div class="row" >
    <div class="col-12 text-center" >
        <h2 class="text-h6">How Climate Trace Works</h2>
      </div>
      <div class="col-12">
        <hr class="style-two" />
      </div>
      <div class="col-12">
        <q-carousel v-model="slide" swipeable animated control-type="flat" control-color="grey-5" navigation padding
          arrows height="100%" class="text-black-2 rounded-borders">
          <q-carousel-slide v-for="(image, index) in images" :key="index" :name="index + 1" class="">
            <div class="row ">
              <div class="col-sm-8 col-xs-12">
                <div :class="$q.screen.gt.xs ? `q-mt-lg` : ``">
                  {{ lorem }}
                </div>
              </div>
              <div v-if="$q.screen.gt.xs" class="col-sm-4 col-xs-12">
                <q-img :ratio="16 / 9" :src="image.path">
                </q-img>
              </div>
            </div>
          </q-carousel-slide>
          <!-- <q-carousel-slide name="tv" class="column no-wrap flex-center">
            <q-icon name="live_tv" size="56px" />
            <div class="q-mt-md text-center text-black">
              {{ lorem }}
            </div>
          </q-carousel-slide>
          <q-carousel-slide name="layers" class="column no-wrap flex-center">
            <q-icon name="layers" size="56px" />
            <div class="q-mt-md text-center text-black">
              {{ lorem }}
            </div>
          </q-carousel-slide>
          <q-carousel-slide name="map" class="column no-wrap flex-center">
            <q-icon name="terrain" size="56px" />
            <div class="q-mt-md text-center text-black">
              {{ lorem }}
            </div>
          </q-carousel-slide> -->
        </q-carousel>
      </div>
    </div>
  </section>
</template>

<script>
import { ref } from 'vue'
export default {
  // name: 'ComponentName',
  data() {
    return {
      images: [
        { text: '', path: 'https://img.freepik.com/free-vector/factory-concept-illustration_114360-5260.jpg?t=st=1656930465~exp=1656931065~hmac=d63e43efa52a29123b37d3710762c43464790694b5db276b472702fdd3cab6b4&w=740' },
        { text: '', path: 'https://img.freepik.com/free-vector/factory-concept-illustration_114360-6925.jpg?t=st=1656930465~exp=1656931065~hmac=c0489271518538b81ba2666796a2431a925cc87889e94bbdd9f1e49f7d6187ac&w=740' },
        { text: '', path: 'https://img.freepik.com/free-vector/factory-concept-illustration_114360-5418.jpg?t=st=1656931224~exp=1656931824~hmac=88ad63158958882205a0a375f2443653fa36b27dafaba823d0fd3db977683b79&w=740' },
      ],
      slide: 1,
      lorem: ' Lorem, ipsum dolor sit amet consectetur adipisicing elit. Voluptatem minus eos hic iure officiis? Odio odit quia voluptatem nobis error asperiores, quod quas illo reiciendis rem molestiae incidunt placeat suscipit. Commodi doloremque nulla quaerat neque assumenda nemo sint libero amet tempore nesciunt facilis dolore voluptatem aperiam animi totam quia magni voluptatum hic excepturi fuga atque ipsa, quasi deleniti itaque? Repudiandae? Eligendi quasi rem commodi corporis facilis, repellendus officia magnam ad esse quisquam in ex et provident delectus autem ut eius incidunt obcaecati. Eveniet, cum officiis ipsam sint laborum esse perferendis? '
    }
  },
}
</script>


<style>
</style>
