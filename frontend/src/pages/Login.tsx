import { useEffect, useState, FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../hooks/useAuth";
import { authApi } from "../api/client";

export default function Login() {
  const { loginWithOtp } = useAuth();
  const navigate = useNavigate();
  const [form, setForm] = useState({ email: "", password: "", otp: "" });
  const [otpSent, setOtpSent] = useState(false);
  const [timer, setTimer] = useState(0);
  const [otpTicket, setOtpTicket] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!timer) return;
    const id = setInterval(() => setTimer((t) => (t > 0 ? t - 1 : 0)), 1000);
    return () => clearInterval(id);
  }, [timer]);

  const sendOtp = async () => {
    if (!form.email) return;
    setError("");
    const response = await authApi.sendOtp(form.email);
    setOtpSent(true);
    setTimer(response.expires_in_seconds);
  };

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError(""); setLoading(true);
    try {
      if (!otpSent) {
        await sendOtp();
      } else if (!otpTicket) {
        const otpRes = await authApi.verifyOtp(form.email, form.otp);
        setOtpTicket(otpRes.otp_ticket);
      } else {
        await loginWithOtp(form.email, form.password, otpTicket);
        navigate("/dashboard");
      }
    } catch (err: any) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#0A0A0F] flex items-center justify-center p-4"
      style={{ backgroundImage: "linear-gradient(rgba(255,107,53,0.03) 1px,transparent 1px),linear-gradient(90deg,rgba(255,107,53,0.03) 1px,transparent 1px)", backgroundSize: "60px 60px" }}>
      <div className="w-full max-w-md">
        <div className="text-center mb-8">
          <h1 className="text-5xl tracking-[8px]" style={{ fontFamily: "'Bebas Neue',sans-serif", background: "linear-gradient(135deg,#FF6B35,#FF9F1C)", WebkitBackgroundClip: "text", WebkitTextFillColor: "transparent" }}>
            NEWSLYTIC
          </h1>
          <p style={{ fontFamily: "monospace", fontSize: "11px", letterSpacing: "3px", color: "#444", marginTop: "4px" }}>AI-POWERED NEWS DIGEST</p>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          <input type="email" placeholder="EMAIL" value={form.email}
            onChange={e => setForm(f => ({ ...f, email: e.target.value }))} required
            className="w-full bg-[#111118] border border-[#222] text-[#F0EDE8] p-3 outline-none focus:border-[#FF6B35]"
            style={{ fontFamily: "monospace", fontSize: "13px", letterSpacing: "1px" }} />
          <input type="password" placeholder="PASSWORD" value={form.password}
            onChange={e => setForm(f => ({ ...f, password: e.target.value }))} required
            className="w-full bg-[#111118] border border-[#222] text-[#F0EDE8] p-3 outline-none focus:border-[#FF6B35]"
            style={{ fontFamily: "monospace", fontSize: "13px", letterSpacing: "1px" }} />

          {otpSent && (
            <>
              <input placeholder="ENTER OTP" value={form.otp}
                onChange={e => setForm(f => ({ ...f, otp: e.target.value.replace(/\D/g, "").slice(0, 6) }))}
                className="w-full bg-[#111118] border border-[#222] text-[#F0EDE8] p-3 outline-none focus:border-[#FF6B35]"
                style={{ fontFamily: "monospace", fontSize: "13px", letterSpacing: "2px" }} />
              <div className="flex items-center justify-between text-xs font-mono text-[#777]">
                <span>{timer > 0 ? `OTP expires in ${timer}s` : "OTP expired"}</span>
                <button type="button" disabled={timer > 0} onClick={sendOtp} className="text-[#FF6B35] disabled:opacity-40">
                  Resend OTP
                </button>
              </div>
            </>
          )}

          {error && <p style={{ fontFamily: "monospace", fontSize: "12px", color: "#E63946" }}>{error}</p>}

          <button type="submit" disabled={loading}
            className="w-full bg-[#FF6B35] text-[#0A0A0F] py-3 hover:bg-[#FF9F1C] transition-colors disabled:opacity-50"
            style={{ fontFamily: "'Bebas Neue',sans-serif", letterSpacing: "4px", fontSize: "18px" }}>
            {loading ? "..." : !otpSent ? "SEND OTP" : !otpTicket ? "VERIFY OTP" : "SIGN IN"}
          </button>
          <p className="font-mono text-xs text-[#777] text-center">
            New user? <Link to="/register" className="text-[#FF6B35]">Create account</Link>
          </p>
        </form>
      </div>
    </div>
  );
}
