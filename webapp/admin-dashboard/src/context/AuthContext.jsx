import { createContext, useContext, useState, useEffect } from 'react';
import { firebaseAuth } from '../firebase-config';

const AuthContext = createContext();

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    // Subscribe to Firebase auth state changes
    const unsubscribe = firebaseAuth.onAuthChange(async (firebaseUser) => {
      if (firebaseUser) {
        // User is signed in
        const idToken = await firebaseUser.getIdToken();
        localStorage.setItem('admin_token', idToken);

        setUser({
          uid: firebaseUser.uid,
          email: firebaseUser.email,
          displayName: firebaseUser.displayName,
          emailVerified: firebaseUser.emailVerified,
        });
      } else {
        // User is signed out
        localStorage.removeItem('admin_token');
        setUser(null);
      }
      setLoading(false);
    });

    // Cleanup subscription
    return () => unsubscribe();
  }, []);

  const login = async ({ email, password }) => {
    try {
      setLoading(true);
      const result = await firebaseAuth.login(email, password);

      if (result.success) {
        // The onAuthChange listener will handle setting the user
        return { success: true };
      } else {
        return {
          success: false,
          error: result.error || 'Login failed'
        };
      }
    } catch (error) {
      console.error('Login failed:', error);
      return {
        success: false,
        error: error.message || 'Login failed'
      };
    } finally {
      setLoading(false);
    }
  };

  const logout = async () => {
    try {
      await firebaseAuth.logout();
      localStorage.removeItem('admin_token');
      setUser(null);
    } catch (error) {
      console.error('Logout error:', error);
    }
  };

  const getIdToken = async () => {
    return await firebaseAuth.getIdToken();
  };

  const value = {
    user,
    loading,
    login,
    logout,
    getIdToken,
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
};
