"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useMemo, useState, type ReactNode } from "react";

const links = [
  { href: "/", label: "Overview" },
  { href: "/store", label: "Commerce" },
  { href: "/updates", label: "Customer Updates" },
  { href: "/ops", label: "Incident Queue" },
  { href: "/admin", label: "Governance" },
  { href: "/observability", label: "Observability" }
];

export function AppShell({ children }: { children: ReactNode }) {
  const pathname = usePathname();
  const [navOpen, setNavOpen] = useState(false);
  const currentLabel = useMemo(
    () => links.find((link) => link.href === pathname)?.label ?? "Overview",
    [pathname]
  );

  return (
    <div className="min-h-screen">
      <header className="sticky top-0 z-30 border-b border-white/70 bg-white/80 backdrop-blur-xl">
        <div className="mx-auto flex max-w-7xl items-center justify-between gap-4 px-6 py-4">
          <div className="flex items-center gap-4">
            <button
              aria-label="Open navigation"
              className="flex h-11 w-11 items-center justify-center rounded-2xl border border-line bg-white text-slate-700 transition hover:border-slate-300 hover:bg-slate-50"
              onClick={() => setNavOpen(true)}
              type="button"
            >
              <svg aria-hidden="true" className="h-5 w-5" fill="none" stroke="currentColor" strokeWidth="1.8" viewBox="0 0 24 24">
                <path d="M4 7h16M4 12h16M4 17h16" strokeLinecap="round" strokeLinejoin="round" />
              </svg>
            </button>
            <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-ink text-sm font-semibold text-white shadow-[0_16px_40px_rgba(15,23,42,0.18)]">
              AS
            </div>
            <div>
              <div className="text-[11px] uppercase tracking-[0.22em] text-slate-500">ASC</div>
              <div className="text-lg font-semibold text-slate-950">Agent Support for Commerce</div>
            </div>
          </div>
          <div className="hidden rounded-full border border-line bg-white px-4 py-2 text-sm font-medium text-slate-700 sm:inline-flex">
            {currentLabel}
          </div>
        </div>
      </header>

      {navOpen ? (
        <div className="fade-in fixed inset-0 z-40 bg-slate-950/22" onClick={() => setNavOpen(false)}>
          <aside
            className="fade-up h-full w-full max-w-xs border-r border-line bg-white p-5 shadow-[0_24px_80px_rgba(15,23,42,0.14)]"
            onClick={(event) => event.stopPropagation()}
          >
            <div className="flex items-center justify-between gap-4">
              <div>
                <div className="text-[11px] uppercase tracking-[0.22em] text-slate-500">ASC</div>
                <div className="mt-1 text-lg font-semibold text-slate-950">Workspace</div>
              </div>
              <button
                aria-label="Close navigation"
                className="flex h-10 w-10 items-center justify-center rounded-2xl border border-line bg-white text-slate-700 transition hover:border-slate-300 hover:bg-slate-50"
                onClick={() => setNavOpen(false)}
                type="button"
              >
                <svg aria-hidden="true" className="h-5 w-5" fill="none" stroke="currentColor" strokeWidth="1.8" viewBox="0 0 24 24">
                  <path d="m6 6 12 12M18 6 6 18" strokeLinecap="round" strokeLinejoin="round" />
                </svg>
              </button>
            </div>

            <nav className="mt-6 grid gap-2 text-sm text-slate-700">
              {links.map((link) => (
                <Link
                  key={link.href}
                  href={link.href}
                  className={`rounded-2xl px-4 py-3 transition ${
                    pathname === link.href
                      ? "bg-ink text-white shadow-[0_12px_30px_rgba(15,23,42,0.16)]"
                      : "bg-white text-slate-700 hover:bg-slate-50"
                  }`}
                  onClick={() => setNavOpen(false)}
                >
                  {link.label}
                </Link>
              ))}
            </nav>
          </aside>
        </div>
      ) : null}

      <main className="mx-auto max-w-7xl px-6 py-8 lg:py-10">{children}</main>
    </div>
  );
}
