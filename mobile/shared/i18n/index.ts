const ar: Record<string, string> = {
  app_name: "Safe-Route",
  loading: "جاري التحميل...",
  login: "تسجيل الدخول",
  phone: "رقم الجوال",
  password: "كلمة المرور",
  logout: "تسجيل خروج",
  dashboard: "لوحة القيادة",
  bus_tracking: "تتبع الباص",
  my_children: "أبنائي",
  notifications: "الإشعارات",
  today_trip: "رحلة اليوم",
  route_stops: "محطات المسار",
  scan_rfid: "مسح RFID",
  mark_absent: "تسجيل غياب",
  check_in: "تسجيل دخول",
  check_out: "تسجيل خروج",
  start_trip: "بدء الرحلة",
  end_trip: "إنهاء الرحلة",
  bus_approaching: "الباص يقترب",
  arrived_school: "وصل المدرسة",
  boarded_bus: "صعد الباص",
  minutes_away: "دقائق",
};

const en: Record<string, string> = {
  app_name: "Safe-Route",
  loading: "Loading...",
  login: "Login",
  phone: "Phone Number",
  password: "Password",
  logout: "Logout",
  dashboard: "Dashboard",
  bus_tracking: "Bus Tracking",
  my_children: "My Children",
  notifications: "Notifications",
  today_trip: "Today's Trip",
  route_stops: "Route Stops",
  scan_rfid: "Scan RFID",
  mark_absent: "Mark Absent",
  check_in: "Check In",
  check_out: "Check Out",
  start_trip: "Start Trip",
  end_trip: "End Trip",
  bus_approaching: "Bus Approaching",
  arrived_school: "Arrived at School",
  boarded_bus: "Boarded Bus",
  minutes_away: "minutes away",
};

const strings: Record<string, Record<string, string>> = { ar, en };

export function t(key: string, locale: string = "ar"): string {
  return strings[locale]?.[key] || strings["ar"]?.[key] || key;
}
