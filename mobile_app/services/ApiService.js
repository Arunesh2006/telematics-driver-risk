import axios from "axios";
import TelemetryQueue from "./TelemetryQueue";

const API_BASE_URL = process.env.EXPO_PUBLIC_API_URL || "http://localhost:8000";
const HEALTH_CHECK_INTERVAL_MS = 10000;

class ApiService {
  constructor() {
    this.client = axios.create({
      baseURL: API_BASE_URL,
      timeout: 10000,
    });

    this.telemetryListeners = new Set();
    this.connectionListeners = new Set();
    this.connectionState = { isOnline: true, lastChecked: null, source: "init" };
    this.healthTimer = null;

    this.telemetryQueue = new TelemetryQueue({
      sendBatch: (payload) => this.safeRequest(() => this.client.post("/api/telematics/batch", payload)),
      onQueueUpdate: (status) => {
        this.telemetryListeners.forEach((listener) => listener(status));
      },
    });
    this.telemetryQueue.start();
    this.startHealthCheck();
  }

  setAuthToken(token) {
    if (token) {
      this.client.defaults.headers.common.Authorization = `Bearer ${token}`;
    } else {
      delete this.client.defaults.headers.common.Authorization;
    }
  }

  updateConnectionStatus(isOnline, source = "health") {
    const nextState = { isOnline, lastChecked: new Date().toISOString(), source };
    const hasChanged = this.connectionState.isOnline !== isOnline;
    this.connectionState = nextState;
    if (hasChanged) {
      this.connectionListeners.forEach((listener) => listener(nextState));
    }
  }

  subscribeConnectionStatus(listener) {
    this.connectionListeners.add(listener);
    listener?.(this.connectionState);
    return () => {
      this.connectionListeners.delete(listener);
    };
  }

  getConnectionStatus() {
    return this.connectionState;
  }

  startHealthCheck() {
    if (this.healthTimer) {
      return;
    }
    this.healthTimer = setInterval(() => {
      this.checkHealth();
    }, HEALTH_CHECK_INTERVAL_MS);
    this.checkHealth();
  }

  stopHealthCheck() {
    if (this.healthTimer) {
      clearInterval(this.healthTimer);
      this.healthTimer = null;
    }
  }

  async checkHealth() {
    try {
      await this.client.get("/health");
      this.updateConnectionStatus(true, "health");
    } catch (error) {
      if (this.isConnectionError(error)) {
        this.updateConnectionStatus(false, "health");
      } else {
        this.updateConnectionStatus(true, "health");
      }
    }
  }

  isConnectionError(error) {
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

  async safeRequest(requestFn) {
    try {
      const response = await requestFn();
      this.updateConnectionStatus(true, "request");
      return response;
    } catch (error) {
      if (this.isConnectionError(error)) {
        this.updateConnectionStatus(false, "request");
      }
      throw error;
    }
  }

  subscribeTelemetryStatus(listener) {
    this.telemetryListeners.add(listener);
    listener?.({
      queueSize: this.telemetryQueue.getQueueSize(),
      isOffline: this.telemetryQueue.isOffline,
    });
    return () => {
      this.telemetryListeners.delete(listener);
    };
  }

  getQueueStatus() {
    return {
      queueSize: this.telemetryQueue.getQueueSize(),
      isOffline: this.telemetryQueue.isOffline,
    };
  }

  async login({ email, password }) {
    const form = new URLSearchParams();
    form.append("username", email);
    form.append("password", password);
    try {
      return await this.safeRequest(() =>
        this.client.post("/api/auth/login", form.toString(), {
          headers: { "Content-Type": "application/x-www-form-urlencoded" },
        })
      );
    } catch (error) {
      throw error;
    }
  }

  async startTrip({
    driverId,
    vehicleId,
    startTime,
    startLatitude,
    startLongitude,
  }) {
    try {
      return await this.safeRequest(() =>
        this.client.post("/api/trips/start", {
          driver_id: driverId,
          vehicle_id: vehicleId,
          start_time: startTime,
          start_lat: startLatitude,
          start_lon: startLongitude,
        })
      );
    } catch (error) {
      throw error;
    }
  }

  async sendTripEnd({ tripId, endTime, endLatitude, endLongitude }) {
    try {
      return await this.safeRequest(() =>
        this.client.post("/api/trips/end", {
          trip_id: tripId,
          end_time: endTime,
          end_lat: endLatitude,
          end_lon: endLongitude,
        })
      );
    } catch (error) {
      throw error;
    }
  }

  async sendTelemetryBatch(tripId, pointsArray) {
    try {
      return await this.telemetryQueue.sendOrQueue({
        trip_id: tripId,
        points: pointsArray,
      });
    } catch (error) {
      throw error;
    }
  }

  async listTrips(driverId) {
    try {
      return await this.safeRequest(() => this.client.get(`/api/trips/${driverId}`));
    } catch (error) {
      throw error;
    }
  }
}

export default new ApiService();
