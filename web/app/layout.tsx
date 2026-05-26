import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Safe-Route | إدارة النقل المدرسي",
  description: "منصة أتمتة وتتبع النقل المدرسي الذكي",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="ar" dir="rtl">
      <body>{children}</body>
    </html>
  );
}
