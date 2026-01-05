import { Notify } from 'quasar'
import { api, BackendURL } from "boot/axios";
import _ from 'lodash'


const onNotify = function (type, message, isIcon, position) {
  Notify.create({
    type,
    message,
    position,
    icon: isIcon ? 'check_circle' : 'error',
    progress: true,
    timeout: 1000
  })
}

const checkErrors = function (errors, key, boolean = false) {
  const error = errors[key]
  if (error) {
    if (error[0] === undefined) {
      return error[key]
    }
    return error[0]
  }
  return boolean ? false : ''
}


// "async" is optional;
// more info on params: https://v2.quasar.dev/quasar-cli/boot-files
export default async ({ app, router, store }) => {
  app.config.globalProperties.$onNotify = onNotify
  app.config.globalProperties.$server = BackendURL
  app.config.globalProperties.$_ = _
  app.config.globalProperties.$checkErrors = checkErrors

  app.mixin({
    computed: {
      getMe() {
        return store.getters['auth/getMe']
      },
    }
  })
}
