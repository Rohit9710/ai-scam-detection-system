import React, { useState } from "react";
import Tesseract from "tesseract.js";

const CHANNELS = [
  { id: "email", label: "✉ Email" }, { id: "sms", label: "💬 SMS" }, { id: "upi", label: "₹ UPI" },
  { id: "link", label: "🔗 Link" }, { id: "image", label: "🖼 Screenshot" },
];
const SAMPLES = {
  email: [
    { tag: "🚨 Fake bank alert", text: "URGENT: Your bank account will be locked in 24 hours. Update your KYC details now at http://secure-kyc-update.com/8823" },
    { tag: "✅ Meeting note", text: "Hi, just confirming our meeting scheduled for Monday at 11:30 AM. Let me know if that works." },
  ],
  sms: [
    { tag: "🚨 Cashback bait", text: "You won Rs 25000 cashback! Claim now bit.ly/verify-now/4471 Offer valid 30 mins only" },
    { tag: "✅ Delivery update", text: "Your order has been delivered. Thank you for shopping with us." },
  ],
  upi: [
    { tag: "🚨 Collect-request trap", text: "You have received a payment request of Rs 5000 from unknown@upi. Approve to receive money at http://upi-refund-portal.com/9012" },
    { tag: "✅ Real payment", text: "You paid Rs 250 to Local Grocery Store via UPI. Thank you." },
  ],
  link: [
    { tag: "🚨 Fake KYC site", text: "http://secure-kyc-update.com/8823" },
    { tag: "✅ Real site", text: "https://www.sbi.co.in" },
  ],
  image: [],
};
const HINTS = {
  link: "Paste a suspicious link (e.g. http://acc0unt-verify.in/login)…",
  image: "Text read from your screenshot appears here — you can edit it before scanning.",
};

export default function ScanForm({ onScan, isScanning }) {
  const [channel, setChannel] = useState("email");
  const [text, setText] = useState("");
  const [ocr, setOcr] = useState("");
  const [preview, setPreview] = useState(null);
  const reading = ocr.startsWith("Reading");

  async function handleFile(e) {
    const f = e.target.files?.[0];
    if (!f) return;
    setPreview(URL.createObjectURL(f)); setOcr("Reading image…"); setText("");
    try {
      const { data } = await Tesseract.recognize(f, "eng", {
        logger: (m) => m.status === "recognizing text" && setOcr(`Reading text… ${Math.round(m.progress * 100)}%`),
      });
      const t = data.text.trim();
      setText(t); setOcr(t ? "" : "No text found in this image.");
    } catch { setOcr("Could not read the image. Try a clearer screenshot."); }
  }

  const submit = () => text.trim() && onScan(text.trim(), channel);

  return (
    <form className="scan-form" onSubmit={(e) => { e.preventDefault(); submit(); }}>
      <div className="channel-tabs" role="tablist">
        {CHANNELS.map((c) => (
          <button type="button" key={c.id} role="tab" aria-selected={channel === c.id}
            className={`channel-tab ${channel === c.id ? "active" : ""}`}
            onClick={() => { setChannel(c.id); setText(""); setOcr(""); setPreview(null); }}>{c.label}</button>
        ))}
      </div>

      {channel === "image" && (
        <label className="dropzone">
          <input type="file" accept="image/*" onChange={handleFile} hidden />
          {preview ? <img src={preview} alt="Uploaded screenshot" /> : <span>📷 Click to upload a screenshot of the message</span>}
          {ocr && <em className={reading ? "ocr-busy" : ""}>{ocr}</em>}
        </label>
      )}

      <div className={`textarea-wrap ${isScanning || reading ? "scanning" : ""}`}>
        <textarea className="scan-textarea" rows={channel === "link" ? 2 : 6} value={text} maxLength={2000}
          placeholder={HINTS[channel] || `Paste a suspicious ${channel.toUpperCase()} message here…`}
          onChange={(e) => setText(e.target.value)}
          onKeyDown={(e) => (e.ctrlKey || e.metaKey) && e.key === "Enter" && submit()} />
        {(isScanning || reading) && <div className="scan-line" />}
      </div>

      <div className="sample-row">
        {SAMPLES[channel].length > 0 && <span className="sample-label">Try one:</span>}
        {SAMPLES[channel].map((s) => (
          <button type="button" key={s.tag} className="sample-chip" onClick={() => setText(s.text)}>{s.tag}</button>
        ))}
        <span className="char-count">Ctrl+Enter to scan · {text.length}/2000</span>
      </div>

      <button type="submit" className="btn-primary btn-wide" disabled={isScanning || reading || !text.trim()}>
        {isScanning ? "Analyzing patterns…" : "Scan for threats →"}
      </button>
    </form>
  );
}
