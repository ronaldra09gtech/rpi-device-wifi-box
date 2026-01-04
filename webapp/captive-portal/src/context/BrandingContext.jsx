import { createContext, useContext, useState, useEffect } from 'react';
import { getBranding } from '../services/branding';

const BrandingContext = createContext();

export const useBranding = () => {
  const context = useContext(BrandingContext);
  if (!context) {
    throw new Error('useBranding must be used within BrandingProvider');
  }
  return context;
};

export const BrandingProvider = ({ children }) => {
  const [branding, setBranding] = useState({
    businessName: 'Piso WiFi',
    tagline: 'Fast and Affordable Internet Access',
    primaryColor: '#667eea',
    secondaryColor: '#48bb78',
    logoUrl: '',
    contactEmail: '',
    contactPhone: '',
    footerText: '© 2025 Piso WiFi. All rights reserved.'
  });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [isInitialized, setIsInitialized] = useState(false);

  useEffect(() => {
    loadBranding();
  }, []);

  const loadBranding = async () => {
    try {
      setLoading(true);
      setError(null);
      const brandingData = await getBranding();
      setBranding(brandingData);
      setIsInitialized(true);
    } catch (err) {
      console.error('Failed to load branding:', err);
      setError(err.message);
      // Keep default branding on error
      setIsInitialized(true); // Still mark as initialized to show UI
    } finally {
      setLoading(false);
    }
  };

  const value = {
    branding,
    loading,
    error,
    isInitialized,
    refreshBranding: loadBranding
  };

  // Show loading screen while branding is being fetched
  if (!isInitialized) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-blue-50 to-purple-50">
        <div className="text-center">
          <div className="inline-block">
            <div className="animate-spin rounded-full h-16 w-16 border-b-4 border-blue-600 mb-4"></div>
          </div>
          <h2 className="text-2xl font-bold text-gray-800 mb-2">Loading...</h2>
          <p className="text-gray-600">Preparing your WiFi portal</p>
        </div>
      </div>
    );
  }

  return (
    <BrandingContext.Provider value={value}>
      {children}
    </BrandingContext.Provider>
  );
};
