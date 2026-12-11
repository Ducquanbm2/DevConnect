import type { ReactNode } from "react";
import "./globals.css";
import { AuthProvider } from "@/features/auth/AuthContext";
import { ToastProvider } from "@/components/ToastContext";
import { Header } from "@/components/Header";
import { Footer } from "@/components/Footer";

export const metadata = {
  title: "DevConnect – Nền tảng chia sẻ kiến thức công nghệ",
  description:
    "Nền tảng viết và chia sẻ bài viết kỹ thuật với Markdown, Series học tập và thảo luận chuyên sâu.",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="vi">
      <body className="flex min-h-screen flex-col bg-white font-sans text-slate-900 antialiased">
        <AuthProvider>
          <ToastProvider>
            <Header />
            <main className="mx-auto w-full max-w-7xl flex-1 px-4 py-6 sm:px-6 lg:px-8">
              {children}
            </main>
            <Footer />
          </ToastProvider>
        </AuthProvider>
      </body>
    </html>
  );
}
