import type { ReactNode } from "react";

// Shared shell for Login/Signup/ForgotPassword
export default function AuthLayout({
  title,
  children,
}: {
  title: string;
  children: ReactNode;
}) {
  return (
    <div className="min-h-screen flex justify-center items-center">
      <div className="flex flex-col justify-center bg-troy-clinic px-6 sm:px-12 lg:px-16 py-10 w-full">
        <div className="max-w-xl mx-auto w-full">
          <h1 className="font-display font-light text-5xl tracking-tight text-troy-ink mb-8 text-center">
            {title}
          </h1>
          {children}
        </div>
      </div>
    </div>
  );
}
