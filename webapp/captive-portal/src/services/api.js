import { functions } from '../firebase-config';
import { httpsCallable } from 'firebase/functions';

// Rate Plans API
export const getRatePlans = async () => {
  const getRatePlansFunc = httpsCallable(functions, 'getRatePlans');
  const result = await getRatePlansFunc();
  return result.data;
};

// Sessions API
export const createSession = async (deviceMac, ratePlanId, deviceIp = null) => {
  const createSessionFunc = httpsCallable(functions, 'createSession');
  const result = await createSessionFunc({
    device_mac: deviceMac,
    rate_plan_id: ratePlanId,
    device_ip: deviceIp,
  });
  return result.data;
};

export const getSessionStatus = async (sessionId) => {
  const getSessionByIdFunc = httpsCallable(functions, 'getSessionById');
  const result = await getSessionByIdFunc({ sessionId });
  return result.data;
};

export const pauseSession = async (sessionId) => {
  const pauseSessionFunc = httpsCallable(functions, 'pauseSession');
  const result = await pauseSessionFunc({ sessionId });
  return result.data;
};

export const resumeSession = async (sessionId) => {
  const resumeSessionFunc = httpsCallable(functions, 'resumeSession');
  const result = await resumeSessionFunc({ sessionId });
  return result.data;
};

export const terminateSession = async (sessionId) => {
  const terminateSessionFunc = httpsCallable(functions, 'terminateSession');
  const result = await terminateSessionFunc({ sessionId });
  return result.data;
};

// Vouchers API
export const validateVoucher = async (code) => {
  const getVouchersFunc = httpsCallable(functions, 'getVouchers');
  const result = await getVouchersFunc({ code });
  return result.data;
};

export const redeemVoucher = async (code, sessionId) => {
  // Note: You may need to create a redeemVoucher function in Firebase Functions
  // For now, using updateVoucher as a placeholder
  const updateVoucherFunc = httpsCallable(functions, 'updateVoucher');
  const result = await updateVoucherFunc({
    code,
    session_id: sessionId,
    status: 'redeemed'
  });
  return result.data;
};

// Payment/Coin APIs - These might need to be implemented as Firebase Functions
// For now, these are placeholder implementations
export const processSessionPayment = async (sessionId) => {
  console.warn('processSessionPayment not yet implemented for Firebase Functions');
  return { success: false, message: 'Not implemented' };
};

export const insertMockCoin = async (value) => {
  console.warn('insertMockCoin not yet implemented for Firebase Functions');
  return { success: false, message: 'Not implemented' };
};

export const getCoinAcceptorStatus = async () => {
  console.warn('getCoinAcceptorStatus not yet implemented for Firebase Functions');
  return { status: 'unknown' };
};
