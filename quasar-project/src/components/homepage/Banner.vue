<template>
  <section class="banner">
    <div class="container">
      <div class="content">
        <!-- <l-map style="height: 100vh; width:100%" :zoom="zoom" :center="center" @update:zoom="zoomUpdated"
          @update:center="centerUpdated" @update:bounds="boundsUpdated">
          <l-tile-layer :url="url" :attribution="attribution" />
        </l-map> -->
        <q-carousel v-model="slide" height="100vh">
          <q-carousel-slide :name="1">
            <div>
              <l-map style="height: 100vh; width:100%;position: static !important;" :zoom="zoom" :center="center"
                @update:zoom="zoomUpdated" @update:center="centerUpdated" @update:bounds="boundsUpdated">
                <l-tile-layer style="display:none" :url="url" :attribution="attribution" />
              </l-map>
            </div>
            <div style="z-index: 400;" class="absolute-center custom-caption">
              <div class="title">
                <div class="text-h6 text-primary">Voyage Reporting</div>
                <div class="text-h2 text-bold text-primary">MEDIAnS</div>
                <div class="text-h4 text-primary">by SeaShore</div>
              </div>
              <div class="text-content">
                <q-img class="logo" src="../../assets/login/logo.png"></q-img> | Lorem ipsum, dolor sit amet consectetur
                adipisicing elit. Aliquid exercitationem ipsum animi ab, minus sit maxime modi vitae non quia id.
                <q-btn flat class="btnContent bg-primary text-white">Explore MEDIAns</q-btn>
                <!-- <div class="text-h2">MEDIAnS</div>
                <div class="text-subtitle1">by SeaShore | Lorem ipsum dolor sit amet consectetur adipisicing elit. In
                  corporis accusamus esse </div> -->
              </div>
            </div>
          </q-carousel-slide>
        </q-carousel>
      </div>
    </div>
  </section>
</template>

<script>
import { ref } from 'vue'
import { LMap, LTileLayer, LMarker } from "@vue-leaflet/vue-leaflet";
import 'leaflet/dist/leaflet.css';
import L from 'leaflet';
export default {
  components: {
    LMap,
    LTileLayer,
    LMarker,
  },
  data() {
    return {
      url: 'https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png',
      attribution:
        '&copy; <a target="_blank" href="http://osm.org/copyright">OpenStreetMap</a> contributors',
      zoom: 5,
      center: [15.644196600866072, 466.52343750000006],
      bounds: null,
      slide: 1
    }
  },
  mounted() {
    setTimeout(() => {
      document.getElementsByClassName( 'leaflet-control-attribution' )[0].style.display = 'none';
    },500)
  },
  methods: {
    zoomUpdated(zoom) {
      this.zoom = zoom;
    },
    centerUpdated(center) {
      this.center = center;
    },
    boundsUpdated(bounds) {
      this.bounds = bounds;
    },
  }
}
</script>

<style scoped>
@import url('https://fonts.googleapis.com/css2?family=Anton&display=swap');

.logo {
  width: 40px;
}

.btnContent {
  position: absolute;
  bottom: 40px;
  right: 0px;
}

@media screen and (max-width: 940px) {
  .btnContent {
    position: static;
    width: 100%;
    margin-top: 20px;
  }

  .custom-caption {
    width: 0;
    margin-top: 0px !important;
  }
}

.banner {
  /* background: url('../../assets/tempbanner.png'); */
  /* background-repeat: no-repeat;
  background-size: cover; */
  width: 100%;
  height: 100vh;

}

.text-primary {
  color: #082e52;
}


.custom-caption {
  width: 80%;
  margin: 0 auto;
  margin-top: 180px;

}

.custom-caption .text-h2 {
  font-family: 'Anton', sans-serif;
  color: #f3bb08;
}


.banner .text-content {
  padding: 5px;
  margin-top: 20px;
  background-color: #fff;
  box-shadow: 0 3px 10px rgb(0 0 0 / 0.2);
  border-radius: 10px;
  position: relative;
  /* padding-top: 60px; */
}
</style>
