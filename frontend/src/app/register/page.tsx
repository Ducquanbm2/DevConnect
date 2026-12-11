"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { UserPlus } from "lucide-react";
import { useAuth } from "@/features/auth/AuthContext";
import { parseApiError } from "@/lib/api";
import { useToast } from "@/components/ToastContext";

export default function RegisterPage() {
  const router = useRouter();
  const { register } = useAuth();
  const { showToast } = useToast();

  const [email, setEmail] = useState("");
  const [username, setUsername] = useState("");
  const [fullName, setFullName] = useState("");
  const [password, setPassword] = useState("");
  const [fieldErrors, setFieldErrors] = useState<{
    email?: string;
    username?: string;
    password?: string;
    general?: string;
  }>({});
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    const errs: typeof fieldErrors = {};
    if (!email.includes("@")) errs.email = "Email không đúng định dạng.";
    if (username.trim().length < 3) errs.username = "Tên đăng nhập tối thiểu 3 ký tự.";
    if (password.length < 8) errs.password = "Mật khẩu tối thiểu 8 ký tự.";

    if (Object.keys(errs).length > 0) {
      setFieldErrors(errs);
      return;
    }

    setFieldErrors({});
    setSubmitting(true);
    try {
      await register({
        email: email.trim(),
        username: username.trim(),
        password,
        full_name: fullName.trim() || undefined,
      });
      showToast("Đăng ký thành công! Hãy đăng nhập để bắt đầu.", "success");
      router.push("/login");
    } catch (err) {
      const parsed = parseApiError(err);
      if (parsed.code === "EMAIL_EXISTS") {
        setFieldErrors({ email: parsed.message });
      } else if (parsed.code === "USERNAME_EXISTS") {
        setFieldErrors({ username: parsed.message });
      } else {
        setFieldErrors({ general: parsed.message });
      }
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="mx-auto max-w-md rounded-2xl border border-slate-200 bg-white p-6 shadow-sm sm:p-8">
      <div className="mb-6 text-center">
        <div className="mx-auto flex h-11 w-11 items-center justify-center rounded-xl bg-brand-50 text-brand-600">
          <UserPlus className="h-5 w-5" />
        </div>
        <h1 className="mt-3 text-2xl font-bold text-brand-900">Tạo tài khoản DevConnect</h1>
        <p className="mt-1 text-sm text-slate-600">
          Mặc định tài khoản mới thuộc vai trò thành viên (USER).
        </p>
      </div>

      {fieldErrors.general && (
        <div
          role="alert"
          className="mb-4 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800"
        >
          {fieldErrors.general}
        </div>
      )}

      <form onSubmit={handleSubmit} noValidate className="space-y-4">
        <div>
          <label htmlFor="reg-email" className="block text-sm font-semibold text-brand-900">
            Email
          </label>
          <input
            id="reg-email"
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            aria-invalid={Boolean(fieldErrors.email)}
            aria-describedby={fieldErrors.email ? "reg-email-err" : undefined}
            className="mt-1.5 w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm"
          />
          {fieldErrors.email && (
            <p id="reg-email-err" role="alert" className="mt-1 text-xs text-rose-700">
              {fieldErrors.email}
            </p>
          )}
        </div>

        <div>
          <label htmlFor="reg-username" className="block text-sm font-semibold text-brand-900">
            Tên đăng nhập (Username)
          </label>
          <input
            id="reg-username"
            type="text"
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            aria-invalid={Boolean(fieldErrors.username)}
            aria-describedby={fieldErrors.username ? "reg-username-err" : undefined}
            className="mt-1.5 w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm"
          />
          {fieldErrors.username && (
            <p id="reg-username-err" role="alert" className="mt-1 text-xs text-rose-700">
              {fieldErrors.username}
            </p>
          )}
        </div>

        <div>
          <label htmlFor="reg-fullname" className="block text-sm font-semibold text-brand-900">
            Họ và tên (tùy chọn)
          </label>
          <input
            id="reg-fullname"
            type="text"
            value={fullName}
            onChange={(e) => setFullName(e.target.value)}
            className="mt-1.5 w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm"
          />
        </div>

        <div>
          <label htmlFor="reg-password" className="block text-sm font-semibold text-brand-900">
            Mật khẩu (tối thiểu 8 ký tự)
          </label>
          <input
            id="reg-password"
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            aria-invalid={Boolean(fieldErrors.password)}
            aria-describedby={fieldErrors.password ? "reg-password-err" : undefined}
            className="mt-1.5 w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm"
          />
          {fieldErrors.password && (
            <p id="reg-password-err" role="alert" className="mt-1 text-xs text-rose-700">
              {fieldErrors.password}
            </p>
          )}
        </div>

        <button
          type="submit"
          disabled={submitting}
          className="min-h-[44px] w-full rounded-xl bg-brand-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-brand-700 disabled:opacity-60"
        >
          {submitting ? "Đang tạo tài khoản..." : "Đăng ký"}
        </button>
      </form>

      <p className="mt-6 text-center text-sm text-slate-600">
        Đã có tài khoản?{" "}
        <Link href="/login" className="font-semibold text-brand-600 hover:underline">
          Đăng nhập
        </Link>
      </p>
    </div>
  );
}
