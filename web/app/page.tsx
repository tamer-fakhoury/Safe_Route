"use client";
import { useState, useEffect, useCallback } from "react";

type User = { id: string; full_name: string; role: string; org_id: string };

const API = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

function getToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem("token");
}

function setToken(t: string) {
  localStorage.setItem("token", t);
}

function headers() {
  const t = getToken();
  return { "Content-Type": "application/json", ...(t ? { Authorization: `Bearer ${t}` } : {}) };
}

async function api(path: string, opts?: RequestInit) {
  const res = await fetch(`${API}${path}`, { headers: headers(), ...opts });
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

function Sidebar({ user, onNav }: { user: User; onNav: (p: string) => void }) {
  const links = [
    { label: "لوحة القيادة", page: "dashboard" },
    { label: "الطلاب", page: "students" },
    { label: "الباصات", page: "buses" },
    { label: "المسارات", page: "routes" },
    { label: "الرحلات", page: "trips" },
  ];
  return (
    <aside className="w-64 bg-white border-l min-h-screen p-4 flex flex-col gap-2" style={{ direction: "rtl" }}>
      <div className="text-xl font-bold text-emerald-600 mb-6">Safe-Route</div>
      {links.map((l) => (
        <button key={l.page} onClick={() => onNav(l.page)}
          className="text-right px-4 py-2 rounded-lg hover:bg-emerald-50 text-gray-700 hover:text-emerald-700 transition">
          {l.label}
        </button>
      ))}
      <div className="mt-auto pt-4 border-t text-sm text-gray-500">{user.full_name} ({user.role})</div>
    </aside>
  );
}

function Dashboard() {
  const [stats, setStats] = useState({ students: 0, buses: 0, routes: 0, trips: 0 });
  useEffect(() => {
    Promise.all([
      api("/students").catch(() => []),
      api("/buses").catch(() => []),
      api("/routes").catch(() => []),
      api("/trips").catch(() => []),
    ]).then(([s, b, r, t]) => setStats({ students: s.length, buses: b.length, routes: r.length, trips: t.length }));
  }, []);
  const cards = [
    { label: "الطلاب", value: stats.students, color: "bg-blue-500" },
    { label: "الباصات", value: stats.buses, color: "bg-emerald-500" },
    { label: "المسارات", value: stats.routes, color: "bg-amber-500" },
    { label: "الرحلات", value: stats.trips, color: "bg-purple-500" },
  ];
  return (
    <div className="grid grid-cols-4 gap-4">
      {cards.map((c) => (
        <div key={c.label} className="bg-white rounded-xl p-6 shadow-sm">
          <div className={`w-10 h-10 ${c.color} rounded-lg mb-3`} />
          <div className="text-2xl font-bold">{c.value}</div>
          <div className="text-gray-500 text-sm">{c.label}</div>
        </div>
      ))}
    </div>
  );
}

function StudentsPage() {
  const [students, setStudents] = useState<any[]>([]);
  const [name, setName] = useState("");
  const [rfid, setRfid] = useState("");
  useEffect(() => { api("/students").then(setStudents).catch(() => {}); }, []);

  const add = async () => {
    if (!name) return;
    await api("/students", { method: "POST", body: JSON.stringify({ full_name: name, rfid_tag: rfid || undefined }) });
    setName(""); setRfid("");
    setStudents(await api("/students"));
  };

  return (
    <div>
      <div className="flex gap-2 mb-4">
        <input placeholder="اسم الطالب" value={name} onChange={(e) => setName(e.target.value)}
          className="border rounded-lg px-3 py-2 flex-1 text-right" />
        <input placeholder="RFID" value={rfid} onChange={(e) => setRfid(e.target.value)}
          className="border rounded-lg px-3 py-2 w-32 text-right" dir="ltr" />
        <button onClick={add} className="bg-emerald-600 text-white px-4 py-2 rounded-lg hover:bg-emerald-700">
          إضافة
        </button>
      </div>
      <table className="w-full bg-white rounded-xl shadow-sm">
        <thead>
          <tr className="border-b text-right text-gray-500 text-sm">
            <th className="p-3">الاسم</th><th className="p-3">RFID</th><th className="p-3">الصف</th><th className="p-3">نشط</th>
          </tr>
        </thead>
        <tbody>
          {students.map((s: any) => (
            <tr key={s.id} className="border-b last:border-0">
              <td className="p-3">{s.full_name}</td>
              <td className="p-3 font-mono text-sm">{s.rfid_tag || "—"}</td>
              <td className="p-3">{s.grade || "—"}</td>
              <td className="p-3">{s.is_active ? "نعم" : "لا"}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function BusesPage() {
  const [buses, setBuses] = useState<any[]>([]);
  useEffect(() => { api("/buses").then(setBuses).catch(() => {}); }, []);
  return (
    <table className="w-full bg-white rounded-xl shadow-sm">
      <thead>
        <tr className="border-b text-right text-gray-500 text-sm">
          <th className="p-3">رقم اللوحة</th><th className="p-3">السعة</th><th className="p-3">السائق</th><th className="p-3">المشرفة</th>
        </tr>
      </thead>
      <tbody>
        {buses.map((b: any) => (
          <tr key={b.id} className="border-b last:border-0">
            <td className="p-3">{b.plate_number}</td>
            <td className="p-3">{b.capacity}</td>
            <td className="p-3">{b.driver_name || "—"}</td>
            <td className="p-3">{b.supervisor_name || "—"}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

function RoutesPage() {
  const [routes, setRoutes] = useState<any[]>([]);
  useEffect(() => { api("/routes").then(setRoutes).catch(() => {}); }, []);
  return (
    <table className="w-full bg-white rounded-xl shadow-sm">
      <thead>
        <tr className="border-b text-right text-gray-500 text-sm">
          <th className="p-3">الاسم</th><th className="p-3">الباص</th><th className="p-3">المحطات</th><th className="p-3">الحالة</th>
        </tr>
      </thead>
      <tbody>
        {routes.map((r: any) => (
          <tr key={r.id} className="border-b last:border-0">
            <td className="p-3">{r.name}</td>
            <td className="p-3">{r.plate_number || "—"}</td>
            <td className="p-3">{r.stop_count || 0}</td>
            <td className="p-3">{r.status === "active" ? "نشط" : "غير نشط"}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

function TripsPage() {
  const [trips, setTrips] = useState<any[]>([]);
  useEffect(() => { api("/trips").then(setTrips).catch(() => {}); }, []);
  return (
    <table className="w-full bg-white rounded-xl shadow-sm">
      <thead>
        <tr className="border-b text-right text-gray-500 text-sm">
          <th className="p-3">التاريخ</th><th className="p-3">المسار</th><th className="p-3">الباص</th><th className="p-3">الحالة</th>
        </tr>
      </thead>
      <tbody>
        {trips.map((t: any) => (
          <tr key={t.id} className="border-b last:border-0">
            <td className="p-3">{t.trip_date}</td>
            <td className="p-3">{t.route_name}</td>
            <td className="p-3">{t.plate_number || "—"}</td>
            <td className="p-3">
              <span className={`px-2 py-1 rounded text-xs ${
                t.status === "completed" ? "bg-emerald-100 text-emerald-700" :
                t.status === "in_progress" ? "bg-blue-100 text-blue-700" :
                "bg-gray-100 text-gray-700"
              }`}>
                {t.status === "completed" ? "مكتملة" : t.status === "in_progress" ? "قيد التشغيل" : "مجدولة"}
              </span>
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

function LoginPage({ onLogin }: { onLogin: (u: User) => void }) {
  const [phone, setPhone] = useState("");
  const [pass, setPass] = useState("");
  const [err, setErr] = useState("");

  const login = async () => {
    try {
      const res = await api("/auth/login", {
        method: "POST",
        body: JSON.stringify({ phone, password: pass }),
      });
      setToken(res.access_token);
      onLogin(res.user);
    } catch {
      setErr("فشل تسجيل الدخول");
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-gray-50">
      <div className="bg-white p-8 rounded-2xl shadow-sm w-96">
        <div className="text-2xl font-bold text-emerald-600 mb-2 text-center">Safe-Route</div>
        <div className="text-gray-500 mb-6 text-center text-sm">منصة إدارة النقل المدرسي</div>
        <input placeholder="رقم الجوال" value={phone} onChange={(e) => setPhone(e.target.value)}
          className="w-full border rounded-lg px-4 py-2 mb-3 text-right" dir="rtl" />
        <input type="password" placeholder="كلمة المرور" value={pass} onChange={(e) => setPass(e.target.value)}
          className="w-full border rounded-lg px-4 py-2 mb-3" />
        {err && <div className="text-red-500 text-sm mb-3">{err}</div>}
        <button onClick={login} className="w-full bg-emerald-600 text-white py-2 rounded-lg hover:bg-emerald-700">
          دخول
        </button>
      </div>
    </div>
  );
}

export default function Home() {
  const [user, setUser] = useState<User | null>(null);
  const [page, setPage] = useState("dashboard");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const t = getToken();
    if (t) {
      api("/auth/me").then((u) => { setUser(u); setLoading(false); }).catch(() => { localStorage.removeItem("token"); setLoading(false); });
    } else {
      setLoading(false);
    }
  }, []);

  const onLogin = (u: User) => { setUser(u); setPage("dashboard"); };

  if (loading) return <div className="min-h-screen flex items-center justify-center">جاري التحميل...</div>;
  if (!user) return <LoginPage onLogin={onLogin} />;

  return (
    <div className="flex min-h-screen">
      <Sidebar user={user} onNav={setPage} />
      <main className="flex-1 p-6">
        <h1 className="text-xl font-bold mb-6">
          {page === "dashboard" && "لوحة القيادة"}
          {page === "students" && "الطلاب"}
          {page === "buses" && "الباصات"}
          {page === "routes" && "المسارات"}
          {page === "trips" && "الرحلات"}
        </h1>
        {page === "dashboard" && <Dashboard />}
        {page === "students" && <StudentsPage />}
        {page === "buses" && <BusesPage />}
        {page === "routes" && <RoutesPage />}
        {page === "trips" && <TripsPage />}
      </main>
    </div>
  );
}
