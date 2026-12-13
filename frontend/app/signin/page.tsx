import Link from "next/link";

import { AdminSignIn } from "../../components/admin-sign-in";
import { SignInForm } from "../../components/sign-in-form";
import { safeNext } from "../../lib/next-path";
import { appleSignInEnabled, firebasePublicConfig } from "../../lib/public-config";

export const dynamic = "force-dynamic";

export default async function SignInPage({
  searchParams,
}: {
  searchParams: Promise<{ next?: string }>;
}) {
  const params = await searchParams;
  const config = firebasePublicConfig();
  return (
    <main className="mx-auto flex min-h-dvh max-w-lg flex-col justify-center gap-6 px-6">
      <Link className="text-sm font-semibold" href="/">
        Thankses
      </Link>
      <h1 className="text-3xl font-semibold tracking-tight">Sign in to continue</h1>
      {config ? (
        <SignInForm
          config={config}
          appleEnabled={appleSignInEnabled()}
          mode="start"
          nextPath={safeNext(params.next ?? null)}
        />
      ) : (
        <p className="text-sm text-mute">Google and email sign-in are not configured on this server.</p>
      )}
      <AdminSignIn nextPath={safeNext(params.next ?? null)} variant="page" />
    </main>
  );
}
