import type { Metadata } from "next";
import "./styles.css";

export const metadata: Metadata = {
  title: "FiNALLY Trader",
  description: "AI-assisted simulated trading workstation."
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
