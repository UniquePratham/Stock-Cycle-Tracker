import { useRef, useState } from "react";
import { call } from "../bridge";
import type { ImportPreview } from "../types";
import { IconDownload, IconUpload, IconWarning } from "../icons";

/**
 * Import and export.
 *
 * The Webview cannot trigger a browser download from Python, so the workbook
 * travels as base64 and is saved here with a Blob.
 */
export function Excel() {
  const [preview, setPreview] = useState<ImportPreview | null>(null);
  const [fileName, setFileName] = useState<string | null>(null);
  const [payload, setPayload] = useState<string | null>(null);
  const [message, setMessage] = useState<{ tone: "error" | "success"; text: string } | null>(null);
  const [busy, setBusy] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);

  const readFile = (file: File) =>
    new Promise<string>((resolve, reject) => {
      const reader = new FileReader();
      reader.onload = () => {
        const result = String(reader.result);
        resolve(result.slice(result.indexOf(",") + 1));
      };
      reader.onerror = () => reject(new Error("The file could not be read."));
      reader.readAsDataURL(file);
    });

  const onPick = async (file: File | undefined) => {
    if (!file) return;
    setMessage(null);
    setBusy(true);
    try {
      const base64 = await readFile(file);
      setPayload(base64);
      setFileName(file.name);
      const result = await call<ImportPreview>("importExcel", { base64 });
      setPreview(result);
    } catch (caught) {
      setMessage({ tone: "error", text: (caught as { message: string }).message });
    } finally {
      setBusy(false);
    }
  };

  const confirmImport = async () => {
    if (!payload) return;
    setBusy(true);
    try {
      const result = await call<{ imported: number }>("confirmImport", { base64: payload });
      setMessage({ tone: "success", text: `Imported ${result.imported} research cycles.` });
      setPreview(null);
      setPayload(null);
      setFileName(null);
    } catch (caught) {
      setMessage({ tone: "error", text: (caught as { message: string }).message });
    } finally {
      setBusy(false);
    }
  };

  const exportWorkbook = async () => {
    setBusy(true);
    try {
      const result = await call<{ filename: string; base64: string; count: number }>("exportExcel");
      const bytes = Uint8Array.from(atob(result.base64), (char) => char.charCodeAt(0));
      const blob = new Blob([bytes], {
        type: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
      });
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = result.filename;
      link.click();
      URL.revokeObjectURL(url);
      setMessage({ tone: "success", text: `Exported ${result.count} cycles.` });
    } catch (caught) {
      setMessage({ tone: "error", text: (caught as { message: string }).message });
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="page">
      <div className="page-head">
        <div>
          <h1>Excel</h1>
          <p>Import research dates in bulk, or export the calculated analysis.</p>
        </div>
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 24 }}>
        <section className="panel" style={{ padding: 24 }}>
          <h3>Import research dates</h3>
          <p style={{ color: "var(--muted)", fontSize: 14, marginTop: 4 }}>
            The sheet needs a "Stock Name" and a "Reference Date" column. Common header variations
            are detected automatically.
          </p>

          <input
            ref={inputRef}
            type="file"
            accept=".xlsx,.xls"
            hidden
            onChange={(event) => void onPick(event.target.files?.[0])}
          />

          <div style={{ display: "flex", gap: 8, marginTop: 20, flexWrap: "wrap" }}>
            <button className="btn" onClick={() => inputRef.current?.click()} disabled={busy}>
              <IconUpload size={16} />
              Choose a file
            </button>
            {fileName && (
              <span style={{ alignSelf: "center", color: "var(--muted)", fontSize: 13 }}>
                {fileName}
              </span>
            )}
          </div>

          {preview && (
            <div style={{ marginTop: 20 }}>
              <p style={{ color: "var(--muted)", fontSize: 13 }}>
                {preview.total} rows · {preview.validCount} ready · {preview.invalidCount} with
                errors
              </p>
              <div className="list" style={{ marginTop: 8 }}>
                {preview.valid.map((row) => (
                  <div
                    key={`${row.stock}-${row.referenceDate}`}
                    className="row"
                    style={{ gridTemplateColumns: "1fr auto", paddingInline: 0 }}
                  >
                    <span>{row.stock}</span>
                    <span className="num" style={{ color: "var(--muted)" }}>
                      {row.referenceDate}
                    </span>
                  </div>
                ))}
              </div>
              {preview.errors.length > 0 && (
                <div className="notice" data-tone="error" style={{ marginTop: 12 }}>
                  <IconWarning size={16} />
                  <span>{preview.errors[0]}</span>
                </div>
              )}
              <button
                className="btn"
                style={{ marginTop: 16 }}
                onClick={() => void confirmImport()}
                disabled={busy || preview.validCount === 0}
              >
                Import {preview.validCount} rows
              </button>
            </div>
          )}
        </section>

        <section className="panel" style={{ padding: 24 }}>
          <h3>Export the analysis</h3>
          <p style={{ color: "var(--muted)", fontSize: 14, marginTop: 4 }}>
            A workbook with every calculated column: prices, price mode, cycle boundaries,
            percentage change and bucket.
          </p>
          <button
            className="btn"
            style={{ marginTop: 20 }}
            onClick={() => void exportWorkbook()}
            disabled={busy}
          >
            <IconDownload size={16} />
            Download report
          </button>

          <hr className="rule" style={{ margin: "24px 0" }} />

          <h3 style={{ fontSize: 15 }}>Column contract</h3>
          <div style={{ display: "flex", flexDirection: "column", gap: 12, marginTop: 12 }}>
            <div>
              <div className="tally-label">Stock columns</div>
              <div style={{ fontSize: 14 }}>Stock Name, Symbol, Ticker, Company, Script</div>
            </div>
            <div>
              <div className="tally-label">Date columns</div>
              <div style={{ fontSize: 14 }}>Reference Date, Anchor Date, Research Date, LD, Date</div>
            </div>
            <div>
              <div className="tally-label">Accepted formats</div>
              <div style={{ fontSize: 14 }}>10-Jan-2014, 2014-01-10, 10/01/2014, 10.01.2014</div>
            </div>
          </div>
        </section>
      </div>

      {message && (
        <div className="notice" data-tone={message.tone} style={{ marginTop: 24 }}>
          <span>{message.text}</span>
        </div>
      )}
    </div>
  );
}
