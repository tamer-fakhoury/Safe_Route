export type Role = "system_admin" | "school_admin" | "driver" | "supervisor" | "parent";

export interface User {
  id: string;
  org_id: string;
  full_name: string;
  phone: string;
  role: Role;
  locale: string;
}

export interface Student {
  id: string;
  full_name: string;
  grade?: string;
  rfid_tag?: string;
  is_active: boolean;
}

export interface Trip {
  id: string;
  route_id: string;
  trip_date: string;
  status: "scheduled" | "in_progress" | "completed" | "cancelled";
  started_at?: string;
  ended_at?: string;
}

export interface RouteStop {
  id: string;
  sequence: number;
  student_name: string;
  lat: number;
  lng: number;
}

export interface AttendanceLog {
  id: string;
  student_id: string;
  action: "check_in" | "check_out";
  timestamp: string;
  method: string;
}
