/**
 * Firebase Configuration for RPI Device Admin Dashboard
 */

import { initializeApp } from 'firebase/app';
import { getAuth, signInWithEmailAndPassword, signOut, onAuthStateChanged } from 'firebase/auth';

// Firebase configuration
const firebaseConfig = {
  apiKey: import.meta.env.VITE_FIREBASE_API_KEY || "AIzaSyCvblt9mzm2crUIftdM5G2uLQMTA-7NBJs",
  authDomain: import.meta.env.VITE_FIREBASE_AUTH_DOMAIN || "piso-wifi-vendo.firebaseapp.com",
  databaseURL: import.meta.env.VITE_FIREBASE_DATABASE_URL || "https://piso-wifi-vendo-default-rtdb.firebaseio.com",
  projectId: import.meta.env.VITE_FIREBASE_PROJECT_ID || "piso-wifi-vendo",
  storageBucket: import.meta.env.VITE_FIREBASE_STORAGE_BUCKET || "piso-wifi-vendo.firebasestorage.app",
  messagingSenderId: import.meta.env.VITE_FIREBASE_MESSAGING_SENDER_ID || "817732152350",
  appId: import.meta.env.VITE_FIREBASE_APP_ID || "1:817732152350:web:f71030ca841ca1fe94520f",
  measurementId: import.meta.env.VITE_FIREBASE_MEASUREMENT_ID || "G-D2FSBR7JK3"
};

// Initialize Firebase
const app = initializeApp(firebaseConfig);

// Firebase Authentication
export const auth = getAuth(app);

// Auth helper functions
export const firebaseAuth = {
  login: async (email, password) => {
    try {
      const userCredential = await signInWithEmailAndPassword(auth, email, password);
      return { success: true, user: userCredential.user };
    } catch (error) {
      return { success: false, error: error.message };
    }
  },

  logout: async () => {
    try {
      await signOut(auth);
      return { success: true };
    } catch (error) {
      return { success: false, error: error.message };
    }
  },

  onAuthChange: (callback) => {
    return onAuthStateChanged(auth, callback);
  },

  getCurrentUser: () => {
    return auth.currentUser;
  },

  getIdToken: async () => {
    const user = auth.currentUser;
    if (user) {
      return await user.getIdToken();
    }
    return null;
  }
};

// Stub for cloud functions (not used in RPI admin dashboard)
// Pages use local backend API instead
export const cloudFunctions = {};

export default app;
