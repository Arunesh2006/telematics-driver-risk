import { Accelerometer } from "expo-sensors";

const HARSH_BRAKE_THRESHOLD = -3.0;
const RAPID_ACCEL_THRESHOLD = 3.0;

class SensorService {
  constructor() {
    this.subscription = null;
    this.harshBrakeCount = 0;
    this.rapidAccelCount = 0;
    this.lastReading = null;
  }

  startAccelerometer(intervalMs = 200) {
    Accelerometer.setUpdateInterval(intervalMs);
    this.subscription = Accelerometer.addListener((data) => {
      this.lastReading = data;
      if (data.y <= HARSH_BRAKE_THRESHOLD) {
        this.harshBrakeCount += 1;
      }
      if (data.y >= RAPID_ACCEL_THRESHOLD) {
        this.rapidAccelCount += 1;
      }
    });
  }

  stopAccelerometer() {
    if (this.subscription) {
      this.subscription.remove();
      this.subscription = null;
    }
  }

  resetCounts() {
    this.harshBrakeCount = 0;
    this.rapidAccelCount = 0;
  }

  getMetrics() {
    return {
      harshBrakeCount: this.harshBrakeCount,
      rapidAccelCount: this.rapidAccelCount,
      lastReading: this.lastReading,
    };
  }
}

export default new SensorService();
