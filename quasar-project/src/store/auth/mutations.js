import {Cookies} from "quasar";
import {api} from "boot/axios";
import {getShipType} from "src/store/auth/actions";

export const setToken = (state, token) =>{
  state.token = token
  state.isAuthenticated = true
  window.localStorage.setItem('token', true)
}

export const removeToken = (state, token) =>{
  state.token = ''
  state.isAuthenticated = false
  window.localStorage.removeItem('token')
  window.sessionStorage.clear()
  api.defaults.headers.common.Authorization = ``;
  Cookies.remove('refresh_token')
}

// export const removeToken = () => {
//   Cookies.remove('refresh_token')
//   LocalStorage.remove('token')
//   window.location.href = '/'
// }

export const setMe = (state, user) =>{
  state.user = user
}

export const setID = (state, id) =>{
  state.userID = id
  window.sessionStorage.setItem('id',id)
}
