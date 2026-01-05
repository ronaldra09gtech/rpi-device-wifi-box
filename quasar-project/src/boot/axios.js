import {boot} from 'quasar/wrappers'
import axios from 'axios'
import GAuth from 'vue3-google-oauth2';
import vue3GoogleLogin from 'vue3-google-login'
import gAuth from 'vue3-google-auth';

// Be careful when using SSR for cross-request state pollution
// due to creating a Singleton instance here;
// If any client changes this (global) instance, it might be a
// good idea to move this instance creation inside of the
// "export default () => {}" function below (which runs individually
// for each client)
export let BackendURL
if (process.env.NODE_ENV == 'production') {
  BackendURL = 'https://pitad.ph'
  // BackendURL IP = 'http://95.111.199.101:8000'
  // Test for local Prod
  // BackendURL = 'http://127.0.0.1:8000'
} else {
  BackendURL = 'http://127.0.0.1:8000'
}
const api = axios.create({baseURL: BackendURL})
api.defaults.xsrfCookieName = 'csrftoken'
api.defaults.xsrfHeaderName = 'X-CSRFToken'
api.defaults.withCredentials = true

// You have created a new client application that uses libraries
// for user authentication or authorization that will soon be deprecated.
// New clients must use the new libraries instead; existing clients must also migrate before these libraries are deprecated

export default boot(({app}) => {
  const gAuthOption = {
    clientId: '136056785726-gn72i7vb1on5hqkk24vmg0q383tcfmnc.apps.googleusercontent.com',
  }
  // const $gAuth = gAuth.createGAuth({
  //   clientId: '587303713609-m9mpmgufra1l7m3qfa1dffa58ni1ub40.apps.googleusercontent.com',
  //   scope: 'email',
  //   prompt: 'select_account',
  // });

  // for use inside Vue files (Options API) through this.$axios and this.$api

  app.config.globalProperties.$axios = axios
  // ^ ^ ^ this will allow you to use this.$axios (for Vue Options API form)
  //       so you won't necessarily have to import axios in each vue file

  app.config.globalProperties.$api = api
  // ^ ^ ^ this will allow you to use this.$api (for Vue Options API form)
  //       so you can easily perform requests against your app's API

  // app.config.globalProperties.$gAuth = GAuth
  app.use(vue3GoogleLogin, gAuthOption)
  // app.use(GAuth,gAuthOption)
  // app.use($gAuth)
})


export {api}
