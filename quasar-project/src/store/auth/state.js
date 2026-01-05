import {addFactors} from "src/store/auth/actions";

export default function () {
  return {
    userID: '',
    user: null,
    token: '',
    isAuthenticated: false,
  };
}
