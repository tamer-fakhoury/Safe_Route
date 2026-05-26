import React, { useEffect, useState, useCallback, useRef } from "react";
import {
  View, Text, TextInput, TouchableOpacity, FlatList, Alert, SafeAreaView, ScrollView,
} from "react-native";
import MapView, { Marker, Polyline } from "react-native-maps";
import * as Location from "expo-location";
import { api, setToken, getToken, clearToken } from "../shared/api/client";
import { t } from "../shared/i18n";
import type { User, Student, Trip, RouteStop, AttendanceLog } from "../shared/types";

const styles = {
  container: { flex: 1, backgroundColor: "#f8fafc", padding: 16, direction: "rtl" } as any,
  card: { backgroundColor: "#fff", borderRadius: 12, padding: 16, marginBottom: 12, shadowOpacity: 0.05, shadowRadius: 4, elevation: 2 },
  input: { borderWidth: 1, borderColor: "#e2e8f0", borderRadius: 8, padding: 12, marginBottom: 12, fontSize: 16 },
  btn: { backgroundColor: "#059669", padding: 14, borderRadius: 8, alignItems: "center" as const, marginBottom: 8 },
  btnText: { color: "#fff", fontSize: 16, fontWeight: "600" as const },
  title: { fontSize: 20, fontWeight: "700" as const, marginBottom: 16, color: "#1e293b" },
  label: { fontSize: 14, color: "#64748b", marginBottom: 4 },
  value: { fontSize: 16, color: "#1e293b", marginBottom: 12 },
};

function LoginScreen({ onLogin }: { onLogin: (u: User) => void }) {
  const [phone, setPhone] = useState("");
  const [password, setPassword] = useState("");

  const login = async () => {
    try {
      const res = await api<{ access_token: string; user: User }>("/auth/login", {
        method: "POST",
        body: JSON.stringify({ phone, password }),
      });
      await setToken(res.access_token);
      onLogin(res.user);
    } catch {
      Alert.alert("خطأ", "فشل تسجيل الدخول");
    }
  };

  return (
    <SafeAreaView style={styles.container}>
      <View style={{ flex: 1, justifyContent: "center" }}>
        <Text style={{ fontSize: 28, fontWeight: "bold", color: "#059669", textAlign: "center", marginBottom: 8 }}>
          Safe-Route
        </Text>
        <Text style={{ textAlign: "center", color: "#64748b", marginBottom: 32 }}>{t("login")}</Text>
        <TextInput style={styles.input} placeholder={t("phone")} value={phone} onChangeText={setPhone} keyboardType="phone-pad" textAlign="right" />
        <TextInput style={styles.input} placeholder={t("password")} value={password} onChangeText={setPassword} secureTextEntry />
        <TouchableOpacity style={styles.btn} onPress={login}>
          <Text style={styles.btnText}>{t("login")}</Text>
        </TouchableOpacity>
      </View>
    </SafeAreaView>
  );
}

function ParentDashboard({ user }: { user: User }) {
  const [students, setStudents] = useState<Student[]>([]);
  const [trips, setTrips] = useState<Trip[]>([]);
  const [region, setRegion] = useState({ latitude: 24.7136, longitude: 46.6753, latitudeDelta: 0.05, longitudeDelta: 0.05 });
  const [busLocation, setBusLocation] = useState<{lat: number; lng: number} | null>(null);
  const ws = useRef<WebSocket | null>(null);

  useEffect(() => {
    api<Student[]>("/students").then(setStudents).catch(() => {});
    api<Trip[]>("/trips").then(setTrips).catch(() => {});

    // Connect to WebSocket for active trip GPS
    (async () => {
      const token = await getToken();
      if (!token) return;
      const trips = await api<Trip[]>("/trips");
      const active = trips.find((t) => t.status === "in_progress");
      if (active) {
        ws.current = new WebSocket(`ws://localhost:8000/api/v1/ws/gps/${active.id}?token=${token}`);
        ws.current.onmessage = (e) => {
          const data = JSON.parse(e.data);
          if (data.type === "gps_update") {
            setBusLocation({ lat: data.lat, lng: data.lng });
          }
        };
      }
    })();

    return () => ws.current?.close();
  }, []);

  return (
    <SafeAreaView style={styles.container}>
      <View style={{ flexDirection: "row", justifyContent: "space-between", alignItems: "center", marginBottom: 16 }}>
        <Text style={styles.title}>{t("bus_tracking")}</Text>
        <TouchableOpacity onPress={async () => { await clearToken(); }}><Text style={{ color: "#ef4444" }}>{t("logout")}</Text></TouchableOpacity>
      </View>

      <View style={{ height: 250, borderRadius: 12, overflow: "hidden", marginBottom: 16 }}>
        <MapView style={{ flex: 1 }} region={region} onRegionChangeComplete={setRegion}>
          {busLocation && <Marker coordinate={{ latitude: busLocation.lat, longitude: busLocation.lng }} title="موقع الباص" pinColor="#059669" />}
          {students.map((s) => (
            <Marker key={s.id} coordinate={{ latitude: 24.7136, longitude: 46.6753 }} title={s.full_name} pinColor="#3b82f6" />
          ))}
        </MapView>
      </View>

      <Text style={[styles.title, { fontSize: 16 }]}>{t("my_children")}</Text>
      {students.map((s) => (
        <View key={s.id} style={styles.card}>
          <Text style={styles.value}>{s.full_name}</Text>
          <Text style={styles.label}>RFID: {s.rfid_tag || "—"}</Text>
        </View>
      ))}
    </SafeAreaView>
  );
}

function DriverDashboard({ user }: { user: User }) {
  const [trip, setTrip] = useState<Trip | null>(null);
  const [stops, setStops] = useState<RouteStop[]>([]);
  const [location, setLocation] = useState<{lat: number; lng: number} | null>(null);
  const ws = useRef<WebSocket | null>(null);

  useEffect(() => {
    (async () => {
      const loc = await Location.getCurrentPositionAsync({});
      setLocation({ lat: loc.coords.latitude, lng: loc.coords.longitude });
    })();
    (async () => {
      const trips = await api<Trip[]>("/trips");
      const active = trips.find((t: Trip) => t.status === "in_progress" || t.status === "scheduled");
      if (active) {
        setTrip(active);
        const s = await api<RouteStop[]>(`/routes/${active.route_id}/stops`);
        setStops(s);
      }
    })();
  }, []);

  const startGpsStream = async () => {
    if (!trip || !location) return;
    const token = await getToken();
    if (!token) return;
    ws.current = new WebSocket(`ws://localhost:8000/api/v1/ws/gps/${trip.id}?token=${token}`);
    const interval = setInterval(async () => {
      const loc = await Location.getCurrentPositionAsync({});
      const msg = JSON.stringify({ type: "gps_update", lat: loc.coords.latitude, lng: loc.coords.longitude });
      ws.current?.send(msg);
    }, 5000);
    ws.current.onclose = () => clearInterval(interval);
  };

  const startTrip = async () => {
    const t = await api<Trip>("/trips/start", { method: "POST", body: JSON.stringify({ route_id: trip?.route_id }) });
    setTrip(t);
    startGpsStream();
  };

  return (
    <SafeAreaView style={styles.container}>
      <View style={{ flexDirection: "row", justifyContent: "space-between", marginBottom: 16 }}>
        <Text style={styles.title}>{t("today_trip")}</Text>
        <TouchableOpacity onPress={async () => { await clearToken(); }}><Text style={{ color: "#ef4444" }}>{t("logout")}</Text></TouchableOpacity>
      </View>

      {!trip?.started_at && (
        <TouchableOpacity style={styles.btn} onPress={startTrip}>
          <Text style={styles.btnText}>{t("start_trip")}</Text>
        </TouchableOpacity>
      )}

      <Text style={[styles.title, { fontSize: 16 }]}>{t("route_stops")}</Text>
      {stops.map((s) => (
        <View key={s.id} style={styles.card}>
          <Text style={styles.value}>{s.student_name}</Text>
          <Text style={styles.label}>{t("minutes_away")}: {s.sequence}</Text>
        </View>
      ))}
    </SafeAreaView>
  );
}

function SupervisorDashboard({ user }: { user: User }) {
  const [trip, setTrip] = useState<Trip | null>(null);
  const [stops, setStops] = useState<(RouteStop & { checked?: boolean })[]>([]);

  useEffect(() => {
    (async () => {
      const trips = await api<Trip[]>("/trips");
      const active = trips.find((t: Trip) => t.status === "in_progress");
      if (active) {
        setTrip(active);
        const s = await api<RouteStop[]>(`/routes/${active.route_id}/stops`);
        setStops(s);
      }
    })();
  }, []);

  const checkIn = async (studentId: string) => {
    if (!trip) return;
    await api(`/trips/${trip.id}/check-in`, {
      method: "POST",
      body: JSON.stringify({ student_id: studentId, method: "rfid" }),
    });
    setStops((prev) => prev.map((s) => s.student_name === studentId ? { ...s, checked: true } : s));
    Alert.alert("تم", "تم تسجيل الصعود");
  };

  const markAbsent = async (studentId: string) => {
    await api(`/students/${studentId}/absent`, { method: "PATCH" });
    setStops((prev) => prev.filter((s) => s.student_name !== studentId));
    Alert.alert("تم", "تم تسجيل الغياب");
  };

  return (
    <SafeAreaView style={styles.container}>
      <View style={{ flexDirection: "row", justifyContent: "space-between", marginBottom: 16 }}>
        <Text style={styles.title}>{t("scan_rfid")}</Text>
        <TouchableOpacity onPress={async () => { await clearToken(); }}><Text style={{ color: "#ef4444" }}>{t("logout")}</Text></TouchableOpacity>
      </View>

      {stops.map((s) => (
        <View key={s.id} style={[styles.card, s.checked && { opacity: 0.5 }]}>
          <Text style={styles.value}>{s.student_name}</Text>
          <View style={{ flexDirection: "row", gap: 8 }}>
            <TouchableOpacity style={[styles.btn, { flex: 1, backgroundColor: "#059669" }]} onPress={() => checkIn(s.student_name)}>
              <Text style={styles.btnText}>{t("check_in")}</Text>
            </TouchableOpacity>
            <TouchableOpacity style={[styles.btn, { flex: 1, backgroundColor: "#dc2626" }]} onPress={() => markAbsent(s.student_name)}>
              <Text style={styles.btnText}>{t("mark_absent")}</Text>
            </TouchableOpacity>
          </View>
        </View>
      ))}
    </SafeAreaView>
  );
}

export default function App() {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    (async () => {
      try {
        const u = await api<User>("/auth/me");
        setUser(u);
      } catch { /* not logged in */ }
      setLoading(false);
    })();
  }, []);

  if (loading) {
    return (
      <SafeAreaView style={[styles.container, { justifyContent: "center", alignItems: "center" }]}>
        <Text>{t("loading")}</Text>
      </SafeAreaView>
    );
  }

  if (!user) return <LoginScreen onLogin={setUser} />;

  switch (user.role) {
    case "parent":
      return <ParentDashboard user={user} />;
    case "driver":
      return <DriverDashboard user={user} />;
    case "supervisor":
      return <SupervisorDashboard user={user} />;
    default:
      return (
        <SafeAreaView style={styles.container}>
          <Text style={styles.title}>{t("dashboard")}</Text>
          <Text>{t("loading")}...</Text>
        </SafeAreaView>
      );
  }
}
