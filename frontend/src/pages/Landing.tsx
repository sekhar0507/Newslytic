import { Link } from "react-router-dom";

const features = ["AI Summaries", "Multi-language Translation", "Voice Summaries", "Smart Bookmarks"];
const categories = ["Technology", "Business", "Politics", "Sports", "Health", "World"];

export default function Landing() {
  return (
    <div className="min-h-screen bg-[#0A0A0F] text-[#F0EDE8]">
      <header className="max-w-6xl mx-auto px-6 py-6 flex items-center justify-between">
        <h1 className="font-['Bebas_Neue',sans-serif] text-4xl tracking-[8px] text-[#FF6B35]">NEWSLYTIC</h1>
        <nav className="flex gap-4 font-mono text-sm">
          <Link to="/login" className="hover:text-[#FF6B35] transition-colors">Login</Link>
          <Link to="/register" className="hover:text-[#FF6B35] transition-colors">Register</Link>
        </nav>
      </header>

      <main className="max-w-6xl mx-auto px-6 pb-20">
        <section className="py-20 text-center">
          <h2 className="text-5xl md:text-7xl font-['Bebas_Neue',sans-serif] tracking-[4px] mb-4">Your AI-Powered News Companion</h2>
          <p className="font-mono text-[#888] max-w-2xl mx-auto">Stay updated with personalized, translated, and spoken summaries across world and local coverage.</p>
          <Link to="/register" className="inline-block mt-8 bg-[#FF6B35] text-[#0A0A0F] px-6 py-3 font-['Bebas_Neue',sans-serif] tracking-[3px] hover:bg-[#FF9F1C] transition-colors">Get Started</Link>
        </section>

        <section className="grid md:grid-cols-4 gap-4 mb-16">
          {features.map((feature) => (
            <div key={feature} className="bg-[#111118] border border-[#1A1A2E] p-4 hover:border-[#FF6B35] transition-colors">
              <p className="font-mono text-sm">{feature}</p>
            </div>
          ))}
        </section>

        <section>
          <h3 className="font-['Bebas_Neue',sans-serif] text-3xl tracking-[3px] mb-4">Categories Preview</h3>
          <div className="flex flex-wrap gap-2">
            {categories.map((cat) => (
              <span key={cat} className="border border-[#333] px-3 py-1 font-mono text-xs text-[#bbb]">{cat}</span>
            ))}
          </div>
        </section>
      </main>
    </div>
  );
}
