import { useEffect, useState } from "react";
import { call } from "../bridge";

type Watchlist = { id: number; name: string; isPrimary: boolean };

/**
 * The watchlist switcher.
 *
 * The backend has supported multiple watchlists since the fork merged, but the
 * UI only ever showed the primary one. This surfaces them: a tab per list, and
 * a control to add one.
 */
export function WatchlistBar({
  activeId,
  onSelect,
}: {
  activeId: number | null;
  onSelect: (id: number | null) => void;
}) {
  const [lists, setLists] = useState<Watchlist[]>([]);
  const [adding, setAdding] = useState(false);
  const [name, setName] = useState("");
  const [error, setError] = useState<string | null>(null);

  const load = () => {
    call<{ watchlists: Watchlist[] }>("watchlists")
      .then((r) => setLists(r.watchlists ?? []))
      .catch(() => setLists([]));
  };

  useEffect(load, []);

  const create = async () => {
    const trimmed = name.trim();
    if (!trimmed) return;
    try {
      await call("createWatchlist", { name: trimmed });
      setName("");
      setAdding(false);
      setError(null);
      load();
    } catch (caught) {
      setError((caught as { message: string }).message);
    }
  };

  if (lists.length === 0) return null;

  return (
    <div className="wl-bar">
      <button
        className="wl-tab"
        data-active={activeId === null}
        onClick={() => onSelect(null)}
      >
        All cycles
      </button>

      {lists.map((list) => (
        <button
          key={list.id}
          className="wl-tab"
          data-active={activeId === list.id}
          onClick={() => onSelect(list.id)}
        >
          {list.name}
        </button>
      ))}

      {adding ? (
        <span className="wl-add">
          <input
            autoFocus
            value={name}
            onChange={(event) => setName(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === "Enter") void create();
              if (event.key === "Escape") {
                setAdding(false);
                setName("");
              }
            }}
            placeholder="List name"
            aria-label="New watchlist name"
          />
          <button className="btn btn-quiet" onClick={() => void create()}>
            Add
          </button>
        </span>
      ) : (
        <button className="wl-tab wl-new" onClick={() => setAdding(true)} aria-label="New watchlist">
          + List
        </button>
      )}

      {error ? <span className="wl-error">{error}</span> : null}
    </div>
  );
}
