import AsyncStorage from "@react-native-async-storage/async-storage";

const DEFAULT_FLUSH_INTERVAL_MS = 5000;
const DEFAULT_MAX_QUEUE_SIZE = 500;
const DEFAULT_STORAGE_KEY = "telematics.telemetry.queue";
const DEFAULT_BACKOFF_BASE_MS = 2000;
const DEFAULT_BACKOFF_MAX_MS = 60000;

class TelemetryQueue {
  constructor({
    sendBatch,
    flushIntervalMs = DEFAULT_FLUSH_INTERVAL_MS,
    maxQueueSize = DEFAULT_MAX_QUEUE_SIZE,
    storageKey = DEFAULT_STORAGE_KEY,
    backoffBaseMs = DEFAULT_BACKOFF_BASE_MS,
    backoffMaxMs = DEFAULT_BACKOFF_MAX_MS,
    onDrop,
    onQueueUpdate,
  } = {}) {
    this.sendBatch = sendBatch;
    this.flushIntervalMs = flushIntervalMs;
    this.maxQueueSize = maxQueueSize;
    this.storageKey = storageKey;
    this.backoffBaseMs = backoffBaseMs;
    this.backoffMaxMs = backoffMaxMs;
    this.onDrop = onDrop;
    this.onQueueUpdate = onQueueUpdate;
    this.queue = [];
    this.flushTimer = null;
    this.isFlushing = false;
    this.isOffline = false;
    this.isRunning = false;
    this.currentBackoffMs = backoffBaseMs;
    this.readyPromise = this.loadQueue();
  }

  setOnQueueUpdate(callback) {
    this.onQueueUpdate = callback;
  }

  getQueueSize() {
    return this.queue.length;
  }

  async ensureReady() {
    if (this.readyPromise) {
      await this.readyPromise;
      this.readyPromise = null;
    }
  }

  notifyQueueUpdate() {
    this.onQueueUpdate?.({
      queueSize: this.queue.length,
      isOffline: this.isOffline,
    });
  }

  async loadQueue() {
    try {
      const stored = await AsyncStorage.getItem(this.storageKey);
      if (stored) {
        const parsed = JSON.parse(stored);
        if (Array.isArray(parsed)) {
          this.queue = parsed;
        }
      }
    } catch (error) {
      this.queue = [];
    } finally {
      this.notifyQueueUpdate();
    }
  }

  async persistQueue() {
    try {
      await AsyncStorage.setItem(this.storageKey, JSON.stringify(this.queue));
    } catch (error) {
      return;
    }
  }

  scheduleFlush(delayMs) {
    if (!this.isRunning) {
      return;
    }
    if (this.flushTimer) {
      clearTimeout(this.flushTimer);
    }
    this.flushTimer = setTimeout(() => {
      this.flush();
    }, delayMs);
  }

  start() {
    if (this.isRunning) {
      return;
    }
    this.isRunning = true;
    this.scheduleFlush(0);
  }

  stop() {
    this.isRunning = false;
    if (this.flushTimer) {
      clearTimeout(this.flushTimer);
      this.flushTimer = null;
    }
  }

  resetBackoff() {
    this.currentBackoffMs = this.backoffBaseMs;
  }

  increaseBackoff() {
    this.currentBackoffMs = Math.min(this.currentBackoffMs * 2, this.backoffMaxMs);
  }

  setOfflineState(nextOffline) {
    if (this.isOffline !== nextOffline) {
      this.isOffline = nextOffline;
      this.notifyQueueUpdate();
    }
  }

  async sendOrQueue(payload) {
    await this.ensureReady();
    if (!this.sendBatch) {
      throw new Error("TelemetryQueue missing sendBatch handler.");
    }

    try {
      const response = await this.sendBatch(payload);
      this.setOfflineState(false);
      this.resetBackoff();
      await this.flush();
      return response;
    } catch (error) {
      if (this.isRetryableError(error)) {
        this.setOfflineState(true);
        await this.enqueue(payload);
        this.increaseBackoff();
        this.scheduleFlush(this.currentBackoffMs);
        return { queued: true };
      }
      throw error;
    }
  }

  async enqueue(payload) {
    await this.ensureReady();
    if (this.queue.length >= this.maxQueueSize) {
      const dropped = this.queue.shift();
      this.onDrop?.(dropped);
    }

    this.queue.push({
      id: `${Date.now()}-${Math.random().toString(36).slice(2, 10)}`,
      createdAt: new Date().toISOString(),
      payload,
    });
    await this.persistQueue();
    this.notifyQueueUpdate();
  }

  async flush() {
    await this.ensureReady();
    if (!this.isRunning) {
      return;
    }

    if (this.isFlushing || !this.sendBatch) {
      this.scheduleFlush(this.flushIntervalMs);
      return;
    }

    if (!this.queue.length) {
      this.setOfflineState(false);
      this.resetBackoff();
      this.scheduleFlush(this.flushIntervalMs);
      return;
    }

    this.isFlushing = true;
    let retryableFailure = false;

    try {
      while (this.queue.length) {
        const item = this.queue[0];
        try {
          await this.sendBatch(item.payload);
          this.queue.shift();
          await this.persistQueue();
          this.resetBackoff();
        } catch (error) {
          if (this.isRetryableError(error)) {
            retryableFailure = true;
            this.setOfflineState(true);
            this.increaseBackoff();
            break;
          }
          this.queue.shift();
          await this.persistQueue();
          this.onDrop?.(item, error);
        }
      }

      if (!this.queue.length) {
        this.setOfflineState(false);
        this.resetBackoff();
      }
    } finally {
      this.isFlushing = false;
      this.notifyQueueUpdate();
      if (this.queue.length) {
        const delay = retryableFailure ? this.currentBackoffMs : this.flushIntervalMs;
        this.scheduleFlush(delay);
      } else {
        this.scheduleFlush(this.flushIntervalMs);
      }
    }
  }

  isRetryableError(error) {
    if (!error) {
      return false;
    }
    if (error?.message === "Network Error") {
      return true;
    }
    if (error?.code === "ECONNABORTED") {
      return true;
    }
    if (!error?.response) {
      return true;
    }
    return error.response.status >= 500;
  }
}

export default TelemetryQueue;
