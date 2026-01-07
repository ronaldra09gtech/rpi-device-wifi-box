<template>
  <q-item
    clickable
    v-ripple
    :to="to"
    :class="['nav-item', 'rounded-borders', 'q-mx-sm', 'q-mb-xs', { 'nav-item-active': active }]"
    :aria-label="label"
    :aria-current="active ? 'page' : undefined"
  >
    <q-item-section avatar>
      <q-icon :name="icon" size="22px" />
    </q-item-section>
    <q-item-section v-show="!mini">
      <q-item-label class="text-weight-medium">{{ label }}</q-item-label>
    </q-item-section>
    <q-item-section side v-if="badge && !mini">
      <q-badge :color="badgeColor || 'primary'" :label="badge" rounded />
    </q-item-section>
    <q-tooltip v-if="mini" anchor="center right" self="center left">{{ label }}</q-tooltip>
  </q-item>
</template>

<script>
export default {
  name: 'NavItem',
  props: {
    icon: {
      type: String,
      required: true
    },
    label: {
      type: String,
      required: true
    },
    to: {
      type: String,
      required: true
    },
    badge: {
      type: [String, Number],
      default: null
    },
    badgeColor: {
      type: String,
      default: 'primary'
    },
    mini: {
      type: Boolean,
      default: false
    },
    active: {
      type: Boolean,
      default: false
    }
  }
}
</script>

<style lang="scss" scoped>
.nav-item {
  min-height: 44px;
  border-radius: 8px;
  color: #64748b;
  transition: all 0.2s ease;

  &:hover {
    background: rgba(99, 102, 241, 0.08);
    color: #6366f1;
  }

  &:focus {
    outline: 2px solid #6366f1;
    outline-offset: 2px;
  }
}

.nav-item-active {
  background: rgba(99, 102, 241, 0.12) !important;
  color: #6366f1 !important;
  border-left: 3px solid #6366f1;

  :deep(.q-icon) {
    color: #6366f1;
  }
}
</style>
