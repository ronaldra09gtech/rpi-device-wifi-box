import {api} from 'boot/axios'
import {Cookies, LocalStorage} from "quasar";
import axios from "axios";

export const doLogin = async ({commit, dispatch}, payload) => {
  await api.post('/auth/login/', payload,).then(response => {
    const data = response.data
    // build run
    // const token = data.access
    // commit('setToken', token)
    // api.defaults.headers.common.Authorization = 'Bearer ' + token

    commit('setToken', data.tokens.access)
    api.defaults.headers.common.Authorization = 'Bearer ' + data.tokens.access
    var expireIn = new Date(new Date().getTime() + 7 * 86400000);
    Cookies.set('refresh_token', window.btoa(data.tokens.refresh), {expires: expireIn})
    dispatch('getMe')
  })
}

export const doGLogin = async ({commit, dispatch}, payload) => {
  console.log(payload)
  commit('setToken', payload.data.tokens.access)
  api.defaults.headers.common.Authorization = 'Bearer ' + payload.data.tokens.access
  var expireIn = new Date(new Date().getTime() + 7 * 86400000);
  Cookies.set('refresh_token', window.btoa(payload.data.tokens.refresh), {expires: expireIn})
  dispatch('getMe')
}
export const doRegister = async ({commit, dispatch}, payload) => {
  await api.post('/auth/register/', payload,).then(response => {
    console.log(response.data)
    // const data = response.data
    // console.log(data)
    // if (data.username !== payload.username) {
    //   response.data = {details: data.username}
    // }

    commit('setToken', data.tokens.access)
    api.defaults.headers.common.Authorization = 'Bearer ' + data.tokens.access
    Cookies.set('refresh_token', data.tokens.refresh)
    dispatch('getMe')
  })
}

export const signOut = async ({commit}, isRedirectHomepage = false) => {
  const token = {'refresh': window.atob(Cookies.get('refresh_token'))}
  console.log(token)
  await api.post('/auth/logout/', token).then(response => {
    api.defaults.headers.common.Authorization = ''
    // if (isRedirectHomepage) {
    //   window.location.href = '/'
    // }
    window.location.href = '/'
    commit('removeToken')
  })

}


export const removeToken = () => {
  Cookies.remove('refresh_token')
  LocalStorage.remove('token')
  window.location.href = '/'
}


export const getMe = async ({commit}) => {
  await api.get('/auth/user').then(response => {
    commit('setMe', response.data)
  })
}

export const init = async ({commit, dispatch}) => {
  //Build run
  // const {status, data} = await api.post('/auth/refresh/', token, {}, {
  //     withCredentials: true
  //   });
  // if (data['code'] === 'token_not_valid'){
  //   commit("removeToken")
  //   api.defaults.headers.common.Authorization = ``;
  // } else{
  //   commit('setToken', data.access)
  //   api.defaults.headers.common.Authorization = `Bearer ${data.access}`;
  // }

  const credential = Cookies.get('refresh_token')

  if (credential !== null) {
    const token = {'refresh': window.atob(credential)}
    console.log(token)
    const {status, data} = await api.post('/auth/token-refresh/', token, {}, {
      withCredentials: true
    }).catch(err => {
      commit("removeToken")
      api.defaults.headers.common.Authorization = ``;
    })
    console.log(data)
    console.log(status)
    if (status === 200) {
      commit('setToken', data.access)
      api.defaults.headers.common.Authorization = `Bearer ${data.access}`;
      dispatch('getMe')
    }
  } else {
    commit("removeToken")
    api.defaults.headers.common.Authorization = ``;
  }
}
