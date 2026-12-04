"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

import TeamBadge from "./TeamBadge";

const LINKS = [
  { href: "/profile", label: "Profile" },
  { href: "/jobs/new", label: "New job" },
  { href: "/jobs", label: "Jobs" },
  { href: "/compare", label: "Compare" },
];

export default function Header() {
  const pathname = usePathname();
  const isActive = (href: string) =>
    href === "/jobs" ? pathname === "/jobs" || (pathname.startsWith("/jobs/") && pathname !== "/jobs/new") : pathname.startsWith(href);
  return (
    <header className="header">
      <Link href="/" className="brand">
        Offer Ready
      </Link>
      <nav className="nav">
        {LINKS.map((link) => (
          <Link key={link.href} href={link.href} className={isActive(link.href) ? "active" : ""}>
            {link.label}
          </Link>
        ))}
      </nav>
      <TeamBadge />
    </header>
  );
}
