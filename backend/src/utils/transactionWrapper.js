const db = require('../models/database');

/**
 * Transaction Wrapper Utility
 *
 * Provides functions to execute database operations within transactions
 * for ACID compliance. Ensures that multi-step operations either all
 * succeed or all fail (rollback).
 */

/**
 * Execute function within database transaction (synchronous)
 * @param {Function} fn - Function to execute (receives db as parameter)
 * @returns {*} Result of function
 */
function withTransaction(fn) {
  const transaction = db.transaction(() => {
    return fn(db);
  });

  return transaction();
}

/**
 * Async version - wrap async operations
 * Note: better-sqlite3 is synchronous, but this is provided for
 * compatibility with async code that may need transaction support
 */
async function withTransactionAsync(fn) {
  const begin = db.prepare('BEGIN');
  const commit = db.prepare('COMMIT');
  const rollback = db.prepare('ROLLBACK');

  begin.run();

  try {
    const result = await fn(db);
    commit.run();
    return result;
  } catch (error) {
    rollback.run();
    throw error;
  }
}

/**
 * Atomic operation with external system compensation (saga pattern)
 * Wraps DB transaction with external operations and rollback capability
 *
 * @param {Object} options
 * @param {Function} options.dbOperation - Database operation (receives db)
 * @param {Function} options.externalOperation - External operation (receives dbResult)
 * @param {Function} options.compensate - Compensation/rollback function for external operation
 * @param {number} options.maxRetries - Maximum retries for external operation (default: 3)
 * @returns {Object} Result with dbResult, externalResult, and success status
 */
async function withAtomicOperation({ dbOperation, externalOperation, compensate, maxRetries = 3 }) {
  const begin = db.prepare('BEGIN');
  const commit = db.prepare('COMMIT');
  const rollback = db.prepare('ROLLBACK');

  let dbResult = null;
  let externalResult = null;
  let lastError = null;

  begin.run();

  try {
    // Execute database operation
    dbResult = dbOperation(db);

    // Execute external operation with retries
    let attempts = 0;
    let externalSuccess = false;

    while (attempts < maxRetries && !externalSuccess) {
      attempts++;
      try {
        externalResult = await externalOperation(dbResult);
        externalSuccess = true;
      } catch (error) {
        lastError = error;
        console.error(`External operation attempt ${attempts}/${maxRetries} failed:`, error.message);
        if (attempts < maxRetries) {
          // Exponential backoff: 100ms, 200ms, 400ms...
          await new Promise(resolve => setTimeout(resolve, 100 * Math.pow(2, attempts - 1)));
        }
      }
    }

    if (!externalSuccess) {
      // External operation failed after all retries - rollback DB
      rollback.run();
      return {
        success: false,
        dbResult: null,
        externalResult: null,
        error: lastError?.message || 'External operation failed after retries',
        attempts
      };
    }

    // Both succeeded - commit
    commit.run();
    return {
      success: true,
      dbResult,
      externalResult,
      attempts
    };

  } catch (error) {
    // Database operation failed
    rollback.run();

    // If external operation was attempted and succeeded, compensate
    if (externalResult && compensate) {
      try {
        await compensate(externalResult);
        console.log('Compensation executed successfully');
      } catch (compError) {
        console.error('Compensation failed:', compError.message);
      }
    }

    return {
      success: false,
      dbResult: null,
      externalResult: null,
      error: error.message
    };
  }
}

/**
 * Record failed operation for later retry
 * @param {string} operationType - Type of operation
 * @param {Object} operationData - Data needed to retry
 * @param {string} errorMessage - Error that caused failure
 */
function recordFailedOperation(operationType, operationData, errorMessage) {
  try {
    db.prepare(`
      INSERT INTO sync_queue (entity_type, entity_id, action, data, attempts, last_attempt, created_at)
      VALUES (?, ?, ?, ?, 1, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
    `).run(
      operationType,
      operationData.id || 'unknown',
      'retry',
      JSON.stringify({ ...operationData, error: errorMessage }),
    );
    console.log(`Recorded failed operation for retry: ${operationType}`);
  } catch (err) {
    console.error('Failed to record operation for retry:', err.message);
  }
}

module.exports = {
  withTransaction,
  withTransactionAsync,
  withAtomicOperation,
  recordFailedOperation
};
