import type { Metadata } from "next";
import { Be_Vietnam_Pro } from "next/font/google";
import "./globals.css";

const beVietnam = Be_Vietnam_Pro({
  subsets: ["latin", "vietnamese"],
  weight: ["400", "500", "600", "700"],
  variable: "--font-be-vietnam",
  display: "swap",
});

export const metadata: Metadata = {
  title: "Ninh Bình AI Trip Planner — Cá nhân hoá hành trình du lịch",
  description:
    "Hệ thống gợi ý và tối ưu lịch trình du lịch Ninh Bình bằng OR-Tools TOPTW, cơ sở tri thức có nguồn kiểm chứng và AI chống bịa đặt.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="vi" className={beVietnam.variable}>
      <body className="font-sans antialiased min-h-screen">{children}</body>
    </html>
  );
}
