import { useState } from "react";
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
    <div className="auth-backdrop" onClick={onClose}>
      <div className="glass auth" onClick={(event) => event.stopPropagation()}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start" }}>
          <div>
            <h2>{mode === "signin" ? "Welcome back" : "Create your account"}</h2>
            <p className="auth-sub">
              {mode === "signin"
                ? "Sign in to see your tracked cycles."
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
                <label>Avatar</label>
                <div className="avatars">
                  {avatars.map((avatar) => (
                    <button
                      key={avatar.id}
                      type="button"
                      className="avatar"
                      data-selected={avatarId === avatar.id}
                      onClick={() => setAvatarId(avatar.id)}
                    >
                      <span
                        style={{
                          width: 10,
                          height: 10,
                          borderRadius: 999,
                          background: avatar.color,
                        }}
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
