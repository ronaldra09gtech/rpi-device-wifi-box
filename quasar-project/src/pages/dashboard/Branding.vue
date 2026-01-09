<template>
  <q-page class="q-pa-md">
    <!-- Page Header -->
    <div class="row items-center q-mb-lg">
      <div class="col">
        <h5 class="q-ma-none text-weight-bold text-grey-9">Portal Branding</h5>
        <p class="text-grey-6 q-mb-none q-mt-xs">Customize your captive portal appearance</p>
      </div>
      <div class="col-auto">
        <q-btn
          color="primary"
          icon="save"
          label="Save Changes"
          :loading="saving"
          @click="saveBranding"
        />
      </div>
    </div>

    <div class="row q-col-gutter-lg">
      <!-- Left Column - Settings -->
      <div class="col-12 col-md-7">
        <!-- Business Identity -->
        <q-card class="modern-card q-mb-md">
          <q-card-section>
            <div class="text-subtitle1 text-weight-bold q-mb-md">
              <q-icon name="business" class="q-mr-sm" />
              Business Identity
            </div>

            <q-input
              v-model="branding.business_name"
              label="Business Name"
              outlined
              dense
              class="q-mb-md"
            />

            <q-input
              v-model="branding.tagline"
              label="Tagline"
              outlined
              dense
              hint="Short description shown under logo"
            />
          </q-card-section>
        </q-card>

        <!-- Logo & Images -->
        <q-card class="modern-card q-mb-md">
          <q-card-section>
            <div class="text-subtitle1 text-weight-bold q-mb-md">
              <q-icon name="image" class="q-mr-sm" />
              Logo & Images
            </div>

            <div class="row q-col-gutter-md">
              <!-- Logo Upload -->
              <div class="col-12 col-sm-6">
                <div class="text-caption text-grey-7 q-mb-sm">Logo</div>
                <div class="upload-box" @click="triggerFileInput('logo')">
                  <img
                    v-if="branding.logo_url"
                    :src="branding.logo_url"
                    class="uploaded-image"
                  />
                  <div v-else class="upload-placeholder">
                    <q-icon name="add_photo_alternate" size="48px" color="grey-5" />
                    <div class="text-caption text-grey-6 q-mt-sm">Click to upload logo</div>
                  </div>
                  <input
                    ref="logoInput"
                    type="file"
                    accept="image/*"
                    style="display: none"
                    @change="handleFileUpload($event, 'logo')"
                  />
                </div>
                <div class="row q-mt-sm q-gutter-xs">
                  <q-btn
                    v-if="branding.logo_url"
                    flat
                    dense
                    size="sm"
                    color="negative"
                    icon="delete"
                    label="Remove"
                    @click="removeImage('logo')"
                  />
                </div>
                <q-input
                  v-model.number="branding.logo_width"
                  label="Logo Width (px)"
                  type="number"
                  outlined
                  dense
                  class="q-mt-sm"
                />
              </div>

              <!-- Background Image Upload -->
              <div class="col-12 col-sm-6">
                <div class="text-caption text-grey-7 q-mb-sm">Background Image</div>
                <div class="upload-box" @click="triggerFileInput('background')">
                  <img
                    v-if="branding.background_image_url"
                    :src="branding.background_image_url"
                    class="uploaded-image"
                  />
                  <div v-else class="upload-placeholder">
                    <q-icon name="wallpaper" size="48px" color="grey-5" />
                    <div class="text-caption text-grey-6 q-mt-sm">Click to upload background</div>
                  </div>
                  <input
                    ref="backgroundInput"
                    type="file"
                    accept="image/*"
                    style="display: none"
                    @change="handleFileUpload($event, 'background')"
                  />
                </div>
                <div class="row q-mt-sm q-gutter-xs">
                  <q-btn
                    v-if="branding.background_image_url"
                    flat
                    dense
                    size="sm"
                    color="negative"
                    icon="delete"
                    label="Remove"
                    @click="removeImage('background')"
                  />
                </div>
                <q-toggle
                  v-model="branding.background_overlay"
                  label="Dark overlay on background"
                  class="q-mt-sm"
                />
                <q-slider
                  v-if="branding.background_overlay"
                  v-model="branding.background_overlay_opacity"
                  :min="0.1"
                  :max="0.9"
                  :step="0.1"
                  label
                  :label-value="'Opacity: ' + branding.background_overlay_opacity"
                  class="q-mt-sm"
                />
              </div>
            </div>
          </q-card-section>
        </q-card>

        <!-- Colors -->
        <q-card class="modern-card q-mb-md">
          <q-card-section>
            <div class="text-subtitle1 text-weight-bold q-mb-md">
              <q-icon name="palette" class="q-mr-sm" />
              Colors
            </div>

            <div class="row q-col-gutter-md">
              <div class="col-6 col-sm-4">
                <div class="text-caption text-grey-7 q-mb-sm">Primary Color</div>
                <div class="color-picker-wrapper">
                  <div
                    class="color-preview"
                    :style="{ backgroundColor: branding.primary_color }"
                    @click="$refs.primaryColor.click()"
                  ></div>
                  <input
                    ref="primaryColor"
                    type="color"
                    v-model="branding.primary_color"
                    class="color-input"
                  />
                  <q-input
                    v-model="branding.primary_color"
                    dense
                    outlined
                    class="q-mt-xs"
                  />
                </div>
              </div>

              <div class="col-6 col-sm-4">
                <div class="text-caption text-grey-7 q-mb-sm">Secondary Color</div>
                <div class="color-picker-wrapper">
                  <div
                    class="color-preview"
                    :style="{ backgroundColor: branding.secondary_color }"
                    @click="$refs.secondaryColor.click()"
                  ></div>
                  <input
                    ref="secondaryColor"
                    type="color"
                    v-model="branding.secondary_color"
                    class="color-input"
                  />
                  <q-input
                    v-model="branding.secondary_color"
                    dense
                    outlined
                    class="q-mt-xs"
                  />
                </div>
              </div>

              <div class="col-6 col-sm-4">
                <div class="text-caption text-grey-7 q-mb-sm">Accent Color</div>
                <div class="color-picker-wrapper">
                  <div
                    class="color-preview"
                    :style="{ backgroundColor: branding.accent_color }"
                    @click="$refs.accentColor.click()"
                  ></div>
                  <input
                    ref="accentColor"
                    type="color"
                    v-model="branding.accent_color"
                    class="color-input"
                  />
                  <q-input
                    v-model="branding.accent_color"
                    dense
                    outlined
                    class="q-mt-xs"
                  />
                </div>
              </div>

              <div class="col-6 col-sm-4">
                <div class="text-caption text-grey-7 q-mb-sm">Background Color</div>
                <div class="color-picker-wrapper">
                  <div
                    class="color-preview"
                    :style="{ backgroundColor: branding.background_color }"
                    @click="$refs.backgroundColor.click()"
                  ></div>
                  <input
                    ref="backgroundColor"
                    type="color"
                    v-model="branding.background_color"
                    class="color-input"
                  />
                  <q-input
                    v-model="branding.background_color"
                    dense
                    outlined
                    class="q-mt-xs"
                  />
                </div>
              </div>

              <div class="col-6 col-sm-4">
                <div class="text-caption text-grey-7 q-mb-sm">Text Color</div>
                <div class="color-picker-wrapper">
                  <div
                    class="color-preview"
                    :style="{ backgroundColor: branding.text_color }"
                    @click="$refs.textColor.click()"
                  ></div>
                  <input
                    ref="textColor"
                    type="color"
                    v-model="branding.text_color"
                    class="color-input"
                  />
                  <q-input
                    v-model="branding.text_color"
                    dense
                    outlined
                    class="q-mt-xs"
                  />
                </div>
              </div>
            </div>
          </q-card-section>
        </q-card>

        <!-- Welcome Message -->
        <q-card class="modern-card q-mb-md">
          <q-card-section>
            <div class="text-subtitle1 text-weight-bold q-mb-md">
              <q-icon name="chat" class="q-mr-sm" />
              Welcome Message
            </div>

            <q-input
              v-model="branding.welcome_title"
              label="Welcome Title"
              outlined
              dense
              class="q-mb-md"
            />

            <q-input
              v-model="branding.welcome_message"
              label="Welcome Message"
              outlined
              dense
              type="textarea"
              rows="3"
            />
          </q-card-section>
        </q-card>

        <!-- Instructions -->
        <q-card class="modern-card q-mb-md">
          <q-card-section>
            <div class="row items-center q-mb-md">
              <div class="text-subtitle1 text-weight-bold">
                <q-icon name="help_outline" class="q-mr-sm" />
                Instructions
              </div>
              <q-space />
              <q-toggle
                v-model="branding.show_instructions"
                label="Show"
                dense
              />
            </div>

            <q-input
              v-if="branding.show_instructions"
              v-model="branding.instructions_text"
              label="Instructions Text"
              outlined
              dense
              type="textarea"
              rows="4"
              hint="Use line breaks for numbered list"
            />
          </q-card-section>
        </q-card>

        <!-- Footer -->
        <q-card class="modern-card q-mb-md">
          <q-card-section>
            <div class="row items-center q-mb-md">
              <div class="text-subtitle1 text-weight-bold">
                <q-icon name="copyright" class="q-mr-sm" />
                Footer
              </div>
              <q-space />
              <q-toggle
                v-model="branding.show_footer"
                label="Show"
                dense
              />
            </div>

            <q-input
              v-if="branding.show_footer"
              v-model="branding.footer_text"
              label="Footer Text"
              outlined
              dense
            />
          </q-card-section>
        </q-card>

        <!-- Contact Info -->
        <q-card class="modern-card q-mb-md">
          <q-card-section>
            <div class="row items-center q-mb-md">
              <div class="text-subtitle1 text-weight-bold">
                <q-icon name="contact_phone" class="q-mr-sm" />
                Contact Information
              </div>
              <q-space />
              <q-toggle
                v-model="branding.show_contact"
                label="Show"
                dense
              />
            </div>

            <div v-if="branding.show_contact" class="row q-col-gutter-md">
              <div class="col-12 col-sm-6">
                <q-input
                  v-model="branding.contact_phone"
                  label="Phone Number"
                  outlined
                  dense
                />
              </div>
              <div class="col-12 col-sm-6">
                <q-input
                  v-model="branding.contact_email"
                  label="Email"
                  outlined
                  dense
                  type="email"
                />
              </div>
            </div>
          </q-card-section>
        </q-card>

        <!-- Social Media -->
        <q-card class="modern-card q-mb-md">
          <q-card-section>
            <div class="row items-center q-mb-md">
              <div class="text-subtitle1 text-weight-bold">
                <q-icon name="share" class="q-mr-sm" />
                Social Media Links
              </div>
              <q-space />
              <q-toggle
                v-model="branding.show_social"
                label="Show"
                dense
              />
            </div>

            <div v-if="branding.show_social" class="row q-col-gutter-md">
              <div class="col-12 col-sm-6">
                <q-input
                  v-model="branding.facebook_url"
                  label="Facebook URL"
                  outlined
                  dense
                >
                  <template v-slot:prepend>
                    <q-icon name="fab fa-facebook" color="blue" />
                  </template>
                </q-input>
              </div>
              <div class="col-12 col-sm-6">
                <q-input
                  v-model="branding.instagram_url"
                  label="Instagram URL"
                  outlined
                  dense
                >
                  <template v-slot:prepend>
                    <q-icon name="fab fa-instagram" color="pink" />
                  </template>
                </q-input>
              </div>
            </div>
          </q-card-section>
        </q-card>

        <!-- Custom CSS -->
        <q-card class="modern-card">
          <q-card-section>
            <div class="text-subtitle1 text-weight-bold q-mb-md">
              <q-icon name="code" class="q-mr-sm" />
              Custom CSS (Advanced)
            </div>

            <q-input
              v-model="branding.custom_css"
              label="Custom CSS"
              outlined
              dense
              type="textarea"
              rows="5"
              hint="Add custom CSS styles for advanced customization"
              class="custom-css-input"
            />
          </q-card-section>
        </q-card>
      </div>

      <!-- Right Column - Preview -->
      <div class="col-12 col-md-5">
        <q-card class="modern-card sticky-preview">
          <q-card-section class="q-pb-sm">
            <div class="text-subtitle1 text-weight-bold">
              <q-icon name="visibility" class="q-mr-sm" />
              Live Preview
            </div>
          </q-card-section>

          <q-card-section class="q-pt-none">
            <div
              class="portal-preview"
              :style="previewStyle"
            >
              <!-- Background overlay -->
              <div
                v-if="branding.background_image_url && branding.background_overlay"
                class="preview-overlay"
                :style="{ opacity: branding.background_overlay_opacity }"
              ></div>

              <div class="preview-content">
                <!-- Logo -->
                <div class="preview-logo">
                  <img
                    v-if="branding.logo_url"
                    :src="branding.logo_url"
                    :style="{ width: branding.logo_width + 'px' }"
                  />
                  <q-icon v-else name="wifi" size="64px" :style="{ color: branding.primary_color }" />
                </div>

                <!-- Business Name -->
                <h3 class="preview-title" :style="{ color: branding.text_color }">
                  {{ branding.business_name || 'Business Name' }}
                </h3>

                <!-- Tagline -->
                <p class="preview-tagline" :style="{ color: branding.secondary_color }">
                  {{ branding.tagline || 'Your tagline here' }}
                </p>

                <!-- Welcome -->
                <div class="preview-welcome">
                  <h4 :style="{ color: branding.primary_color }">
                    {{ branding.welcome_title || 'Welcome!' }}
                  </h4>
                  <p :style="{ color: branding.text_color }">
                    {{ branding.welcome_message || 'Welcome message here' }}
                  </p>
                </div>

                <!-- Instructions -->
                <div v-if="branding.show_instructions" class="preview-instructions">
                  <pre :style="{ color: branding.text_color }">{{ branding.instructions_text }}</pre>
                </div>

                <!-- Rate Plan Buttons -->
                <div class="preview-buttons">
                  <div
                    class="preview-btn"
                    :style="{ backgroundColor: branding.primary_color }"
                  >
                    5 Pesos - 30 mins
                  </div>
                  <div
                    class="preview-btn"
                    :style="{ backgroundColor: branding.accent_color }"
                  >
                    10 Pesos - 1 hour
                  </div>
                </div>

                <!-- Footer -->
                <div v-if="branding.show_footer" class="preview-footer">
                  <span :style="{ color: branding.secondary_color }">
                    {{ branding.footer_text || 'Powered by Piso WiFi' }}
                  </span>
                </div>
              </div>
            </div>
          </q-card-section>
        </q-card>
      </div>
    </div>

    <!-- Loading Overlay -->
    <q-inner-loading :showing="loading">
      <q-spinner-gears size="50px" color="primary" />
    </q-inner-loading>
  </q-page>
</template>

<script>
import { ref, computed, onMounted } from 'vue'
import { useQuasar } from 'quasar'
import { api } from 'src/boot/axios'

export default {
  name: 'BrandingPage',

  setup() {
    const $q = useQuasar()
    const loading = ref(true)
    const saving = ref(false)

    const branding = ref({
      business_name: 'PesoWiFi Box',
      tagline: 'Fast & Affordable Internet',
      logo_url: null,
      logo_width: 150,
      favicon_url: null,
      background_image_url: null,
      background_overlay: true,
      background_overlay_opacity: 0.5,
      primary_color: '#1976D2',
      secondary_color: '#424242',
      accent_color: '#FF5722',
      background_color: '#F5F5F5',
      text_color: '#212121',
      welcome_title: 'Welcome!',
      welcome_message: 'Insert coin or enter voucher code to connect to the internet.',
      show_instructions: true,
      instructions_text: '1. Insert coin into the slot\n2. Wait for confirmation\n3. Enjoy your internet access!',
      footer_text: 'Powered by PesoWiFi Box | Developed by I-Charj Corporation',
      show_footer: true,
      contact_phone: '',
      contact_email: '',
      show_contact: false,
      facebook_url: '',
      instagram_url: '',
      show_social: false,
      custom_css: ''
    })

    const previewStyle = computed(() => {
      const style = {
        backgroundColor: branding.value.background_color
      }
      if (branding.value.background_image_url) {
        style.backgroundImage = `url(${branding.value.background_image_url})`
        style.backgroundSize = 'cover'
        style.backgroundPosition = 'center'
      }
      return style
    })

    const fetchBranding = async () => {
      loading.value = true
      try {
        const response = await api.get('/api/dashboard/branding/')
        Object.assign(branding.value, response.data)
      } catch (error) {
        console.error('Error fetching branding:', error)
        $q.notify({
          type: 'negative',
          message: 'Failed to load branding settings',
          icon: 'error'
        })
      } finally {
        loading.value = false
      }
    }

    const saveBranding = async () => {
      saving.value = true
      try {
        await api.patch('/api/dashboard/branding/', branding.value)
        $q.notify({
          type: 'positive',
          message: 'Branding settings saved successfully',
          icon: 'check_circle'
        })
      } catch (error) {
        console.error('Error saving branding:', error)
        $q.notify({
          type: 'negative',
          message: 'Failed to save branding settings',
          icon: 'error'
        })
      } finally {
        saving.value = false
      }
    }

    const triggerFileInput = (type) => {
      if (type === 'logo') {
        document.querySelector('input[ref="logoInput"]')?.click()
      } else if (type === 'background') {
        document.querySelector('input[ref="backgroundInput"]')?.click()
      }
    }

    const handleFileUpload = async (event, type) => {
      const file = event.target.files[0]
      if (!file) return

      // Validate file size (max 5MB)
      if (file.size > 5 * 1024 * 1024) {
        $q.notify({
          type: 'negative',
          message: 'File too large. Maximum size is 5MB',
          icon: 'error'
        })
        return
      }

      const formData = new FormData()
      formData.append('file', file)

      try {
        $q.loading.show({ message: 'Uploading...' })
        const response = await api.post(`/api/dashboard/branding/upload/${type}/`, formData, {
          headers: {
            'Content-Type': 'multipart/form-data'
          }
        })
        Object.assign(branding.value, response.data)
        $q.notify({
          type: 'positive',
          message: `${type.charAt(0).toUpperCase() + type.slice(1)} uploaded successfully`,
          icon: 'check_circle'
        })
      } catch (error) {
        console.error('Error uploading file:', error)
        $q.notify({
          type: 'negative',
          message: error.response?.data?.error || 'Failed to upload file',
          icon: 'error'
        })
      } finally {
        $q.loading.hide()
        event.target.value = ''
      }
    }

    const removeImage = async (type) => {
      try {
        $q.loading.show({ message: 'Removing...' })
        const response = await api.delete(`/api/dashboard/branding/upload/${type}/`)
        Object.assign(branding.value, response.data)
        $q.notify({
          type: 'positive',
          message: `${type.charAt(0).toUpperCase() + type.slice(1)} removed`,
          icon: 'check_circle'
        })
      } catch (error) {
        console.error('Error removing image:', error)
        $q.notify({
          type: 'negative',
          message: 'Failed to remove image',
          icon: 'error'
        })
      } finally {
        $q.loading.hide()
      }
    }

    onMounted(() => {
      fetchBranding()
    })

    return {
      loading,
      saving,
      branding,
      previewStyle,
      saveBranding,
      triggerFileInput,
      handleFileUpload,
      removeImage
    }
  }
}
</script>

<style lang="scss" scoped>
.modern-card {
  border-radius: 12px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.08);
  border: 1px solid rgba(0, 0, 0, 0.05);
}

.sticky-preview {
  position: sticky;
  top: 80px;
}

.upload-box {
  border: 2px dashed #ddd;
  border-radius: 8px;
  padding: 20px;
  text-align: center;
  cursor: pointer;
  min-height: 150px;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: border-color 0.2s;

  &:hover {
    border-color: #1976D2;
  }
}

.upload-placeholder {
  display: flex;
  flex-direction: column;
  align-items: center;
}

.uploaded-image {
  max-width: 100%;
  max-height: 150px;
  object-fit: contain;
}

.color-picker-wrapper {
  display: flex;
  flex-direction: column;
}

.color-preview {
  width: 100%;
  height: 40px;
  border-radius: 8px;
  cursor: pointer;
  border: 1px solid #ddd;
}

.color-input {
  position: absolute;
  opacity: 0;
  pointer-events: none;
}

.custom-css-input :deep(textarea) {
  font-family: monospace;
  font-size: 12px;
}

// Portal Preview Styles
.portal-preview {
  border-radius: 8px;
  min-height: 500px;
  position: relative;
  overflow: hidden;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 20px;
}

.preview-overlay {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: #000;
  pointer-events: none;
}

.preview-content {
  position: relative;
  z-index: 1;
  text-align: center;
  width: 100%;
}

.preview-logo {
  margin-bottom: 16px;

  img {
    max-height: 80px;
    object-fit: contain;
  }
}

.preview-title {
  margin: 0 0 8px;
  font-size: 24px;
  font-weight: bold;
}

.preview-tagline {
  margin: 0 0 24px;
  font-size: 14px;
}

.preview-welcome {
  margin-bottom: 20px;

  h4 {
    margin: 0 0 8px;
    font-size: 18px;
    font-weight: 600;
  }

  p {
    margin: 0;
    font-size: 13px;
  }
}

.preview-instructions {
  background: rgba(255, 255, 255, 0.9);
  border-radius: 8px;
  padding: 12px;
  margin-bottom: 20px;

  pre {
    margin: 0;
    font-size: 12px;
    white-space: pre-wrap;
    font-family: inherit;
  }
}

.preview-buttons {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin-bottom: 20px;
}

.preview-btn {
  padding: 12px 24px;
  border-radius: 8px;
  color: white;
  font-weight: 600;
  font-size: 14px;
}

.preview-footer {
  margin-top: auto;
  font-size: 12px;
}
</style>
