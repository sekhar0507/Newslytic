import { FormEvent, useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { authApi, INDIAN_STATES, SUPPORTED_LANGUAGES } from "../api/client";

const categories = ["technology", "business", "politics", "sports", "health", "science", "entertainment", "world"];

export default function Register() {
  const navigate = useNavigate();
  const [form, setForm] = useState({
    name: "",
    username: "",
    email: "",
    password: "",
    preferred_categories: ["world", "technology"],
    preferred_language: "en",
    state: "",
    city: "",
    location_state: "",
    location_country: "India",
    otp: "",
  });
  const [usernameAvailable, setUsernameAvailable] = useState<boolean | null>(null);
  const [otpSent, setOtpSent] = useState(false);
  const [otpTicket, setOtpTicket] = useState("");
  const [timer, setTimer] = useState(0);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!form.username || form.username.length < 3) {
      setUsernameAvailable(null);
      return;
    }
    const id = setTimeout(async () => {
      try {
        const res = await authApi.checkUsername(form.username);
        setUsernameAvailable(res.available);
      } catch {
        setUsernameAvailable(null);
      }
    }, 350);
    return () => clearTimeout(id);
  }, [form.username]);

  useEffect(() => {
    if (!timer) return;
    const id = setInterval(() => setTimer((t) => (t > 0 ? t - 1 : 0)), 1000);
    return () => clearInterval(id);
  }, [timer]);

  const toggleCategory = (cat: string) => {
    setForm((f) => ({
      ...f,
      preferred_categories: f.preferred_categories.includes(cat)
        ? f.preferred_categories.filter((c) => c !== cat)
        : [...f.preferred_categories, cat],
    }));
  };

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      if (!otpSent) {
        const response = await authApi.sendOtp(form.email);
        setOtpSent(true);
        setTimer(response.expires_in_seconds);
      } else if (!otpTicket) {
        const verify = await authApi.verifyOtp(form.email, form.otp);
        setOtpTicket(verify.otp_ticket);
      } else {
        await authApi.register({ ...form, otp_ticket: otpTicket });
        navigate("/login");
      }
    } catch (err: any) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#0A0A0F] p-4 flex items-center justify-center">
      <form onSubmit={handleSubmit} className="w-full max-w-lg space-y-3">
        <h2 className="font-['Bebas_Neue',sans-serif] text-4xl tracking-[6px] text-[#FF6B35]">CREATE ACCOUNT</h2>
        <input className="w-full p-3 bg-[#111118] border border-[#222]" placeholder="Full name" value={form.name} onChange={(e) => setForm((f) => ({ ...f, name: e.target.value }))} required />
        <input className="w-full p-3 bg-[#111118] border border-[#222]" placeholder="Username" value={form.username} onChange={(e) => setForm((f) => ({ ...f, username: e.target.value }))} required />
        {usernameAvailable === false && <p className="text-xs text-red-400 font-mono">Username already taken</p>}
        {usernameAvailable === true && <p className="text-xs text-green-400 font-mono">Username available</p>}
        <input className="w-full p-3 bg-[#111118] border border-[#222]" type="email" placeholder="Email" value={form.email} onChange={(e) => setForm((f) => ({ ...f, email: e.target.value }))} required />
        <input className="w-full p-3 bg-[#111118] border border-[#222]" type="password" placeholder="Password" value={form.password} onChange={(e) => setForm((f) => ({ ...f, password: e.target.value }))} required />
        <select className="w-full p-3 bg-[#111118] border border-[#222]" value={form.state} onChange={(e) => setForm((f) => ({ ...f, state: e.target.value, location_state: e.target.value }))}>
          <option value="">Select state</option>
          {INDIAN_STATES.map((s) => <option key={s} value={s}>{s}</option>)}
        </select>
        <input className="w-full p-3 bg-[#111118] border border-[#222]" placeholder="City" value={form.city} onChange={(e) => setForm((f) => ({ ...f, city: e.target.value }))} />
        <select className="w-full p-3 bg-[#111118] border border-[#222]" value={form.preferred_language} onChange={(e) => setForm((f) => ({ ...f, preferred_language: e.target.value }))}>
          {SUPPORTED_LANGUAGES.map((l) => <option key={l.code} value={l.code}>{l.label}</option>)}
        </select>
        <div className="flex flex-wrap gap-2">
          {categories.map((cat) => (
            <button key={cat} type="button" onClick={() => toggleCategory(cat)} className={`px-3 py-1 text-xs font-mono border ${form.preferred_categories.includes(cat) ? "border-[#FF6B35]" : "border-[#333]"}`}>
              {cat}
            </button>
          ))}
        </div>
        {otpSent && (
          <>
            <input className="w-full p-3 bg-[#111118] border border-[#222]" placeholder="Enter OTP" value={form.otp} onChange={(e) => setForm((f) => ({ ...f, otp: e.target.value }))} />
            <p className="text-xs text-[#888] font-mono">{timer > 0 ? `OTP expires in ${timer}s` : "OTP expired. Submit to resend."}</p>
          </>
        )}
        {error && <p className="text-red-400 text-sm font-mono">{error}</p>}
        <button disabled={loading || usernameAvailable === false} className="w-full p-3 bg-[#FF6B35] text-black font-['Bebas_Neue',sans-serif] tracking-[3px]">
          {loading ? "..." : !otpSent ? "SEND OTP" : !otpTicket ? "VERIFY OTP" : "REGISTER"}
        </button>
        <p className="text-center text-xs text-[#888] font-mono">Already have an account? <Link to="/login" className="text-[#FF6B35]">Login</Link></p>
      </form>
    </div>
  );
}
