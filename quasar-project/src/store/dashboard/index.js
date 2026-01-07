import { api } from 'boot/axios'

const state = {
  summary: null,
  sessions: [],
  activeSessions: [],
  vouchers: [],
  ratePlans: [],
  clients: [],
  transactions: [],
  config: null,
  analytics: [],
  loading: false,
  error: null
}

const getters = {
  summary: state => state.summary,
  sessions: state => state.sessions,
  activeSessions: state => state.activeSessions,
  vouchers: state => state.vouchers,
  ratePlans: state => state.ratePlans,
  clients: state => state.clients,
  transactions: state => state.transactions,
  config: state => state.config,
  analytics: state => state.analytics,
  loading: state => state.loading,
  error: state => state.error
}

const mutations = {
  SET_SUMMARY(state, data) {
    state.summary = data
  },
  SET_SESSIONS(state, data) {
    state.sessions = data
  },
  SET_ACTIVE_SESSIONS(state, data) {
    state.activeSessions = data
  },
  SET_VOUCHERS(state, data) {
    state.vouchers = data
  },
  SET_RATE_PLANS(state, data) {
    state.ratePlans = data
  },
  SET_CLIENTS(state, data) {
    state.clients = data
  },
  SET_TRANSACTIONS(state, data) {
    state.transactions = data
  },
  SET_CONFIG(state, data) {
    state.config = data
  },
  SET_ANALYTICS(state, data) {
    state.analytics = data
  },
  SET_LOADING(state, loading) {
    state.loading = loading
  },
  SET_ERROR(state, error) {
    state.error = error
  }
}

const actions = {
  async fetchSummary({ commit, rootGetters }) {
    commit('SET_LOADING', true)
    try {
      const token = rootGetters['auth/token']
      const response = await api.get('/api/dashboard/summary/', {
        headers: { Authorization: `Bearer ${token}` }
      })
      commit('SET_SUMMARY', response.data)
      commit('SET_ERROR', null)
    } catch (error) {
      commit('SET_ERROR', error.response?.data?.detail || 'Failed to fetch summary')
    } finally {
      commit('SET_LOADING', false)
    }
  },

  async fetchSessions({ commit, rootGetters }, params = {}) {
    commit('SET_LOADING', true)
    try {
      const token = rootGetters['auth/token']
      const response = await api.get('/api/dashboard/sessions/', {
        headers: { Authorization: `Bearer ${token}` },
        params
      })
      commit('SET_SESSIONS', response.data.results || response.data)
    } catch (error) {
      commit('SET_ERROR', error.response?.data?.detail || 'Failed to fetch sessions')
    } finally {
      commit('SET_LOADING', false)
    }
  },

  async fetchActiveSessions({ commit, rootGetters }) {
    try {
      const token = rootGetters['auth/token']
      const response = await api.get('/api/dashboard/sessions/active/', {
        headers: { Authorization: `Bearer ${token}` }
      })
      commit('SET_ACTIVE_SESSIONS', response.data)
    } catch (error) {
      console.error('Failed to fetch active sessions:', error)
    }
  },

  async terminateSession({ dispatch, rootGetters }, sessionId) {
    const token = rootGetters['auth/token']
    await api.post(`/api/dashboard/sessions/${sessionId}/terminate/`, {}, {
      headers: { Authorization: `Bearer ${token}` }
    })
    dispatch('fetchSessions')
    dispatch('fetchActiveSessions')
  },

  async addTimeToSession({ dispatch, rootGetters }, { sessionId, minutes }) {
    const token = rootGetters['auth/token']
    await api.post(`/api/dashboard/sessions/${sessionId}/add_time/`, { minutes }, {
      headers: { Authorization: `Bearer ${token}` }
    })
    dispatch('fetchSessions')
  },

  async fetchVouchers({ commit, rootGetters }, params = {}) {
    commit('SET_LOADING', true)
    try {
      const token = rootGetters['auth/token']
      const response = await api.get('/api/dashboard/vouchers/', {
        headers: { Authorization: `Bearer ${token}` },
        params
      })
      commit('SET_VOUCHERS', response.data.results || response.data)
    } catch (error) {
      commit('SET_ERROR', error.response?.data?.detail || 'Failed to fetch vouchers')
    } finally {
      commit('SET_LOADING', false)
    }
  },

  async generateVouchers({ dispatch, rootGetters }, data) {
    const token = rootGetters['auth/token']
    const response = await api.post('/api/dashboard/vouchers/generate/', data, {
      headers: { Authorization: `Bearer ${token}` }
    })
    dispatch('fetchVouchers')
    return response.data
  },

  async fetchRatePlans({ commit, rootGetters }) {
    try {
      const token = rootGetters['auth/token']
      const response = await api.get('/api/dashboard/rate-plans/', {
        headers: { Authorization: `Bearer ${token}` }
      })
      commit('SET_RATE_PLANS', response.data.results || response.data)
    } catch (error) {
      console.error('Failed to fetch rate plans:', error)
    }
  },

  async createRatePlan({ dispatch, rootGetters }, data) {
    const token = rootGetters['auth/token']
    await api.post('/api/dashboard/rate-plans/', data, {
      headers: { Authorization: `Bearer ${token}` }
    })
    dispatch('fetchRatePlans')
  },

  async updateRatePlan({ dispatch, rootGetters }, { id, data }) {
    const token = rootGetters['auth/token']
    await api.patch(`/api/dashboard/rate-plans/${id}/`, data, {
      headers: { Authorization: `Bearer ${token}` }
    })
    dispatch('fetchRatePlans')
  },

  async deleteRatePlan({ dispatch, rootGetters }, id) {
    const token = rootGetters['auth/token']
    await api.delete(`/api/dashboard/rate-plans/${id}/`, {
      headers: { Authorization: `Bearer ${token}` }
    })
    dispatch('fetchRatePlans')
  },

  async fetchClients({ commit, rootGetters }) {
    try {
      const token = rootGetters['auth/token']
      const response = await api.get('/api/dashboard/clients/', {
        headers: { Authorization: `Bearer ${token}` }
      })
      commit('SET_CLIENTS', response.data.results || response.data)
    } catch (error) {
      console.error('Failed to fetch clients:', error)
    }
  },

  async syncClients({ dispatch, rootGetters }) {
    const token = rootGetters['auth/token']
    await api.post('/api/dashboard/clients/sync/', {}, {
      headers: { Authorization: `Bearer ${token}` }
    })
    dispatch('fetchClients')
  },

  async authorizeClient({ dispatch, rootGetters }, clientId) {
    const token = rootGetters['auth/token']
    await api.post(`/api/dashboard/clients/${clientId}/authorize/`, {}, {
      headers: { Authorization: `Bearer ${token}` }
    })
    dispatch('fetchClients')
  },

  async deauthorizeClient({ dispatch, rootGetters }, clientId) {
    const token = rootGetters['auth/token']
    await api.post(`/api/dashboard/clients/${clientId}/deauthorize/`, {}, {
      headers: { Authorization: `Bearer ${token}` }
    })
    dispatch('fetchClients')
  },

  async fetchTransactions({ commit, rootGetters }, params = {}) {
    commit('SET_LOADING', true)
    try {
      const token = rootGetters['auth/token']
      const response = await api.get('/api/dashboard/transactions/', {
        headers: { Authorization: `Bearer ${token}` },
        params
      })
      commit('SET_TRANSACTIONS', response.data.results || response.data)
    } catch (error) {
      commit('SET_ERROR', error.response?.data?.detail || 'Failed to fetch transactions')
    } finally {
      commit('SET_LOADING', false)
    }
  },

  async fetchConfig({ commit, rootGetters }) {
    try {
      const token = rootGetters['auth/token']
      const response = await api.get('/api/dashboard/config/', {
        headers: { Authorization: `Bearer ${token}` }
      })
      commit('SET_CONFIG', response.data)
    } catch (error) {
      console.error('Failed to fetch config:', error)
    }
  },

  async updateConfig({ dispatch, rootGetters }, data) {
    const token = rootGetters['auth/token']
    await api.patch('/api/dashboard/config/1/', data, {
      headers: { Authorization: `Bearer ${token}` }
    })
    dispatch('fetchConfig')
  },

  async applyWifiSettings({ rootGetters }) {
    const token = rootGetters['auth/token']
    return await api.post('/api/dashboard/config/apply_wifi_settings/', {}, {
      headers: { Authorization: `Bearer ${token}` }
    })
  },

  async runSpeedtest({ dispatch, rootGetters }) {
    const token = rootGetters['auth/token']
    const response = await api.post('/api/dashboard/config/run_speedtest/', {}, {
      headers: { Authorization: `Bearer ${token}` },
      timeout: 130000 // 130 seconds timeout for speedtest
    })
    dispatch('fetchConfig')
    return response.data
  },

  async fetchSpeedtestStatus({ rootGetters }) {
    const token = rootGetters['auth/token']
    const response = await api.get('/api/dashboard/config/speedtest_status/', {
      headers: { Authorization: `Bearer ${token}` }
    })
    return response.data
  },

  async fetchAnalytics({ commit, rootGetters }, params = {}) {
    commit('SET_LOADING', true)
    try {
      const token = rootGetters['auth/token']
      const response = await api.get('/api/dashboard/analytics/', {
        headers: { Authorization: `Bearer ${token}` },
        params
      })
      commit('SET_ANALYTICS', response.data)
    } catch (error) {
      commit('SET_ERROR', error.response?.data?.detail || 'Failed to fetch analytics')
    } finally {
      commit('SET_LOADING', false)
    }
  }
}

export default {
  namespaced: true,
  state,
  getters,
  mutations,
  actions
}
