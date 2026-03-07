import "react-native-gesture-handler";
import React, { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  ActivityIndicator,
  KeyboardAvoidingView,
  Modal,
  Platform,
  Pressable,
  ScrollView,
  StatusBar,
  StyleSheet,
  Text,
  TextInput,
  View,
} from "react-native";
import { NavigationContainer, DarkTheme } from "@react-navigation/native";
import { createBottomTabNavigator } from "@react-navigation/bottom-tabs";
import { Ionicons } from "@expo/vector-icons";
import * as Location from "expo-location";
import * as SecureStore from "expo-secure-store";
import { jwtDecode } from "jwt-decode";

import ApiService from "./services/ApiService";
import OBDService from "./services/OBDService";
import SensorService from "./services/SensorService";

const Tab = createBottomTabNavigator();

const COLORS = {
  background: "#0b1120",
  surface: "#111827",
  surfaceLight: "#1f2937",
  border: "#1f2a44",
  textPrimary: "#f8fafc",
  textMuted: "#94a3b8",
  accentBlue: "#38bdf8",
  accentGreen: "#22c55e",
  accentOrange: "#fb923c",
  accentRed: "#f87171",
  accentYellow: "#facc15",
};

const TOKEN_KEY = "telematics.jwt";
const DRIVER_KEY = "telematics.driverId";

const formatNumber = (value, fallback = "--") => {
  if (value === null || value === undefined || Number.isNaN(value)) {
    return fallback;
  }
  return value;
};

const formatDistance = (value) => {
  if (value === null || value === undefined || Number.isNaN(value)) {
    return "--";
  }
  return `${value.toFixed(1)} km`;
};

const formatDuration = (value) => {
  if (value === null || value === undefined || Number.isNaN(value)) {
    return "--";
  }
  return `${value.toFixed(1)} min`;
};

// CLEANS UP SHAP VALUES: Converts "9.55000019" to "9.5"
const formatInsightNumbers = (insight) => {
  if (insight === null || insight === undefined) {
    return "";
  }
  const text = String(insight);
  return text.replace(/-?\d*\.?\d+/g, (match) => {
    const value = Number(match);
    if (Number.isNaN(value)) {
      return match;
    }
    return value.toFixed(1);
  });
};

const normalizeInsights = (payload) => {
  const insights = payload?.insights ?? payload?.explanations ?? [];
  return Array.isArray(insights) ? insights : [];
};

// DYNAMIC COLOR CODING FOR RISK LEVELS
const getRiskMeta = (level) => {
  const normalized = String(level || "").toLowerCase();
  if (normalized === "low") {
    return {
      label: "Low Risk",
      color: COLORS.accentGreen,
      background: "rgba(34, 197, 94, 0.15)",
    };
  }
  if (normalized === "medium") {
    return {
      label: "Medium Risk",
      color: COLORS.accentOrange,
      background: "rgba(251, 146, 60, 0.18)",
    };
  }
  if (normalized === "high") {
    return {
      label: "High Risk",
      color: COLORS.accentRed,
      background: "rgba(248, 113, 113, 0.18)",
    };
  }
  return {
    label: level || "Pending",
    color: COLORS.textMuted,
    background: COLORS.surfaceLight,
  };
};

const LoginScreen = ({ onLogin }) => {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const handleLogin = async () => {
    setError("");
    if (!email || !password) {
      setError("Enter both email and password to continue.");
      return;
    }

    setLoading(true);
    try {
      const response = await ApiService.login({ email, password });
      const token = response.data.access_token;
      if (!token) {
        setError("Login succeeded but no token was returned.");
        return;
      }
      const decoded = jwtDecode(token);
      const driverId = Number(decoded?.sub);
      if (!driverId) {
        setError("Unable to resolve driver profile from token.");
        return;
      }
      await onLogin({ token, driverId });
    } catch (err) {
      if (err?.response?.status === 401) {
        setError("Incorrect email or password. Please try again.");
      } else {
        setError("Login failed. Check your network and try again.");
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <KeyboardAvoidingView behavior={Platform.OS === "ios" ? "padding" : "height"} style={styles.authContainer}>
      <StatusBar barStyle="light-content" />
      <View style={styles.authCard}>
        <Text style={styles.authTitle}>Driver Risk Console</Text>
        <Text style={styles.authSubtitle}>Sign in to monitor your trips and risk score.</Text>
        <View style={styles.inputGroup}>
          <Text style={styles.inputLabel}>Email Address</Text>
          <TextInput
            placeholder="you@fleetmail.com"
            placeholderTextColor={COLORS.textMuted}
            autoCapitalize="none"
            keyboardType="email-address"
            value={email}
            onChangeText={setEmail}
            style={styles.input}
          />
        </View>
        <View style={styles.inputGroup}>
          <Text style={styles.inputLabel}>Password</Text>
          <TextInput
            placeholder="••••••••"
            placeholderTextColor={COLORS.textMuted}
            secureTextEntry
            value={password}
            onChangeText={setPassword}
            style={styles.input}
          />
        </View>
        {error ? <Text style={styles.errorText}>{error}</Text> : null}
        <Pressable onPress={handleLogin} style={({ pressed }) => [styles.ctaButton, pressed && styles.ctaButtonPressed]}>
          {loading ? <ActivityIndicator color={COLORS.textPrimary} /> : <Text style={styles.ctaButtonText}>Secure Login</Text>}
        </Pressable>
      </View>
    </KeyboardAvoidingView>
  );
};

const TripScreen = ({ driverId, onTripCompleted, onLogout }) => {
  const [vehicleId, setVehicleId] = useState("1");
  const [tripId, setTripId] = useState(null);
  const [tripActive, setTripActive] = useState(false);
  const [statusNote, setStatusNote] = useState("Ready for your next trip.");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [currentSpeed, setCurrentSpeed] = useState(0);
  const [telemetryStatus, setTelemetryStatus] = useState({ queueSize: 0, isOffline: false });
  const [connectionStatus, setConnectionStatus] = useState(ApiService.getConnectionStatus());
  const [summary, setSummary] = useState(null);
  const [summaryVisible, setSummaryVisible] = useState(false);

  const speedRef = useRef(0);
  const locationRef = useRef(null);
  const locationSubscription = useRef(null);
  const telemetryTimer = useRef(null);

  useEffect(() => {
    const unsubscribe = ApiService.subscribeTelemetryStatus(setTelemetryStatus);
    return () => unsubscribe?.();
  }, []);

  useEffect(() => {
    const unsubscribe = ApiService.subscribeConnectionStatus(setConnectionStatus);
    return () => unsubscribe?.();
  }, []);


  useEffect(() => {
    return () => stopTelemetry();
  }, []);

  const updateSpeed = (speedValue) => {
    const sanitized = Number.isFinite(speedValue) ? speedValue : 0;
    speedRef.current = sanitized;
    setCurrentSpeed(sanitized);
  };

  const stopTelemetry = () => {
    locationSubscription.current?.remove?.();
    locationSubscription.current = null;
    if (telemetryTimer.current) {
      clearInterval(telemetryTimer.current);
      telemetryTimer.current = null;
    }
    OBDService.stopPolling();
    SensorService.stopAccelerometer();
  };

  const startTrip = async () => {
    if (tripActive) return;
    setError("");
    setLoading(true);

    try {
      const permission = await Location.requestForegroundPermissionsAsync();
      if (permission.status !== "granted") {
        setError("Location permission is required to begin a trip.");
        return;
      }

      const startLocation = await Location.getCurrentPositionAsync({ accuracy: Location.Accuracy.High });
      locationRef.current = startLocation.coords;

      const response = await ApiService.startTrip({
        driverId,
        vehicleId: Number(vehicleId) || 1,
        startTime: new Date().toISOString(),
        startLatitude: startLocation.coords.latitude,
        startLongitude: startLocation.coords.longitude,
      });

      const newTripId = response.data.trip_id;
      setTripId(newTripId);
      setTripActive(true);
      setStatusNote("Trip active · telemetry streaming in real time.");

      SensorService.resetCounts();
      SensorService.startAccelerometer(200);

      locationSubscription.current = await Location.watchPositionAsync(
        { accuracy: Location.Accuracy.High, timeInterval: 4000, distanceInterval: 10 },
        (loc) => {
          locationRef.current = loc.coords;
          if (loc.coords.speed !== null && loc.coords.speed !== undefined) {
            updateSpeed(Math.max(loc.coords.speed * 3.6, 0));
          }
        }
      );

      OBDService.startPolling({
        intervalMs: 1500,
        onData: (data) => {
          if (Number.isFinite(data?.speedKph)) updateSpeed(data.speedKph);
        },
        onError: () => {},
      });

      telemetryTimer.current = setInterval(async () => {
        if (!locationRef.current || !newTripId) return;
        const accel = SensorService.getMetrics().lastReading || {};
        const point = {
          timestamp: new Date().toISOString(),
          latitude: locationRef.current.latitude,
          longitude: locationRef.current.longitude,
          speed: speedRef.current,
          accel_x: accel.x ?? 0,
          accel_y: accel.y ?? 0,
          accel_z: accel.z ?? 0,
        };
        try {
          await ApiService.sendTelemetryBatch(newTripId, [point]);
        } catch (err) {}
      }, 5000);
    } catch (err) {
      setError("Unable to start the trip. Check location and network.");
    } finally {
      setLoading(false);
    }
  };

  const endTrip = async () => {
    if (!tripActive || !tripId) return;
    setError("");
    setLoading(true);
    try {
      let endCoords = locationRef.current;
      if (!endCoords) {
        const fallback = await Location.getCurrentPositionAsync({ accuracy: Location.Accuracy.High });
        endCoords = fallback.coords;
      }

      const response = await ApiService.sendTripEnd({
        tripId,
        endTime: new Date().toISOString(),
        endLatitude: endCoords.latitude,
        endLongitude: endCoords.longitude,
      });

      const responseData = response.data ?? {};
      const insights = normalizeInsights(responseData);
      const summaryPayload = { ...responseData, insights };
      
      setSummary(summaryPayload);
      setSummaryVisible(true);
      onTripCompleted?.(summaryPayload);
      
      setStatusNote("Trip ended · score generated successfully.");
      setTripActive(false);
      setTripId(null);
      stopTelemetry();
    } catch (err) {
      setError("Unable to end trip. Please retry once online.");
    } finally {
      setLoading(false);
    }
  };

  const isOffline = telemetryStatus.isOffline || !connectionStatus?.isOnline;
  const networkLabel = isOffline ? "Offline" : "Online";
  const tripRiskMeta = getRiskMeta(summary?.risk_level);

  return (
    <ScrollView contentContainerStyle={styles.screenContainer}>
      <View style={styles.profileCard}>
        <View>
          <Text style={styles.profileTitle}>Driver Profile</Text>
          <Text style={styles.profileSubtitle}>Driver ID: {driverId}</Text>
        </View>
        <Pressable onPress={onLogout} style={({ pressed }) => [styles.logoutButton, pressed && styles.logoutButtonPressed]}>
          <Text style={styles.logoutButtonText}>Log out</Text>
        </Pressable>
      </View>

      <View style={styles.inputGroupRow}>
        <View style={{ flex: 1 }}>
          <Text style={styles.inputLabel}>Vehicle ID</Text>
          <TextInput
            value={vehicleId}
            onChangeText={setVehicleId}
            placeholder="Enter vehicle ID"
            placeholderTextColor={COLORS.textMuted}
            keyboardType="numeric"
            style={styles.input}
          />
        </View>
      </View>

      <View style={styles.statusCard}>
        <Text style={styles.statusTitle}>Trip Status</Text>
        <Text style={styles.statusSubtitle}>{statusNote}</Text>
        {error ? <Text style={styles.errorText}>{error}</Text> : null}
      </View>

      <Pressable
        onPress={tripActive ? endTrip : startTrip}
        disabled={loading}
        style={({ pressed }) => [styles.tripButton, tripActive ? styles.tripButtonEnd : styles.tripButtonStart, pressed && styles.tripButtonPressed]}
      >
        {loading ? <ActivityIndicator color={COLORS.textPrimary} /> : <Text style={styles.tripButtonText}>{tripActive ? "End Trip" : "Start Trip"}</Text>}
      </Pressable>

      {tripActive ? (
        <View style={styles.telemetryCard}>
          <Text style={styles.telemetryTitle}>Live Telemetry Indicator</Text>
          <View style={styles.telemetryRow}>
            <View style={styles.telemetryItem}>
              <Ionicons name="speedometer" size={20} color={COLORS.accentBlue} />
              <Text style={styles.telemetryLabel}>Current Speed</Text>
              <Text style={styles.telemetryValue}>{formatNumber(currentSpeed, "0")} km/h</Text>
            </View>
            <View style={styles.telemetryItem}>
              <Ionicons name="cloud" size={20} color={COLORS.accentGreen} />
              <Text style={styles.telemetryLabel}>Network</Text>
              <Text style={styles.telemetryValue}>{networkLabel}</Text>
            </View>
            <View style={styles.telemetryItem}>
              <Ionicons name="time" size={20} color={COLORS.accentYellow} />
              <Text style={styles.telemetryLabel}>Offline Queue</Text>
              <Text style={styles.telemetryValue}>{telemetryStatus.queueSize}</Text>
            </View>
          </View>
        </View>
      ) : null}

      <Modal animationType="slide" transparent visible={summaryVisible} onRequestClose={() => setSummaryVisible(false)}>
        <View style={styles.modalOverlay}>
          <View style={styles.modalCard}>
            
            {/* DYNAMIC RISK SCORE GAUGE */}
            <View style={[styles.scoreBadgeContainer, { backgroundColor: tripRiskMeta.background, borderColor: tripRiskMeta.color }]}>
                <Text style={styles.scoreBadgeTitle}>Final Risk Score</Text>
                <Text style={[styles.scoreBadgeValue, { color: tripRiskMeta.color }]}>
                    {formatNumber(summary?.risk_score, "--")}
                </Text>
                <Text style={[styles.scoreBadgeLevel, { color: tripRiskMeta.color }]}>
                    {tripRiskMeta.label}
                </Text>
            </View>

            <View style={styles.summaryRow}>
              <Text style={styles.summaryLabel}>Distance</Text>
              <Text style={styles.summaryValue}>{formatDistance(summary?.distance_km)}</Text>
            </View>
            <View style={styles.summaryRow}>
              <Text style={styles.summaryLabel}>Duration</Text>
              <Text style={styles.summaryValue}>{formatDuration(summary?.duration_minutes)}</Text>
            </View>
            
            {/* SHAP INSIGHTS LIST */}
            <Text style={styles.coachingTitle}>AI Driver Insights</Text>
            {summary?.insights && summary.insights.length > 0 ? (
              summary.insights.map((insight, idx) => (
                <View key={idx} style={styles.insightItem}>
                  <Ionicons name="information-circle" size={16} color={COLORS.accentBlue} style={styles.insightIcon} />
                  <Text style={styles.coachingMessage}>{formatInsightNumbers(insight)}</Text>
                </View>
              ))
            ) : (
                <Text style={styles.emptyStateText}>No insights available for this trip.</Text>
            )}

            <Pressable onPress={() => setSummaryVisible(false)} style={({ pressed }) => [styles.modalButton, pressed && styles.modalButtonPressed]}>
              <Text style={styles.modalButtonText}>Close</Text>
            </Pressable>
          </View>
        </View>
      </Modal>
    </ScrollView>
  );
};

const HistoryScreen = ({ driverId, tripExplanations }) => {
  const [trips, setTrips] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [selectedTrip, setSelectedTrip] = useState(null);

  const loadTrips = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const response = await ApiService.listTrips(driverId);
      setTrips(response.data ?? []);
    } catch (err) {
      setError("Unable to load trip history.");
    } finally {
      setLoading(false);
    }
  }, [driverId]);

  useEffect(() => {
    loadTrips();
  }, [loadTrips]);

  const coachingMessages = useMemo(() => {
    if (!selectedTrip) return [];
    return tripExplanations[selectedTrip.trip_id] || [];
  }, [selectedTrip, tripExplanations]);

  const historyRiskMeta = getRiskMeta(selectedTrip?.risk_level);

  return (
    <ScrollView contentContainerStyle={styles.screenContainer}>
      <View style={styles.historyHeader}>
        <View>
          <Text style={styles.profileTitle}>Trip History</Text>
          <Text style={styles.profileSubtitle}>Review recent trips and insights.</Text>
        </View>
        <Pressable onPress={loadTrips} style={({ pressed }) => [styles.refreshButton, pressed && styles.refreshButtonPressed]}>
          <Ionicons name="refresh" size={18} color={COLORS.textPrimary} />
        </Pressable>
      </View>

      {loading ? <ActivityIndicator color={COLORS.accentBlue} /> : null}
      {error ? <Text style={styles.errorText}>{error}</Text> : null}

      {trips.map((trip) => {
          const tripMeta = getRiskMeta(trip.risk_level);
          return (
            <Pressable key={trip.trip_id} onPress={() => setSelectedTrip(trip)} style={({ pressed }) => [styles.tripHistoryCard, pressed && styles.tripHistoryCardPressed]}>
            <View>
                <Text style={styles.tripHistoryTitle}>Trip #{trip.trip_id}</Text>
                <Text style={styles.tripHistorySubtitle}>{new Date(trip.start_time).toLocaleString()}</Text>
            </View>
            <View style={styles.tripHistoryStats}>
                <Text style={styles.tripHistoryValue}>Score: {formatNumber(trip.risk_score, "N/A")}</Text>
                <Text style={[styles.tripHistoryRisk, { color: tripMeta.color }]}>{tripMeta.label}</Text>
            </View>
            </Pressable>
        );
      })}

      {!loading && !trips.length ? <Text style={styles.emptyStateText}>No trips yet. Start a trip to see history here.</Text> : null}

      <Modal animationType="slide" transparent visible={!!selectedTrip} onRequestClose={() => setSelectedTrip(null)}>
        <View style={styles.modalOverlay}>
          <View style={styles.modalCard}>
            <Text style={styles.modalTitle}>Trip Details</Text>
            <Text style={styles.modalSubtitle}>{selectedTrip ? `Trip #${selectedTrip.trip_id}` : "Trip overview"}</Text>
            
            <View style={[styles.scoreBadgeContainer, { backgroundColor: historyRiskMeta.background, borderColor: historyRiskMeta.color, padding: 12, marginBottom: 16 }]}>
                <Text style={[styles.scoreBadgeValue, { color: historyRiskMeta.color, fontSize: 28 }]}>
                    Score: {formatNumber(selectedTrip?.risk_score, "--")}
                </Text>
            </View>

            <View style={styles.summaryRow}>
              <Text style={styles.summaryLabel}>Distance</Text>
              <Text style={styles.summaryValue}>{formatDistance(selectedTrip?.distance_km)}</Text>
            </View>
            <View style={styles.summaryRow}>
              <Text style={styles.summaryLabel}>Duration</Text>
              <Text style={styles.summaryValue}>{formatDuration(selectedTrip?.duration_minutes)}</Text>
            </View>
            
            <Text style={styles.coachingTitle}>AI Driver Insights</Text>
            {coachingMessages.length ? (
              coachingMessages.map((message, index) => (
                <View key={index} style={styles.insightItem}>
                  <Ionicons name="information-circle" size={16} color={COLORS.accentBlue} style={styles.insightIcon} />
                  <Text style={styles.coachingMessage}>{formatInsightNumbers(message)}</Text>
                </View>
              ))
            ) : (
              <Text style={styles.emptyStateText}>Coaching insights will appear after completed trips.</Text>
            )}
            <Pressable onPress={() => setSelectedTrip(null)} style={({ pressed }) => [styles.modalButton, pressed && styles.modalButtonPressed]}>
              <Text style={styles.modalButtonText}>Close</Text>
            </Pressable>
          </View>
        </View>
      </Modal>
    </ScrollView>
  );
};

const App = () => {
  const [authState, setAuthState] = useState({ loading: true, token: null, driverId: null });
  const [tripExplanations, setTripExplanations] = useState({});

  useEffect(() => {
    const loadAuth = async () => {
      try {
        const token = await SecureStore.getItemAsync(TOKEN_KEY);
        const storedDriver = await SecureStore.getItemAsync(DRIVER_KEY);
        const driverId = storedDriver ? Number(storedDriver) : null;
        if (token && driverId) {
          ApiService.setAuthToken(token);
          setAuthState({ loading: false, token, driverId });
          return;
        }
      } catch (err) {}
      setAuthState({ loading: false, token: null, driverId: null });
    };
    loadAuth();
  }, []);

  const handleLogin = async ({ token, driverId }) => {
    ApiService.setAuthToken(token);
    await SecureStore.setItemAsync(TOKEN_KEY, token);
    await SecureStore.setItemAsync(DRIVER_KEY, driverId.toString());
    setAuthState({ loading: false, token, driverId });
  };

  const handleLogout = async () => {
    ApiService.setAuthToken(null);
    await SecureStore.deleteItemAsync(TOKEN_KEY);
    await SecureStore.deleteItemAsync(DRIVER_KEY);
    setAuthState({ loading: false, token: null, driverId: null });
  };

  const handleTripCompleted = (summary) => {
    if (!summary) return;
    const insights = normalizeInsights(summary);
    setTripExplanations((prev) => ({ ...prev, [summary.trip_id]: insights }));
  };

  const navigationTheme = useMemo(() => ({
      ...DarkTheme,
      colors: { ...DarkTheme.colors, background: COLORS.background, card: COLORS.surface, text: COLORS.textPrimary, border: COLORS.border },
    }), []);

  if (authState.loading) {
    return (
      <View style={styles.loadingContainer}>
        <ActivityIndicator color={COLORS.accentBlue} size="large" />
      </View>
    );
  }

  return (
    <NavigationContainer theme={navigationTheme}>
      {authState.token ? (
        <Tab.Navigator
          screenOptions={({ route }) => ({
            headerShown: false,
            tabBarStyle: styles.tabBar,
            tabBarActiveTintColor: COLORS.accentBlue,
            tabBarInactiveTintColor: COLORS.textMuted,
            tabBarIcon: ({ color, size }) => {
              const iconName = route.name === "Trip" ? "car-sport" : "time";
              return <Ionicons name={iconName} size={size} color={color} />;
            },
          })}
        >
          <Tab.Screen name="Trip">{() => <TripScreen driverId={authState.driverId} onTripCompleted={handleTripCompleted} onLogout={handleLogout} />}</Tab.Screen>
          <Tab.Screen name="History">{() => <HistoryScreen driverId={authState.driverId} tripExplanations={tripExplanations} />}</Tab.Screen>
        </Tab.Navigator>
      ) : (
        <LoginScreen onLogin={handleLogin} />
      )}
    </NavigationContainer>
  );
};

const styles = StyleSheet.create({
  authContainer: { flex: 1, backgroundColor: COLORS.background, justifyContent: "center", padding: 24 },
  authCard: { backgroundColor: COLORS.surface, padding: 24, borderRadius: 20, borderWidth: 1, borderColor: COLORS.border },
  authTitle: { color: COLORS.textPrimary, fontSize: 26, fontWeight: "700" },
  authSubtitle: { color: COLORS.textMuted, marginTop: 8, marginBottom: 24, fontSize: 14, lineHeight: 20 },
  inputGroup: { marginBottom: 16 },
  inputGroupRow: { marginBottom: 16 },
  inputLabel: { color: COLORS.textMuted, marginBottom: 8, fontSize: 12, textTransform: "uppercase", letterSpacing: 0.8 },
  input: { backgroundColor: COLORS.surfaceLight, borderRadius: 12, padding: 12, color: COLORS.textPrimary, borderWidth: 1, borderColor: COLORS.border },
  errorText: { color: COLORS.accentRed, marginBottom: 12 },
  ctaButton: { backgroundColor: COLORS.accentBlue, paddingVertical: 14, borderRadius: 14, alignItems: "center" },
  ctaButtonPressed: { opacity: 0.85, transform: [{ scale: 0.99 }] },
  ctaButtonText: { color: COLORS.textPrimary, fontSize: 16, fontWeight: "600" },
  screenContainer: { padding: 24, backgroundColor: COLORS.background, flexGrow: 1 },
  profileCard: { backgroundColor: COLORS.surface, borderRadius: 16, padding: 18, borderWidth: 1, borderColor: COLORS.border, flexDirection: "row", justifyContent: "space-between", alignItems: "center", marginBottom: 20 },
  profileTitle: { color: COLORS.textPrimary, fontSize: 18, fontWeight: "600" },
  profileSubtitle: { color: COLORS.textMuted, marginTop: 6 },
  logoutButton: { backgroundColor: COLORS.surfaceLight, paddingHorizontal: 12, paddingVertical: 8, borderRadius: 12 },
  logoutButtonPressed: { opacity: 0.8 },
  logoutButtonText: { color: COLORS.textPrimary, fontSize: 12 },
  statusCard: { backgroundColor: COLORS.surface, padding: 16, borderRadius: 16, borderWidth: 1, borderColor: COLORS.border, marginBottom: 24 },
  statusTitle: { color: COLORS.textPrimary, fontSize: 16, fontWeight: "600" },
  statusSubtitle: { color: COLORS.textMuted, marginTop: 6 },
  tripButton: { paddingVertical: 20, borderRadius: 20, alignItems: "center", marginBottom: 24 },
  tripButtonStart: { backgroundColor: COLORS.accentGreen },
  tripButtonEnd: { backgroundColor: COLORS.accentRed },
  tripButtonPressed: { opacity: 0.85, transform: [{ scale: 0.99 }] },
  tripButtonText: { color: COLORS.textPrimary, fontSize: 20, fontWeight: "700" },
  telemetryCard: { backgroundColor: COLORS.surface, padding: 16, borderRadius: 16, borderWidth: 1, borderColor: COLORS.border },
  telemetryTitle: { color: COLORS.textPrimary, fontSize: 16, fontWeight: "600", marginBottom: 12 },
  telemetryRow: { flexDirection: "row", justifyContent: "space-between", gap: 12 },
  telemetryItem: { flex: 1, backgroundColor: COLORS.surfaceLight, padding: 12, borderRadius: 12 },
  telemetryLabel: { color: COLORS.textMuted, marginTop: 8, fontSize: 12 },
  telemetryValue: { color: COLORS.textPrimary, fontSize: 16, marginTop: 4, fontWeight: "600" },
  modalOverlay: { flex: 1, backgroundColor: "rgba(4, 12, 24, 0.8)", justifyContent: "center", padding: 24 },
  modalCard: { backgroundColor: COLORS.surface, padding: 24, borderRadius: 20, borderWidth: 1, borderColor: COLORS.border },
  modalTitle: { color: COLORS.textPrimary, fontSize: 20, fontWeight: "700" },
  modalSubtitle: { color: COLORS.textMuted, marginTop: 6, marginBottom: 16 },
  summaryRow: { flexDirection: "row", justifyContent: "space-between", marginBottom: 10 },
  summaryLabel: { color: COLORS.textMuted },
  summaryValue: { color: COLORS.textPrimary, fontWeight: "600" },
  modalButton: { backgroundColor: COLORS.accentBlue, paddingVertical: 12, borderRadius: 12, alignItems: "center", marginTop: 20 },
  modalButtonPressed: { opacity: 0.85 },
  modalButtonText: { color: COLORS.textPrimary, fontWeight: "600" },
  historyHeader: { flexDirection: "row", justifyContent: "space-between", alignItems: "center", marginBottom: 16 },
  refreshButton: { backgroundColor: COLORS.surfaceLight, padding: 8, borderRadius: 12 },
  refreshButtonPressed: { opacity: 0.8 },
  tripHistoryCard: { backgroundColor: COLORS.surface, padding: 16, borderRadius: 16, borderWidth: 1, borderColor: COLORS.border, flexDirection: "row", justifyContent: "space-between", alignItems: "center", marginBottom: 12 },
  tripHistoryCardPressed: { opacity: 0.85 },
  tripHistoryTitle: { color: COLORS.textPrimary, fontWeight: "600" },
  tripHistorySubtitle: { color: COLORS.textMuted, marginTop: 6, fontSize: 12 },
  tripHistoryStats: { alignItems: "flex-end" },
  tripHistoryValue: { color: COLORS.textPrimary, fontWeight: "600" },
  tripHistoryRisk: { color: COLORS.accentBlue, marginTop: 6, fontSize: 12, fontWeight: "600", textTransform: "uppercase" },
  emptyStateText: { color: COLORS.textMuted, marginTop: 16, fontStyle: "italic" },
  coachingTitle: { color: COLORS.textPrimary, fontWeight: "600", marginTop: 24, marginBottom: 8, fontSize: 16 },
  coachingMessage: { color: COLORS.textPrimary, fontSize: 14, flex: 1 },
  insightItem: { flexDirection: "row", alignItems: "flex-start", marginBottom: 8, backgroundColor: COLORS.surfaceLight, padding: 12, borderRadius: 8 },
  insightIcon: { marginRight: 8, marginTop: 2 },
  scoreBadgeContainer: { borderWidth: 2, borderRadius: 16, padding: 20, alignItems: "center", marginBottom: 24 },
  scoreBadgeTitle: { color: COLORS.textPrimary, fontSize: 14, textTransform: "uppercase", letterSpacing: 1, marginBottom: 8 },
  scoreBadgeValue: { fontSize: 48, fontWeight: "800" },
  scoreBadgeLevel: { fontSize: 18, fontWeight: "600", textTransform: "uppercase", marginTop: 4 },
  tabBar: { backgroundColor: COLORS.surface, borderTopColor: COLORS.border, height: 64, paddingBottom: 8 },
  loadingContainer: { flex: 1, backgroundColor: COLORS.background, justifyContent: "center", alignItems: "center" },
});

export default App;