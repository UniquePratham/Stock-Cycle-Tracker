import { useEffect, useRef, useState } from "react";
import { call } from "../bridge";
import type { Avatar, User } from "../types";
import { IconClose, IconWarning } from "../icons";

/**
 * Sign in and sign up.
 *
 * One panel, not two. The fields validate before the request, so an empty form
 * produces a specific message instead of a round trip.
 */
export function AuthDialog({
  mode,
  avatars,
  onClose,
  onSwitch,
  onSuccess,
}: {
  mode: "signin" | "signup";
  avatars: Avatar[];
  onClose: () => void;
  onSwitch: (mode: "signin" | "signup") => void;
  onSuccess: (user: User) => void;
}) {
  const [identifier, setIdentifier] = useState("");
  const [password, setPassword] = useState("");
  const [fullName, setFullName] = useState("");
  const [username, setUsername] = useState("");
  const [email, setEmail] = useState("");
  const [avatarId, setAvatarId] = useState(avatars[0]?.id ?? "bull_trader");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const panel = useRef<HTMLDivElement>(null);

  // Escape closes the dialog, and focus is kept inside it while it is open.
  // Without this the panel is a visual overlay that a keyboard user can tab
  // straight out of, into the page behind it.
  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        onClose();
        return;
      }
      if (event.key !== "Tab" || !panel.current) return;
      const focusable = panel.current.querySelectorAll<HTMLElement>(
        'button, input, select, textarea, a[href], [tabindex]:not([tabindex="-1"])',
      );
      if (focusable.length === 0) return;
      const first = focusable[0];
      const last = focusable[focusable.length - 1];
      if (event.shiftKey && document.activeElement === first) {
        event.preventDefault();
        last.focus();
      } else if (!event.shiftKey && document.activeElement === last) {
        event.preventDefault();
        first.focus();
      }
    };
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [onClose]);

  const submit = async (event: React.FormEvent) => {
    event.preventDefault();
    setError(null);

    if (mode === "signin") {
      if (!identifier.trim()) return setError("Enter your username or email.");
      if (!password) return setError("Enter your password.");
    } else {
      if (!fullName.trim()) return setError("Enter your display name.");
      if (!username.trim()) return setError("Choose a username.");
      if (!email.trim()) return setError("Enter your email address.");
      if (password.length < 6) return setError("Your password needs at least 6 characters.");
    }

    setBusy(true);
    try {
      const result =
        mode === "signin"
          ? await call<{ user: User }>("signin", { identifier, password })
          : await call<{ user: User }>("signup", {
              fullName,
              username,
              email,
              password,
              avatarId,
            });
      onSuccess(result.user);
    } catch (caught) {
      setError((caught as { message: string }).message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="auth-backdrop" role="presentation" onClick={onClose}>
      {/* A real dialog: Escape closes it, focus is trapped inside, and the
          backdrop is a presentation layer rather than a control. The panel
          stops the click from reaching the backdrop. */}
      <div
        className="glass auth"
        ref={panel}
        role="dialog"
        aria-modal="true"
        aria-labelledby="auth-title"
        onClick={(event) => event.stopPropagation()}
      >
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start" }}>
          <div>
            <h2 id="auth-title">
              {mode === "signin" ? "Sign in" : "Create your account"}
            </h2>
            <p className="auth-sub">
              {mode === "signin"
                ? "Your tracked cycles are waiting."
                : "Your stocks, cycles and alerts stay separate from every other account."}
            </p>
          </div>
          <button className="icon-btn" onClick={onClose} aria-label="Close">
            <IconClose />
          </button>
        </div>

        <form className="auth-form" onSubmit={submit}>
          {mode === "signin" ? (
            <>
              <div className="field">
                <label htmlFor="identifier">Username or email</label>
                <input
                  id="identifier"
                  value={identifier}
                  onChange={(event) => setIdentifier(event.target.value)}
                  autoComplete="username"
                  autoFocus
                />
              </div>
              <div className="field">
                <label htmlFor="password">Password</label>
                <input
                  id="password"
                  type="password"
                  value={password}
                  onChange={(event) => setPassword(event.target.value)}
                  autoComplete="current-password"
                />
              </div>
            </>
          ) : (
            <>
              <div className="field">
                <label htmlFor="fullName">Display name</label>
                <input
                  id="fullName"
                  value={fullName}
                  onChange={(event) => setFullName(event.target.value)}
                  autoFocus
                />
              </div>
              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 12 }}>
                <div className="field">
                  <label htmlFor="username">Username</label>
                  <input
                    id="username"
                    value={username}
                    onChange={(event) => setUsername(event.target.value)}
                    autoComplete="username"
                  />
                </div>
                <div className="field">
                  <label htmlFor="email">Email</label>
                  <input
                    id="email"
                    type="email"
                    value={email}
                    onChange={(event) => setEmail(event.target.value)}
                    autoComplete="email"
                  />
                </div>
              </div>
              <div className="field">
                <label htmlFor="newPassword">Password</label>
                <input
                  id="newPassword"
                  type="password"
                  value={password}
                  onChange={(event) => setPassword(event.target.value)}
                  autoComplete="new-password"
                />
                <span className="hint">At least 6 characters.</span>
              </div>
              <div className="field">
                <label id="avatar-label">Avatar</label>
                <div className="avatars" role="radiogroup" aria-labelledby="avatar-label">
                  {avatars.map((avatar) => (
                    <button
                      key={avatar.id}
                      type="button"
                      className="avatar"
                      role="radio"
                      aria-checked={avatarId === avatar.id}
                      data-selected={avatarId === avatar.id}
                      onClick={() => setAvatarId(avatar.id)}
                    >
                      {/* The avatar's own colour is the identity, not a status
                          dot. Selection is carried by the border and the
                          check, so it survives a colour-blind reader. */}
                      <span
                        className="avatar-swatch"
                        style={{ background: avatar.color }}
                        aria-hidden="true"
                      />
                      {avatar.name}
                    </button>
                  ))}
                </div>
              </div>
            </>
          )}

          {error && (
            <div className="notice" data-tone="error">
              <IconWarning size={16} />
              <span>{error}</span>
            </div>
          )}

          <button className="btn" type="submit" disabled={busy}>
            {busy ? "Working…" : mode === "signin" ? "Sign in" : "Create account"}
          </button>
        </form>

        <div className="auth-switch">
          {mode === "signin" ? "New here?" : "Already have an account?"}
          <button onClick={() => onSwitch(mode === "signin" ? "signup" : "signin")}>
            {mode === "signin" ? "Create an account" : "Sign in"}
          </button>
        </div>
      </div>
    </div>
  );
}
