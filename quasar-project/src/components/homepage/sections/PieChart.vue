<template>
  <section class="q-pb-lg" style="height: 100%;">
    <div class="section-container">
      <div class="row ">
        <div class="col-12 text-center ">
          <h2 class="text-h6">{{ title }}</h2>
          <hr class="style-two" />
        </div>
      </div>
      <div class="row q-mt-lg">
        <div class="col-sm-8 col-xs-12" :style="`order: ${order1}`">
          <p>{{ lorem }}</p>
          <view-more></view-more>
        </div>
        <div class="col-sm-4 col-xs-12" :style="`order: ${isSMorder}`">
          <div ref="piechart" :id="idName" style="height: 250px;"></div>
        </div>
      </div>
    </div>
  </section>
</template>

<script>
import { ref } from 'vue'
import ViewMore from './ViewMore.vue'
export default {
  components: { ViewMore },
  props: ['title', 'order1', 'order2', 'idName'],
  data() {
    return {
      lorem: ' Lorem, ipsum dolor sit amet consectetur adipisicing elit. Voluptatem minus eos hic iure officiis? Odio odit quia voluptatem nobis error asperiores, quod quas illo reiciendis rem molestiae incidunt placeat suscipit. Commodi doloremque nulla quaerat neque assumenda nemo sint libero amet tempore nesciunt facilis dolore voluptatem aperiam animi totam quia magni voluptatum hic excepturi fuga atque ipsa, quasi deleniti itaque? Repudiandae? Eligendi quasi rem commodi corporis facilis, repellendus officia magnam ad esse quisquam in ex et provident delectus autem ut eius incidunt obcaecati. Eveniet, cum officiis ipsam sint laborum esse perferendis? ',
      model: false,
      options: {
        tooltip: {
          trigger: 'item',
          formatter: '{a} <br/>{b}: {c} ({d}%)'
        },
        series: [
          {
            name: 'Access From',
            type: 'pie',
            radius: '70%',
            data: [
              { value: 1048, name: 'Search Engine' },
              { value: 735, name: 'Direct' },
              { value: 580, name: 'Email' },
              { value: 484, name: 'Union Ads' },
              { value: 300, name: 'Video Ads' }
            ],
            emphasis: {
              itemStyle: {
                shadowBlur: 10,
                shadowOffsetX: 0,
                shadowColor: 'rgba(0, 0, 0, 0.5)'
              }
            }
          }
        ]
      },
      pie_chart: null
    }
  },
  computed: {
    isSMorder () {
      return this.$q.screen.gt.sm ? this.order2 : 0
    }
  },
  mounted() {
    this.init();
  },
  watch: {
    '$q.dark.isActive': function () {
      this.init();
    }
  },
  methods: {
    init() {
      let pieChart = document.getElementById(this.idName);
      echarts.dispose(pieChart);
      let theme = this.model ? 'dark' : 'light';
      this.pie_chart = echarts.init(pieChart, theme);
      this.pie_chart.setOption(this.options)
    },
    onResize() {
      if (this.pie_chart) {
        this.pie_chart.resize();
      }
    }
  }
}
</script>


<style>
</style>
