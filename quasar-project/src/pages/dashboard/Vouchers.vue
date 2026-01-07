<template>
  <q-page class="q-pa-md q-pa-lg-lg">
    <!-- Page Header -->
    <div class="row items-center q-mb-lg">
      <div class="col">
        <div class="text-h4 text-weight-bold text-grey-9">Vouchers</div>
        <div class="text-body2 text-grey-6">Generate and manage prepaid WiFi voucher codes</div>
      </div>
      <div class="col-auto">
        <q-btn color="primary" icon="add" label="Generate Vouchers" @click="showGenerateDialog" class="btn-modern" />
      </div>
    </div>

    <!-- Stats Row -->
    <div class="row q-col-gutter-md q-mb-lg">
      <div class="col-6 col-sm-3">
        <q-card class="modern-card stat-card-mini">
          <q-card-section class="q-pa-md">
            <div class="row items-center">
              <q-avatar size="40px" color="positive" text-color="white" class="q-mr-md">
                <q-icon name="check_circle" size="20px" />
              </q-avatar>
              <div>
                <div class="text-h5 text-weight-bold">{{ availableCount }}</div>
                <div class="text-caption text-grey-6">Available</div>
              </div>
            </div>
          </q-card-section>
        </q-card>
      </div>
      <div class="col-6 col-sm-3">
        <q-card class="modern-card stat-card-mini">
          <q-card-section class="q-pa-md">
            <div class="row items-center">
              <q-avatar size="40px" color="info" text-color="white" class="q-mr-md">
                <q-icon name="done_all" size="20px" />
              </q-avatar>
              <div>
                <div class="text-h5 text-weight-bold">{{ usedCount }}</div>
                <div class="text-caption text-grey-6">Used</div>
              </div>
            </div>
          </q-card-section>
        </q-card>
      </div>
      <div class="col-6 col-sm-3">
        <q-card class="modern-card stat-card-mini">
          <q-card-section class="q-pa-md">
            <div class="row items-center">
              <q-avatar size="40px" color="warning" text-color="white" class="q-mr-md">
                <q-icon name="schedule" size="20px" />
              </q-avatar>
              <div>
                <div class="text-h5 text-weight-bold">{{ expiredCount }}</div>
                <div class="text-caption text-grey-6">Expired</div>
              </div>
            </div>
          </q-card-section>
        </q-card>
      </div>
      <div class="col-6 col-sm-3">
        <q-card class="modern-card stat-card-mini">
          <q-card-section class="q-pa-md">
            <div class="row items-center">
              <q-avatar size="40px" color="primary" text-color="white" class="q-mr-md">
                <q-icon name="tag" size="20px" />
              </q-avatar>
              <div>
                <div class="text-h5 text-weight-bold">{{ vouchers.length }}</div>
                <div class="text-caption text-grey-6">Total</div>
              </div>
            </div>
          </q-card-section>
        </q-card>
      </div>
    </div>

    <!-- Filters Card -->
    <q-card class="modern-card q-mb-md">
      <q-card-section>
        <div class="row q-col-gutter-md items-end">
          <div class="col-12 col-sm-4">
            <div class="text-caption text-grey-7 q-mb-xs">Filter by Status</div>
            <q-select
              v-model="statusFilter"
              :options="statusOptions"
              emit-value
              map-options
              clearable
              dense
              outlined
              class="modern-input"
            >
              <template v-slot:prepend>
                <q-icon name="filter_list" color="grey-6" />
              </template>
            </q-select>
          </div>
          <div class="col-12 col-sm-4">
            <div class="text-caption text-grey-7 q-mb-xs">Search Code</div>
            <q-input
              v-model="codeFilter"
              dense
              outlined
              clearable
              placeholder="Enter voucher code..."
              class="modern-input"
              @keyup.enter="applyFilters"
            >
              <template v-slot:prepend>
                <q-icon name="search" color="grey-6" />
              </template>
            </q-input>
          </div>
          <div class="col-12 col-sm-4">
            <q-btn
              color="primary"
              label="Apply Filters"
              icon="filter_alt"
              @click="applyFilters"
              class="full-width btn-modern"
            />
          </div>
        </div>
      </q-card-section>
    </q-card>

    <!-- Vouchers Table -->
    <q-card class="modern-card">
      <q-table
        :rows="filteredVouchers"
        :columns="columns"
        row-key="id"
        :loading="loading"
        v-model:pagination="pagination"
        flat
        class="modern-table"
        :rows-per-page-options="[10, 15, 25, 50]"
      >
        <template v-slot:top-right>
          <div class="text-caption text-grey-6">
            Showing {{ paginationInfo }}
          </div>
        </template>
        <template v-slot:body-cell-code="props">
          <q-td :props="props">
            <div class="voucher-code-cell">
              <code class="voucher-code">{{ props.row.code }}</code>
              <q-btn
                flat
                round
                dense
                icon="content_copy"
                size="sm"
                color="grey-7"
                @click="copyCode(props.row.code)"
              >
                <q-tooltip>Copy code</q-tooltip>
              </q-btn>
            </div>
          </q-td>
        </template>

        <template v-slot:body-cell-rate_plan_name="props">
          <q-td :props="props">
            <div class="text-weight-medium">{{ props.row.rate_plan_name }}</div>
            <div class="text-caption text-grey-6">₱{{ props.row.price || '0' }}</div>
          </q-td>
        </template>

        <template v-slot:body-cell-status="props">
          <q-td :props="props">
            <q-chip
              :color="getStatusColor(props.row.status)"
              text-color="white"
              size="sm"
              class="status-chip"
            >
              <q-icon :name="getStatusIcon(props.row.status)" size="14px" class="q-mr-xs" />
              {{ props.row.status }}
            </q-chip>
          </q-td>
        </template>

        <template v-slot:body-cell-used_by_mac="props">
          <q-td :props="props">
            <span v-if="props.row.used_by_mac" class="text-weight-medium">
              {{ props.row.used_by_mac }}
            </span>
            <span v-else class="text-grey-5">-</span>
          </q-td>
        </template>

        <template v-slot:body-cell-created_at="props">
          <q-td :props="props">
            <div class="text-weight-medium">{{ formatDate(props.row.created_at) }}</div>
            <div class="text-caption text-grey-6">{{ formatTime(props.row.created_at) }}</div>
          </q-td>
        </template>

        <template v-slot:body-cell-actions="props">
          <q-td :props="props">
            <q-btn
              v-if="props.row.status === 'available'"
              flat
              round
              dense
              icon="cancel"
              color="negative"
              @click="cancelVoucher(props.row)"
            >
              <q-tooltip>Cancel Voucher</q-tooltip>
            </q-btn>
          </q-td>
        </template>

        <template v-slot:no-data>
          <div class="empty-state q-py-xl">
            <div class="empty-state-icon">
              <q-icon name="confirmation_number" size="64px" color="grey-4" />
            </div>
            <div class="text-h6 text-grey-7 q-mt-md">No Vouchers Yet</div>
            <div class="text-body2 text-grey-5 q-mb-lg" style="max-width: 300px; margin: 0 auto;">
              Generate your first voucher codes to start accepting payments from customers.
            </div>
            <q-btn
              color="primary"
              icon="add"
              label="Generate Vouchers"
              @click="showGenerateDialog"
              class="btn-modern"
            />
            <div class="q-mt-md">
              <a href="#" class="text-primary text-caption" @click.prevent="showHelp = true">
                <q-icon name="help_outline" size="14px" class="q-mr-xs" />
                Learn more about vouchers
              </a>
            </div>
          </div>
        </template>
      </q-table>
    </q-card>

    <!-- Generate Dialog -->
    <q-dialog v-model="generateDialog">
      <q-card style="min-width: 420px" class="modern-card">
        <q-card-section class="row items-center q-pb-none">
          <div class="text-h6 text-weight-bold">Generate Vouchers</div>
          <q-space />
          <q-btn icon="close" flat round dense v-close-popup />
        </q-card-section>

        <q-card-section class="q-gutter-md">
          <div>
            <div class="text-caption text-grey-7 q-mb-xs">Rate Plan</div>
            <q-select
              v-model="generateForm.rate_plan_id"
              :options="ratePlanOptions"
              emit-value
              map-options
              outlined
              dense
              class="modern-input"
            />
          </div>

          <div class="row q-col-gutter-md">
            <div class="col-6">
              <div class="text-caption text-grey-7 q-mb-xs">Quantity <span class="text-negative">*</span></div>
              <q-input
                v-model.number="generateForm.quantity"
                type="number"
                outlined
                dense
                min="1"
                max="100"
                class="modern-input"
                :rules="[
                  val => !!val || 'Quantity is required',
                  val => val >= 1 || 'Minimum quantity is 1',
                  val => val <= 100 || 'Maximum quantity is 100'
                ]"
                lazy-rules
                ref="quantityInput"
                hint="Enter 1-100 vouchers"
              />
            </div>
            <div class="col-6">
              <div class="text-caption text-grey-7 q-mb-xs">Code Length</div>
              <q-input
                v-model.number="generateForm.code_length"
                type="number"
                outlined
                dense
                min="6"
                max="16"
                class="modern-input"
                :rules="[
                  val => val >= 6 || 'Minimum length is 6',
                  val => val <= 16 || 'Maximum length is 16'
                ]"
                lazy-rules
                hint="6-16 characters"
              />
            </div>
          </div>

          <div>
            <div class="text-caption text-grey-7 q-mb-xs">Expires In (Days)</div>
            <q-input
              v-model.number="generateForm.expires_in_days"
              type="number"
              outlined
              dense
              min="0"
              hint="Set to 0 for no expiration"
              class="modern-input"
            />
          </div>

          <div class="quick-quantity-buttons">
            <q-btn
              v-for="qty in [5, 10, 25, 50]"
              :key="qty"
              outline
              :color="generateForm.quantity === qty ? 'primary' : 'grey-7'"
              :label="qty"
              @click="generateForm.quantity = qty"
              size="sm"
            />
          </div>
        </q-card-section>

        <q-card-actions align="right" class="q-pa-md">
          <q-btn flat label="Cancel" color="grey-7" v-close-popup />
          <q-btn
            color="primary"
            label="Generate"
            icon="auto_awesome"
            @click="handleGenerateVouchers"
            :loading="generating"
            class="btn-modern"
          />
        </q-card-actions>
      </q-card>
    </q-dialog>

    <!-- Generated Vouchers Dialog -->
    <q-dialog v-model="generatedDialog">
      <q-card style="min-width: 450px" class="modern-card">
        <q-card-section class="row items-center q-pb-none">
          <div>
            <div class="text-h6 text-weight-bold">Vouchers Generated!</div>
            <div class="text-caption text-grey-6">{{ generatedVouchers.length }} vouchers created successfully</div>
          </div>
          <q-space />
          <q-btn icon="close" flat round dense v-close-popup />
        </q-card-section>

        <q-card-section>
          <q-btn
            color="primary"
            icon="content_copy"
            label="Copy All Codes"
            @click="copyAllCodes"
            class="full-width q-mb-md btn-modern"
          />

          <div class="voucher-grid">
            <div
              v-for="voucher in generatedVouchers"
              :key="voucher.id"
              class="voucher-chip"
              @click="copyCode(voucher.code)"
            >
              <code>{{ voucher.code }}</code>
              <q-icon name="content_copy" size="14px" class="q-ml-xs" />
            </div>
          </div>
        </q-card-section>

        <q-card-actions align="right" class="q-pa-md">
          <q-btn color="primary" label="Done" v-close-popup class="btn-modern" />
        </q-card-actions>
      </q-card>
    </q-dialog>
  </q-page>
</template>

<script>
import { mapGetters, mapActions } from 'vuex'
import { copyToClipboard } from 'quasar'

export default {
  name: 'VouchersPage',

  data() {
    return {
      statusFilter: null,
      codeFilter: '',
      statusOptions: [
        { label: 'All Vouchers', value: null },
        { label: 'Available', value: 'available' },
        { label: 'Used', value: 'used' },
        { label: 'Expired', value: 'expired' },
        { label: 'Cancelled', value: 'cancelled' }
      ],
      columns: [
        { name: 'code', label: 'Code', field: 'code', align: 'left', sortable: true },
        { name: 'rate_plan_name', label: 'Plan', field: 'rate_plan_name', align: 'left' },
        { name: 'status', label: 'Status', field: 'status', align: 'center' },
        { name: 'used_by_mac', label: 'Used By', field: 'used_by_mac', align: 'left' },
        { name: 'created_at', label: 'Created', field: 'created_at', align: 'left', sortable: true },
        { name: 'actions', label: '', field: 'actions', align: 'center' }
      ],
      generateDialog: false,
      generatedDialog: false,
      generating: false,
      generateForm: {
        rate_plan_id: null,
        quantity: 10,
        code_length: 8,
        expires_in_days: 30
      },
      generatedVouchers: [],
      pagination: {
        sortBy: 'created_at',
        descending: true,
        page: 1,
        rowsPerPage: 15
      }
    }
  },

  computed: {
    ...mapGetters('dashboard', ['vouchers', 'ratePlans', 'loading']),

    ratePlanOptions() {
      return this.ratePlans.map(plan => ({
        label: `${plan.name} - ₱${plan.price_peso}`,
        value: plan.id
      }))
    },

    filteredVouchers() {
      let result = this.vouchers || []
      if (this.statusFilter) {
        result = result.filter(v => v.status === this.statusFilter)
      }
      if (this.codeFilter) {
        result = result.filter(v => v.code.toLowerCase().includes(this.codeFilter.toLowerCase()))
      }
      return result
    },

    availableCount() {
      return (this.vouchers || []).filter(v => v.status === 'available').length
    },

    usedCount() {
      return (this.vouchers || []).filter(v => v.status === 'used').length
    },

    expiredCount() {
      return (this.vouchers || []).filter(v => v.status === 'expired').length
    },

    paginationInfo() {
      const total = this.filteredVouchers.length
      if (total === 0) return '0 vouchers'
      const start = (this.pagination.page - 1) * this.pagination.rowsPerPage + 1
      const end = Math.min(this.pagination.page * this.pagination.rowsPerPage, total)
      return `${start}-${end} of ${total} vouchers`
    }
  },

  methods: {
    ...mapActions('dashboard', ['fetchVouchers', 'fetchRatePlans', 'generateVouchers']),

    getStatusColor(status) {
      const colors = {
        available: 'positive',
        used: 'info',
        expired: 'warning',
        cancelled: 'negative'
      }
      return colors[status] || 'grey'
    },

    getStatusIcon(status) {
      const icons = {
        available: 'check_circle',
        used: 'done_all',
        expired: 'schedule',
        cancelled: 'cancel'
      }
      return icons[status] || 'help'
    },

    formatDate(dateStr) {
      if (!dateStr) return 'N/A'
      return new Date(dateStr).toLocaleDateString('en-US', { month: 'short', day: 'numeric' })
    },

    formatTime(dateStr) {
      if (!dateStr) return ''
      return new Date(dateStr).toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit' })
    },

    applyFilters() {
      const params = {}
      if (this.statusFilter) params.status = this.statusFilter
      this.fetchVouchers(params)
    },

    showGenerateDialog() {
      if (this.ratePlans.length > 0) {
        this.generateForm.rate_plan_id = this.ratePlans[0].id
      }
      this.generateDialog = true
    },

    async handleGenerateVouchers() {
      // Validate rate plan
      if (!this.generateForm.rate_plan_id) {
        this.$q.notify({
          type: 'warning',
          message: 'Please select a rate plan',
          caption: 'A rate plan is required to generate vouchers',
          icon: 'warning',
          position: 'top'
        })
        return
      }

      // Validate quantity
      const qty = this.generateForm.quantity
      if (!qty || qty < 1) {
        this.$q.notify({
          type: 'negative',
          message: 'Invalid quantity',
          caption: 'Quantity must be at least 1',
          icon: 'error',
          position: 'top'
        })
        return
      }
      if (qty > 100) {
        this.$q.notify({
          type: 'negative',
          message: 'Quantity too large',
          caption: 'Maximum 100 vouchers can be generated at once',
          icon: 'error',
          position: 'top'
        })
        return
      }

      // Validate code length
      const codeLen = this.generateForm.code_length
      if (codeLen < 6 || codeLen > 16) {
        this.$q.notify({
          type: 'negative',
          message: 'Invalid code length',
          caption: 'Code length must be between 6 and 16 characters',
          icon: 'error',
          position: 'top'
        })
        return
      }

      this.generating = true
      try {
        const result = await this.$store.dispatch('dashboard/generateVouchers', this.generateForm)
        this.generatedVouchers = result
        this.generateDialog = false
        this.generatedDialog = true
        this.$q.notify({
          type: 'positive',
          message: `Successfully generated ${result.length} vouchers`,
          caption: `Plan: ${this.getSelectedPlanName()}`,
          icon: 'check_circle',
          position: 'top'
        })
      } catch (error) {
        const errorMsg = error.response?.data?.detail || error.response?.data?.message || error.message
        this.$q.notify({
          type: 'negative',
          message: 'Failed to generate vouchers',
          caption: errorMsg || 'Please check your input and try again',
          icon: 'error',
          position: 'top',
          timeout: 5000
        })
      } finally {
        this.generating = false
      }
    },

    getSelectedPlanName() {
      const plan = this.ratePlans.find(p => p.id === this.generateForm.rate_plan_id)
      return plan ? plan.name : 'Unknown'
    },

    copyCode(code) {
      copyToClipboard(code).then(() => {
        this.$q.notify({
          type: 'positive',
          message: 'Code copied!',
          timeout: 1000,
          icon: 'content_copy'
        })
      })
    },

    copyAllCodes() {
      const codes = this.generatedVouchers.map(v => v.code).join('\n')
      copyToClipboard(codes).then(() => {
        this.$q.notify({
          type: 'positive',
          message: 'All codes copied!',
          icon: 'content_copy'
        })
      })
    },

    async cancelVoucher(voucher) {
      this.$q.dialog({
        title: 'Cancel Voucher',
        message: `Are you sure you want to cancel voucher ${voucher.code}?`,
        cancel: { label: 'Keep', flat: true },
        ok: { label: 'Cancel Voucher', color: 'negative' }
      }).onOk(async () => {
        try {
          const token = this.$store.getters['auth/token']
          await this.$api.patch(`/api/dashboard/vouchers/${voucher.id}/`, { status: 'cancelled' }, {
            headers: { Authorization: `Bearer ${token}` }
          })
          this.$q.notify({ type: 'positive', message: 'Voucher cancelled', icon: 'check_circle' })
          this.fetchVouchers()
        } catch (error) {
          this.$q.notify({ type: 'negative', message: 'Failed to cancel voucher' })
        }
      })
    }
  },

  mounted() {
    this.fetchVouchers()
    this.fetchRatePlans()
  }
}
</script>

<style lang="scss" scoped>
.modern-card {
  border-radius: 16px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.08);
  border: 1px solid rgba(0, 0, 0, 0.05);
}

.btn-modern {
  border-radius: 10px;
  font-weight: 600;
}

.modern-input {
  :deep(.q-field__control) {
    border-radius: 10px;
  }
}

.stat-card-mini {
  transition: transform 0.2s ease;

  &:hover {
    transform: translateY(-2px);
  }
}

.modern-table {
  :deep(thead tr th) {
    font-weight: 600;
    color: #64748b;
    font-size: 12px;
    text-transform: uppercase;
    letter-spacing: 0.5px;
  }

  :deep(tbody tr) {
    transition: background 0.2s ease;

    &:hover {
      background: #f8fafc;
    }
  }
}

.voucher-code-cell {
  display: flex;
  align-items: center;
  gap: 8px;
}

.voucher-code {
  background: #f1f5f9;
  padding: 6px 12px;
  border-radius: 8px;
  font-size: 14px;
  font-weight: 600;
  color: #1e293b;
  letter-spacing: 1px;
}

.status-chip {
  font-weight: 600;
  font-size: 11px;
  text-transform: uppercase;
}

.empty-state {
  text-align: center;
  padding: 64px 24px;

  .empty-state-icon {
    width: 100px;
    height: 100px;
    margin: 0 auto 16px;
    background: linear-gradient(135deg, #f1f5f9 0%, #e2e8f0 100%);
    border-radius: 50%;
    display: flex;
    align-items: center;
    justify-content: center;
  }
}

.quick-quantity-buttons {
  display: flex;
  gap: 8px;
}

.voucher-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(140px, 1fr));
  gap: 8px;
  max-height: 300px;
  overflow-y: auto;
}

.voucher-chip {
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 10px;
  background: #f1f5f9;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.2s ease;

  code {
    font-weight: 600;
    letter-spacing: 1px;
  }

  &:hover {
    background: #e2e8f0;
  }
}
</style>
