import Link from "next/link";

const NAV_ITEMS = [
  { label: "Dashboard", href: "/" },
  { label: "Add repository", href: "/add" },
  { label: "Settings", href: "/settings" },
];

export function Nav() {
  return (
    <header className="sticky top-0 z-10 border-b border-white/10 bg-zinc-950/70 backdrop-blur">
      <div className="mx-auto flex h-14 max-w-6xl items-center justify-between px-6">
        <Link href="/" className="flex items-center gap-2">
          <span className="grid h-7 w-7 place-items-center rounded-md bg-gradient-to-br from-sky-400 to-indigo-500 text-sm font-bold text-zinc-950">
            C
          </span>
          <span className="text-sm font-semibold tracking-tight text-zinc-100">
            CodeAtlas
          </span>
        </Link>
        <nav className="flex items-center gap-1">
          {NAV_ITEMS.map((item) => (
            <Link
              key={item.href}
              href={item.href}
              className="rounded-md px-3 py-1.5 text-sm text-zinc-400 transition hover:bg-white/5 hover:text-zinc-100"
            >
              {item.label}
            </Link>
          ))}
        </nav>
      </div>
    </header>
  );
}
