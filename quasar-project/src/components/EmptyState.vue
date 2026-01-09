<template>
  <div class="empty-state-container" :class="{ 'empty-state-compact': compact }">
    <!-- Illustration -->
    <div class="empty-state-illustration" :class="`illustration-${type}`">
      <q-icon :name="iconName" :size="compact ? '48px' : '64px'" :color="iconColor" />
      <div class="illustration-bg"></div>
    </div>

    <!-- Title -->
    <div class="empty-state-title" v-if="title">{{ title }}</div>

    <!-- Description -->
    <div class="empty-state-description" v-if="description">{{ description }}</div>

    <!-- Hint -->
    <div class="empty-state-hint" v-if="hint">
      <q-icon name="lightbulb" size="14px" class="q-mr-xs" />
      {{ hint }}
    </div>

    <!-- Action Button -->
    <div class="empty-state-action" v-if="actionLabel">
      <q-btn
        :color="actionColor"
        :icon="actionIcon"
        :label="actionLabel"
        :outline="actionOutline"
        @click="$emit('action')"
        class="action-btn"
      />
    </div>
  </div>
</template>

<script>
export default {
  name: 'EmptyState',

  props: {
    type: {
      type: String,
      default: 'default',
      validator: (v) => ['default', 'sessions', 'clients', 'vouchers', 'transactions', 'search', 'error', 'offline'].includes(v)
    },
    title: {
      type: String,
      default: ''
    },
    description: {
      type: String,
      default: ''
    },
    hint: {
      type: String,
      default: ''
    },
    actionLabel: {
      type: String,
      default: ''
    },
    actionIcon: {
      type: String,
      default: ''
    },
    actionColor: {
      type: String,
      default: 'primary'
    },
    actionOutline: {
      type: Boolean,
      default: false
    },
    compact: {
      type: Boolean,
      default: false
    }
  },

  emits: ['action'],

  computed: {
    iconName() {
      const icons = {
        default: 'inbox',
        sessions: 'wifi_off',
        clients: 'people_outline',
        vouchers: 'confirmation_number',
        transactions: 'receipt_long',
        search: 'search_off',
        error: 'error_outline',
        offline: 'cloud_off'
      }
      return icons[this.type] || icons.default
    },

    iconColor() {
      const colors = {
        default: 'grey-4',
        sessions: 'blue-grey-3',
        clients: 'teal-3',
        vouchers: 'amber-4',
        transactions: 'purple-3',
        search: 'grey-4',
        error: 'red-3',
        offline: 'grey-5'
      }
      return colors[this.type] || colors.default
    }
  }
}
</script>

<style lang="scss" scoped>
.empty-state-container {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 48px 24px;
  text-align: center;
}

.empty-state-compact {
  padding: 24px 16px;
}

.empty-state-illustration {
  position: relative;
  margin-bottom: 16px;

  .illustration-bg {
    position: absolute;
    top: 50%;
    left: 50%;
    transform: translate(-50%, -50%);
    width: 100px;
    height: 100px;
    border-radius: 50%;
    background: linear-gradient(135deg, #f1f5f9 0%, #e2e8f0 100%);
    z-index: -1;
  }

  &.illustration-sessions .illustration-bg {
    background: linear-gradient(135deg, #e0f2fe 0%, #bae6fd 100%);
  }

  &.illustration-clients .illustration-bg {
    background: linear-gradient(135deg, #d1fae5 0%, #a7f3d0 100%);
  }

  &.illustration-vouchers .illustration-bg {
    background: linear-gradient(135deg, #fef3c7 0%, #fde68a 100%);
  }

  &.illustration-transactions .illustration-bg {
    background: linear-gradient(135deg, #ede9fe 0%, #ddd6fe 100%);
  }

  &.illustration-error .illustration-bg {
    background: linear-gradient(135deg, #fee2e2 0%, #fecaca 100%);
  }
}

.empty-state-compact .illustration-bg {
  width: 72px;
  height: 72px;
}

.empty-state-title {
  font-size: 18px;
  font-weight: 600;
  color: #374151;
  margin-bottom: 8px;
}

.empty-state-compact .empty-state-title {
  font-size: 15px;
}

.empty-state-description {
  font-size: 14px;
  color: #6b7280;
  max-width: 320px;
  line-height: 1.5;
}

.empty-state-compact .empty-state-description {
  font-size: 13px;
  max-width: 240px;
}

.empty-state-hint {
  display: flex;
  align-items: center;
  font-size: 12px;
  color: #9ca3af;
  margin-top: 16px;
  padding: 8px 16px;
  background: #f9fafb;
  border-radius: 8px;
}

.empty-state-action {
  margin-top: 20px;

  .action-btn {
    border-radius: 10px;
    font-weight: 600;
  }
}
</style>
