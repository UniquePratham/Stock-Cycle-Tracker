import { useEffect, useState } from "react";
import { call } from "./bridge";
import type { Bootstrap } from "./types";
import { Landing } from "./screens/Landing";
import { HowItWorks } from "./screens/HowItWorks";
import { AuthDialog } from "./screens/AuthDialog";
import { Shell } from "./Shell";

/**
 * The root. It owns the session and the current page, and nothing else.
 *
 * Rio renders this bundle inside a Webview, so there is no browser URL to route
 * on. The page lives in state, and the rail is the only thing that changes it.
 */
export function App() {
  const [boot, setBoot] = useState<Bootstrap | null>(null);
  const [bootError, setBootError] = useState<string | null>(null);
  const [authOpen, setAuthOpen] = useState<"signin" | "signup" | null>(null);
  // The signed-out pages. `how` is its own page, not a section on the landing
  // page, so the nav button navigates rather than scrolling.
  const [publicPage, setPublicPage] = useState<"landing" | "how">("landing");

  useEffect(() => {
    call<Bootstrap>("bootstrap")
      .then(setBoot)
      .catch((error: { message: string }) => setBootError(error.message));
  }, []);

  if (bootError) {
    return (
      <div className="empty" style={{ minHeight: "100vh", justifyContent: "center" }}>
        <h3>The app could not start</h3>
        <p>{bootError}</p>
      </div>
    );
  }

  if (!boot) {
    return (
      <div className="empty" style={{ minHeight: "100vh", justifyContent: "center" }}>
        <p>Loading…</p>
      </div>
    );
  }

  if (!boot.user) {
    if (publicPage === "how") {
      return (
        <HowItWorks
          onBack={() => setPublicPage("landing")}
          onSignUp={() => {
            setPublicPage("landing");
            setAuthOpen("signup");
          }}
        />
      );
    }
    return (
      <>
        <Landing
          demoEnabled={boot.demoEnabled}
          onHowItWorks={() => setPublicPage("how")}
          onSignIn={() => setAuthOpen("signin")}
          onSignUp={() => setAuthOpen("signup")}
          onDemo={async () => {
            const result = await call<{ user: Bootstrap["user"] }>("demoLogin");
            setBoot({ ...boot, user: result.user });
          }}
        />
        {authOpen && (
          <AuthDialog
            mode={authOpen}
            avatars={boot.avatars}
            onClose={() => setAuthOpen(null)}
            onSwitch={setAuthOpen}
            onSuccess={(user) => {
              setAuthOpen(null);
              setBoot({ ...boot, user });
            }}
          />
        )}
      </>
    );
  }

  return (
    <Shell
      user={boot.user}
      onSignOut={async () => {
        await call("signout");
        setBoot({ ...boot, user: null });
      }}
    />
  );
}
