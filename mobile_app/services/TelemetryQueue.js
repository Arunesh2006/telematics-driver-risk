const DEFAULT_FLUSH_INTERVAL_MS = 5000;
const DEFAULT_MAX_QUEUE_SIZE = 500;

class TelemetryQueue {
  constructor({
    sendBatch,
    flushIntervalMs = DEFAULT_FLUSH_INTERVAL_MS,
    maxQueueSize = DEFAULT_MAX_QUEUE_SIZE,
    onDrop,
    onQueueUpdate,
  } = {}) {
    this.sendBatch = sendBatch;
    this.flushIntervalMs = flushIntervalMs;
    this.maxQueueSize = maxQueueSize;
    this.onDrop = onDrop;
    this.onQueueUpdate = onQueueUpdate;
    this.queue = [];
    this.flushTimer = null;
    this.isFlushing = false;
    this.isOffline = false;
  }

  setOnQueueUpdate(callback) {
    this.onQueueUpdate = callback;
  }

  getQueueSize() {
    return this.queue.length;
  }

  notifyQueueUpdate() {
    this.onQueueUpdate?.({
      queueSize: this.queue.length,
      isOffline: this.isOffline,
    });
  }

  start() {
    if (this.flushTimer) {
      return;
    }
    this.flushTimer = setInterval(() => {
      this.flush();
    }, this.flushIntervalMs);
  }

  stop() {
    if (this.flushTimer) {
      clearInterval(this.flushTimer);
      this.flushTimer = null;
    }
  }

  async sendOrQueue(payload) {
    if (!this.sendBatch) {
      throw new Error("TelemetryQueue missing sendBatch handler.");
    }

    try {
      const response = await this.sendBatch(payload);
      this.isOffline = false;
      await this.flush();
      this.notifyQueueUpdate();
      return response;
    } catch (error) {
      if (this.isNetworkError(error)) {
        this.isOffline = true;
        this.enqueue(payload);
        return { queued: true };
      }
      throw error;
    }
  }

  enqueue(payload) {
    if (this.queue.length >= this.maxQueueSize) {
      const dropped = this.queue.shift();
      this.onDrop?.(dropped);
    }

    this.queue.push({
      id: `${Date.now()}-${Math.random().toString(36).slice(2, 10)}`,
      createdAt: new Date().toISOString(),
      payload,
    });
    this.notifyQueueUpdate();
  }

  async flush() {
    if (this.isFlushing || !this.queue.length || !this.sendBatch) {
      return;
    }

    this.isFlushing = true;
    try {
      while (this.queue.length) {
        const item = this.queue[0];
        try {
          await this.sendBatch(item.payload);
          this.queue.shift();
        } catch (error) {
          if (this.isNetworkError(error)) {
            this.isOffline = true;
            break;
          }
          this.queue.shift();
          this.onDrop?.(item, error);
        }
      }

      if (!this.queue.length) {
        this.isOffline = false;
      }
    } finally {
      this.isFlushing = false;
      this.notifyQueueUpdate();
    }
  }

  isNetworkError(error) {
    if (!error) {
      return false;
    }
    if (error?.message === "Network Error") {
      return true;
    }
    if (error?.code === "ECONNABORTED") {
      return true;
    }
    return !error?.response;
  }
}

export default TelemetryQueue;
