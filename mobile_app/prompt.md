# TASK: PERMANENT FIX FOR 'createClient' CRASH (ISOLATION MOCK)
The previous attempt failed because the 'react-native-ble-plx' import itself triggers the crash in Expo Go.

1. **Create a new file:** `mobile_app/services/BluetoothLogic.js`. 
2. **Move all code** that uses `BleManager` from `OBDService.js` into this new file.
3. **Modify `mobile_app/services/OBDService.js`:**
   - Remove the `import { BleManager } from "react-native-ble-plx";` line entirely.
   - Add a check: `const isExpoGo = Constants.appOwnership === 'expo';` (Import Constants from 'expo-constants').
   - In the constructor, if `isExpoGo` is true, set `this.mode = 'mock'`.
   - If `mode === 'mock'`, bypass all Bluetooth logic and return synthetic telemetry data: `{ rpm: 2500, speedKph: 60, throttlePct: 20 }`.
4. **Safety Check:** Ensure that `OBDService.js` does not have any direct or indirect imports of `react-native-ble-plx`.
