import i18n from 'i18next';
import { initReactI18next } from 'react-i18next';
import LanguageDetector from 'i18next-browser-languagedetector';

// Import translations
import en from './locales/en.json';
import tl from './locales/tl.json';
import ceb from './locales/ceb.json';
import ilo from './locales/ilo.json';

i18n
  .use(LanguageDetector) // Detect browser language
  .use(initReactI18next) // Pass i18n to react-i18next
  .init({
    resources: {
      en: { translation: en },
      tl: { translation: tl },
      ceb: { translation: ceb },
      ilo: { translation: ilo },
    },
    fallbackLng: 'en',
    supportedLngs: ['en', 'tl', 'ceb', 'ilo'],
    interpolation: {
      escapeValue: false, // React already escapes
    },
    detection: {
      order: ['localStorage', 'navigator'],
      caches: ['localStorage'],
      lookupLocalStorage: 'i18nextLng',
    },
  });

export default i18n;
