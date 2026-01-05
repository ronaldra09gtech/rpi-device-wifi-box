export function getMe (state) {
  return state.user
}

export function getToken (state) {
  return state.token
}

// Alias for dashboard store compatibility
export function token (state) {
  return state.token
}

export function isAuthenticated (state) {
  return state.isAuthenticated
}
