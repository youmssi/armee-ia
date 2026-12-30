import type { Metadata } from "next";

import "./globals.css";

export const metadata: Metadata = {
  title: "Armée IA — console",
  description: "La carte du terrain : zones, machines et agents de l'armée.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="fr" className="h-full">
      <body className="min-h-full">{children}</body>
    </html>
  );
}
