import { useBranding } from '../context/BrandingContext';

function ExpiredPage({ onReset }) {
  const { branding } = useBranding();

  return (
    <div className="flex items-center justify-center min-h-screen px-4">
      <div className="card max-w-lg w-full text-center">
        {/* Icon */}
        <div className="mb-6">
          <div className="inline-block p-6 bg-red-100 rounded-full">
            <svg
              className="w-20 h-20 text-red-600"
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"
              />
            </svg>
          </div>
        </div>

        {/* Title */}
        <h2 className="text-3xl font-bold text-gray-800 mb-4">
          Session Expired
        </h2>

        {/* Message */}
        <p className="text-gray-600 mb-8 text-lg">
          Your WiFi session has ended. Thank you for using {branding.businessName}!
        </p>

        {/* Stats Box */}
        <div className="bg-gray-50 rounded-lg p-6 mb-8">
          <h3 className="font-semibold text-gray-700 mb-4">Session Summary</h3>
          <div className="space-y-3">
            <div className="flex justify-between items-center">
              <span className="text-gray-600">Status:</span>
              <span className="inline-flex items-center px-3 py-1 rounded-full text-sm font-medium bg-red-100 text-red-800">
                Expired
              </span>
            </div>
            <div className="flex justify-between items-center">
              <span className="text-gray-600">Connection:</span>
              <span className="font-medium text-gray-800">Disconnected</span>
            </div>
          </div>
        </div>

        {/* New Session Button */}
        <button
          onClick={onReset}
          className="w-full py-3 rounded-lg font-semibold text-white transition-opacity hover:opacity-90 mb-4"
          style={{ backgroundColor: branding.primaryColor }}
        >
          Start New Session
        </button>

        {/* Info */}
        <div className="mt-8 pt-6 border-t border-gray-200">
          <h3 className="font-semibold text-gray-700 mb-3 text-sm">
            Want to continue browsing?
          </h3>
          <p className="text-sm text-gray-600 mb-4">
            Purchase a new session to get back online instantly
          </p>

          <div className="flex items-center justify-center text-primary-600">
            <svg className="w-5 h-5 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 10V3L4 14h7v7l9-11h-7z" />
            </svg>
            <span className="text-sm font-medium">Fast • Reliable • Affordable</span>
          </div>
        </div>
      </div>
    </div>
  );
}

export default ExpiredPage;
