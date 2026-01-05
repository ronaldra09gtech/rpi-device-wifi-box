import {delPotentialEnergy, delShipType} from "src/store/auth/mutations";
import {addFactors} from "src/store/auth/actions";

export function getMe (state) {
  return state.user
}

export function getToken (state) {
  return state.token
}
export function isAuthenticated (state) {
  return state.isAuthenticated
}
