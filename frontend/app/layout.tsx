import type { Metadata } from "next";
import { Manrope } from "next/font/google";
import React from "react";

import { CartDrawer } from "@/components/commerce/CartDrawer";
import { ComparisonTray } from "@/components/discovery/ComparisonTray";
import { Footer } from "@/components/layout/Footer";
import { Header } from "@/components/layout/Header";
import { CartProvider } from "@/context/CartContext";
import { DiscoveryProvider } from "@/context/DiscoveryContext";
import { WishlistProvider } from "@/context/WishlistContext";
import "./globals.css";

const manrope = Manrope({
  subsets: ["latin"],
  weight: ["400", "500", "600", "700"],
  variable: "--font-manrope",
  display: "swap",
});

export const metadata: Metadata = {
  title: "AUREN — Contemporary Menswear",
  description:
    "Form. Function. Identity. Considered menswear essentials, architectural silhouettes, and understated luxury.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className={`${manrope.variable} h-full`}>
      <body className="flex min-h-full flex-col bg-[#F7F6F3] text-[#252522] antialiased">
        <CartProvider>
          <WishlistProvider>
            <DiscoveryProvider>
              <Header />
              <main className="flex-1 w-full">{children}</main>
              <Footer />
              <CartDrawer />
              <ComparisonTray />
            </DiscoveryProvider>
          </WishlistProvider>
        </CartProvider>
      </body>
    </html>
  );
}
