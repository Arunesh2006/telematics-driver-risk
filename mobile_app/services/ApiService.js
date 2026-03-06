import axios from "axios";
import TelemetryQueue from "./TelemetryQueue";


const API_BASE_URL = "https://vast-heads-judge.loca.lt";

class ApiService {
  constructor() {
    this.client = axios.create({
      baseURL: API_BASE_URL,
      timeout: 10000,
    });

    this.telemetryListeners = new Set();
    this.telemetryQueue = new TelemetryQueue({
      sendBatch: (payload) => this.client.post("/api/telematics/batch", payload),
      onQueueUpdate: (status) => {
        this.telemetryListeners.forEach((listener) => listener(status));
      },
    });
    this.telemetryQueue.start();
  }

  setAuthToken(token) {
    if (token) {
      this.client.defaults.headers.common.Authorization = `Bearer ${token}`;
    } else {
      delete this.client.defaults.headers.common.Authorization;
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
    return this.client.post("/api/auth/login", form.toString(), {
      headers: { "Content-Type": "application/x-www-form-urlencoded" },
    });
  }

  async startTrip({
    driverId,
    vehicleId,
    startTime,
    startLatitude,
    startLongitude,
  }) {
    return this.client.post("/api/trips/start", {
      driver_id: driverId,
      vehicle_id: vehicleId,
      start_time: startTime,
      start_lat: startLatitude,
      start_lon: startLongitude,
    });
  }

  async sendTripEnd({ tripId, endTime, endLatitude, endLongitude }) {
    return this.client.post("/api/trips/end", {
      trip_id: tripId,
      end_time: endTime,
      end_lat: endLatitude,
      end_lon: endLongitude,
    });
  }

  async sendTelemetryBatch(tripId, pointsArray) {
    return this.telemetryQueue.sendOrQueue({
      trip_id: tripId,
      points: pointsArray,
    });
  }

  async listTrips(driverId) {
    return this.client.get(`/api/trips/${driverId}`);
  }
}

export default new ApiService();
