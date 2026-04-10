import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { authApi, INDIAN_STATES, SUPPORTED_LANGUAGES } from "../api/client";
import { useAuth } from "../hooks/useAuth";
import { usePreferences } from "../hooks/usePreferences";

const CATEGORIES = ["technology","business","politics","sports","health","science","entertainment","world"];
export default function Settings() {
  const { user, refresh } = useAuth();
  const { setLanguage: setPreferredLanguage, theme, toggleTheme } = usePreferences();
  const navigate = useNavigate();
  const [categories, setCategories] = useState<string[]>(user?.preferred_categories ?? []);
  const [language, setLanguage] = useState(user?.preferred_language ?? "en");
  const [locationState, setLocationState] = useState(user?.location_state ?? "");
  const [city, setCity] = useState(user?.city ?? "");
  const [state, setState] = useState(user?.state ?? user?.location_state ?? "");
  const [detectingLocation, setDetectingLocation] = useState(false);
  const [saving, setSaving] = useState(false);
  const [success, setSuccess] = useState(false);
  const [oldPassword, setOldPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [passwordMsg, setPasswordMsg] = useState("");

  const toggleCat = (cat: string) =>
    setCategories(prev => prev.includes(cat) ? prev.filter(c => c !== cat) : [...prev, cat]);

  const detectLocation = () => {
    setDetectingLocation(true);
    navigator.geolocation?.getCurrentPosition(
      async (pos) => {
        try {
          const res = await fetch(`https://nominatim.openstreetmap.org/reverse?lat=${pos.coords.latitude}&lon=${pos.coords.longitude}&format=json`);
          const data = await res.json();
          const state = data.address?.state || "";
          const matched = INDIAN_STATES.find(s => state.toLowerCase().includes(s.toLowerCase())) || "Other";
          setLocationState(matched);
          setState(matched);
        } catch {}
        setDetectingLocation(false);
      },
      () => setDetectingLocation(false)
    );
  };

  const save = async () => {
    setSaving(true); setSuccess(false);
    try {
      await authApi.updatePreferences({
        preferred_categories: categories,
        preferred_language: language,
        state,
        city,
        location_state: locationState,
      });
      setPreferredLanguage(language);
      await refresh();
      setSuccess(true);
      setTimeout(() => setSuccess(false), 2500);
    } catch (e) { console.error(e); }
    finally { setSaving(false); }
  };

  const sectionLabel = { fontFamily: "monospace", fontSize: "10px", letterSpacing: "3px", color: "#555", display: "block", marginBottom: "12px" };
  const optBtn = (active: boolean) => ({
    padding: "8px 16px", border: `1px solid ${active ? "#FF6B35" : "#222"}`,
    color: active ? "#FF6B35" : "#444", background: active ? "#FF6B3515" : "transparent",
    fontFamily: "monospace", fontSize: "11px", letterSpacing: "1px", cursor: "pointer",
    transition: "all 0.2s",
  });

  return (
    <div className="min-h-screen" style={{ background: "#0A0A0F", color: "#F0EDE8",
      backgroundImage: "linear-gradient(rgba(255,107,53,0.02) 1px,transparent 1px),linear-gradient(90deg,rgba(255,107,53,0.02) 1px,transparent 1px)",
      backgroundSize: "60px 60px" }}>

      <div style={{ position: "sticky", top: 0, zIndex: 50, background: "rgba(10,10,15,0.97)", borderBottom: "1px solid #1A1A2E", padding: "12px 24px", display: "flex", alignItems: "center", gap: "16px" }}>
        <button onClick={() => navigate(-1)} style={{ fontFamily: "monospace", fontSize: "11px", color: "#555", background: "none", border: "none", cursor: "pointer", letterSpacing: "2px" }}
          className="hover:text-[#FF6B35] transition-colors">← BACK</button>
        <span style={{ fontFamily: "'Bebas Neue',sans-serif", fontSize: "22px", letterSpacing: "6px",
          background: "linear-gradient(135deg,#FF6B35,#FF9F1C)", WebkitBackgroundClip: "text", WebkitTextFillColor: "transparent" }}>
          NEWSLYTIC
        </span>
      </div>

      <div className="max-w-2xl mx-auto px-6 py-12">
        <h2 style={{ fontFamily: "'Bebas Neue',sans-serif", fontSize: "42px", letterSpacing: "4px", marginBottom: "4px" }}>SETTINGS</h2>
        <p style={{ fontFamily: "monospace", fontSize: "11px", color: "#444", letterSpacing: "2px", marginBottom: "40px" }}>PERSONALISE YOUR NEWS EXPERIENCE</p>

        {/* Account info */}
        {user && (
          <div style={{ background: "#111118", border: "1px solid #1A1A2E", padding: "20px", marginBottom: "32px" }}>
            <span style={sectionLabel}>ACCOUNT</span>
            <p style={{ fontFamily: "monospace", fontSize: "14px", color: "#888" }}>{user.name}</p>
            <p style={{ fontFamily: "monospace", fontSize: "12px", color: "#555" }}>{user.email}</p>
          </div>
        )}

        {/* Location */}
        <div style={{ marginBottom: "32px" }}>
          <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: "12px" }}>
            <span style={sectionLabel}>📍 YOUR LOCATION (FOR LOCAL NEWS)</span>
            <button onClick={detectLocation} disabled={detectingLocation}
              style={{ fontFamily: "monospace", fontSize: "10px", color: "#FF6B35", background: "none", border: "none", cursor: "pointer", letterSpacing: "1px", opacity: detectingLocation ? 0.4 : 1 }}>
              {detectingLocation ? "DETECTING..." : "⊕ AUTO-DETECT"}
            </button>
          </div>
          <select value={locationState} onChange={e => setLocationState(e.target.value)}
            className="w-full outline-none focus:border-[#FF6B35]"
            style={{ background: "#111118", border: "1px solid #222", color: "#F0EDE8", padding: "12px", fontFamily: "monospace", fontSize: "12px" }}>
            <option value="">SELECT YOUR STATE</option>
            {INDIAN_STATES.map(s => <option key={s} value={s}>{s}</option>)}
          </select>
          {locationState && (
            <p style={{ fontFamily: "monospace", fontSize: "10px", color: "#FF6B35", marginTop: "6px" }}>
              ✓ Local news will be fetched for {locationState}
            </p>
          )}
          <input value={city} onChange={(e) => setCity(e.target.value)} placeholder="City"
            className="w-full mt-3 outline-none focus:border-[#FF6B35]"
            style={{ background: "#111118", border: "1px solid #222", color: "#F0EDE8", padding: "12px", fontFamily: "monospace", fontSize: "12px" }} />
        </div>

        {/* Categories */}
        <div style={{ marginBottom: "32px" }}>
          <span style={sectionLabel}>PREFERRED CATEGORIES</span>
          <div className="flex flex-wrap gap-2">
            {CATEGORIES.map(cat => (
              <button key={cat} onClick={() => toggleCat(cat)} style={optBtn(categories.includes(cat))}>
                {cat.toUpperCase()}
              </button>
            ))}
          </div>
          <p style={{ fontFamily: "monospace", fontSize: "10px", color: "#333", marginTop: "8px", letterSpacing: "1px" }}>
            {categories.length} selected
          </p>
        </div>

        {/* Language */}
        <div style={{ marginBottom: "40px" }}>
          <span style={sectionLabel}>PREFERRED LANGUAGE</span>
          <div className="flex flex-wrap gap-2">
            {SUPPORTED_LANGUAGES.map(l => (
              <button key={l.code} onClick={() => setLanguage(l.code)} style={optBtn(language === l.code)}>
                {l.label.toUpperCase()}
              </button>
            ))}
          </div>
        </div>

        <div style={{ marginBottom: "40px" }}>
          <span style={sectionLabel}>THEME</span>
          <button onClick={toggleTheme} style={optBtn(true)}>
            {theme === "dark" ? "SWITCH TO LIGHT" : "SWITCH TO DARK"}
          </button>
        </div>

        <div style={{ marginBottom: "40px" }}>
          <span style={sectionLabel}>CHANGE PASSWORD</span>
          <input type="password" value={oldPassword} onChange={(e) => setOldPassword(e.target.value)} placeholder="Old password"
            className="w-full outline-none focus:border-[#FF6B35]"
            style={{ background: "#111118", border: "1px solid #222", color: "#F0EDE8", padding: "12px", fontFamily: "monospace", fontSize: "12px", marginBottom: "8px" }} />
          <input type="password" value={newPassword} onChange={(e) => setNewPassword(e.target.value)} placeholder="New password"
            className="w-full outline-none focus:border-[#FF6B35]"
            style={{ background: "#111118", border: "1px solid #222", color: "#F0EDE8", padding: "12px", fontFamily: "monospace", fontSize: "12px" }} />
          <button onClick={async () => {
            try {
              const res = await authApi.changePassword(oldPassword, newPassword);
              setPasswordMsg(res.message);
              setOldPassword("");
              setNewPassword("");
            } catch (e: any) {
              setPasswordMsg(e.message);
            }
          }} style={{ ...optBtn(true), marginTop: "8px" }}>UPDATE PASSWORD</button>
          {!!passwordMsg && <p style={{ fontFamily: "monospace", fontSize: "11px", color: "#888", marginTop: "8px" }}>{passwordMsg}</p>}
        </div>

        {/* Save */}
        <button onClick={save} disabled={saving}
          className="w-full hover:bg-[#FF9F1C] transition-colors disabled:opacity-50"
          style={{ background: "#FF6B35", color: "#0A0A0F", padding: "16px", fontFamily: "'Bebas Neue',sans-serif", letterSpacing: "5px", fontSize: "18px", border: "none", cursor: "pointer" }}>
          {saving ? "SAVING..." : success ? "✓ SAVED!" : "SAVE PREFERENCES"}
        </button>
      </div>
    </div>
  );
}
