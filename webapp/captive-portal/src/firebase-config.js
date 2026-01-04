/**
 * Firebase config - DISABLED for captive portal
 * Captive portal must work 100% offline without internet access
 * Users don't have internet until they pay, so Firebase won't work
 *
 * This file exists for legacy compatibility but doesn't initialize Firebase
 */

// Dummy exports to prevent import errors
export const app = null;
export const database = null;
export const functions = null;
