<template>
  <div class="skeleton-loader">
    <!-- Stat Cards Skeleton -->
    <div v-if="type === 'stats'" class="row q-col-gutter-md">
      <div v-for="i in 4" :key="i" class="col-12 col-sm-6 col-lg-3">
        <q-card class="modern-card" flat>
          <q-card-section>
            <div class="row items-start justify-between">
              <div class="col">
                <div class="skeleton-text skeleton-text--subtitle q-mb-sm"></div>
                <div class="skeleton-text skeleton-text--title q-mb-xs"></div>
                <div class="skeleton-text" style="width: 50%;"></div>
              </div>
              <div class="skeleton-avatar"></div>
            </div>
          </q-card-section>
        </q-card>
      </div>
    </div>

    <!-- Chart Skeleton -->
    <div v-else-if="type === 'chart'">
      <q-card class="modern-card" flat>
        <q-card-section>
          <div class="row items-center justify-between q-mb-md">
            <div>
              <div class="skeleton-text skeleton-text--title" style="width: 150px;"></div>
              <div class="skeleton-text skeleton-text--subtitle" style="width: 100px;"></div>
            </div>
            <div class="skeleton-text" style="width: 120px; height: 32px;"></div>
          </div>
          <div class="skeleton-chart"></div>
        </q-card-section>
      </q-card>
    </div>

    <!-- Table Skeleton -->
    <div v-else-if="type === 'table'">
      <q-card class="modern-card" flat>
        <q-card-section>
          <div class="skeleton-text skeleton-text--title q-mb-md" style="width: 200px;"></div>
          <div v-for="i in rows" :key="i" class="skeleton-row"></div>
        </q-card-section>
      </q-card>
    </div>

    <!-- Card Skeleton -->
    <div v-else-if="type === 'card'">
      <q-card class="modern-card" flat>
        <q-card-section>
          <div class="skeleton-text skeleton-text--title q-mb-sm"></div>
          <div class="skeleton-text" style="width: 80%;"></div>
          <div class="skeleton-text" style="width: 60%;"></div>
        </q-card-section>
      </q-card>
    </div>

    <!-- List Skeleton -->
    <div v-else-if="type === 'list'">
      <div v-for="i in rows" :key="i" class="row items-center q-mb-md">
        <div class="skeleton-avatar q-mr-md"></div>
        <div class="col">
          <div class="skeleton-text skeleton-text--title" style="width: 40%;"></div>
          <div class="skeleton-text skeleton-text--subtitle" style="width: 25%;"></div>
        </div>
      </div>
    </div>

    <!-- Default Skeleton -->
    <div v-else>
      <div class="skeleton-card"></div>
    </div>
  </div>
</template>

<script>
export default {
  name: 'SkeletonLoader',
  props: {
    type: {
      type: String,
      default: 'card',
      validator: (val) => ['stats', 'chart', 'table', 'card', 'list'].includes(val)
    },
    rows: {
      type: Number,
      default: 5
    }
  }
}
</script>

<style lang="scss" scoped>
.skeleton-loader {
  width: 100%;
}
</style>
