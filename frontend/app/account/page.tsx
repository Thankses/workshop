import Link from "next/link";

import { AccountPanel } from "../../components/account-panel";

export const dynamic = "force-dynamic";

export default function AccountPage() {
  return (
    <main className="mx-auto flex min-h-dvh max-w-lg flex-col gap-6 px-6 py-16">
      <Link className="text-sm font-semibold" href="/">
        Thankses
      </Link>
      <h1 className="text-3xl font-semibold tracking-tight">Account</h1>
      <AccountPanel />
    </main>
  );
}
