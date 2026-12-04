import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "QuantVest | PSX Edition",
  description: "Pakistan Stock Exchange portfolio intelligence and analytics",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
