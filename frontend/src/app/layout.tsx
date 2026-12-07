import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Retail Analytics Cloud — Intelligent Retail BI & Forecasting",
  description:
    "Multi-user cloud retail business intelligence, data quality, RFM customer segmentation, sales forecasting, and AI analytics platform.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body className="min-h-screen bg-[#F7F8FC] text-slate-900 antialiased">
        {children}
      </body>
    </html>
  );
}
