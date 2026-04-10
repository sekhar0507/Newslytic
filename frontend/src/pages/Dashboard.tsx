import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { newsApi, type FeedItem } from "../api/client";
import { useAuth } from "../hooks/useAuth";
import { usePreferences } from "../hooks/usePreferences";
import NewsCard from "../components/NewsCard";

const CATEGORIES = ["All","technology","business","politics","sports","health","science","entertainment","world"];
const CAT_ICONS: Record<string,string> = {
  All:"◈", technology:"⚡", business:"📈", politics:"🏛", sports:"🏆",
  health:"💊", science:"🔬", entertainment:"🎬", world:"🌍",
};

export default function Dashboard() {
  const { user, logout } = useAuth();
  const { language, toggleTheme, theme } = usePreferences();
  const navigate = useNavigate();
  const [activeTab, setActiveTab] = useState<"local" | "world">("local");
  const [worldFeed, setWorldFeed] = useState<FeedItem[]>([]);
  const [localFeed, setLocalFeed] = useState<FeedItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [localLoading, setLocalLoading] = useState(false);
  const [error, setError] = useState("");
  const [activeCategory, setActiveCategory] = useState("All");
  const [search, setSearch] = useState("");

  const hasLocation = !!user?.location_state;

  useEffect(() => {
    if (!user) return;
    // Always load world feed
    newsApi.getFeed(user.user_id, 50, language)
      .then(setWorldFeed)
      .catch(e => setError(e.message))
      .finally(() => setLoading(false));

    // Load local feed if user has location
    if (hasLocation) {
      setLocalLoading(true);
      newsApi.getLocalFeed(user.user_id, 30, language)
        .then(setLocalFeed)
        .catch(() => setLocalFeed([]))
        .finally(() => setLocalLoading(false));
    } else {
      setActiveTab("world");
    }
  }, [user, language]);

  const currentFeed = activeTab === "local" ? localFeed : worldFeed;
  const currentLoading = activeTab === "local" ? localLoading : loading;

  const filtered = currentFeed.filter(item => {
    const matchCat = activeCategory === "All" || item.article.category === activeCategory;
    const matchSearch = !search || item.article.title.toLowerCase().includes(search.toLowerCase());
    return matchCat && matchSearch;
  });

  const headerStyle = {
    position: "sticky" as const, top: 0, zIndex: 50,
    background: "rgba(10,10,15,0.97)", backdropFilter: "blur(20px)",
    borderBottom: "2px solid #FF6B35",
  };

  return (
    <div className="min-h-screen" style={{ background: "#0A0A0F", color: "#F0EDE8",
      backgroundImage: "linear-gradient(rgba(255,107,53,0.02) 1px,transparent 1px),linear-gradient(90deg,rgba(255,107,53,0.02) 1px,transparent 1px)",
      backgroundSize: "60px 60px" }}>

      {/* Header */}
      <header style={headerStyle}>
        <div className="max-w-7xl mx-auto px-6 py-3 flex items-center gap-4">
          <div>
            <h1 style={{ fontFamily: "'Bebas Neue',sans-serif", fontSize: "clamp(24px,3vw,36px)", letterSpacing: "6px",
              background: "linear-gradient(135deg,#FF6B35,#FF9F1C)", WebkitBackgroundClip: "text", WebkitTextFillColor: "transparent" }}>
              NEWSLYTIC
            </h1>
          </div>
          <div className="flex-1" />
          {user?.location_state && (
            <span style={{ fontFamily: "monospace", fontSize: "11px", color: "#FF6B35", letterSpacing: "1px" }}>
              📍 {user.location_state}
            </span>
          )}
          <span style={{ fontFamily: "monospace", fontSize: "11px", color: "#444", letterSpacing: "1px" }} className="hidden md:block">
            {new Date().toLocaleDateString("en-US", { weekday: "long", month: "long", day: "numeric" })}
          </span>
          <span style={{ background: "#E63946", color: "#fff", fontFamily: "monospace", fontSize: "10px", letterSpacing: "2px", padding: "4px 10px", display: "flex", alignItems: "center", gap: "6px" }}>
            <span style={{ width: 6, height: 6, background: "#fff", borderRadius: "50%", display: "inline-block", animation: "pulse 1s infinite" }} />
            LIVE
          </span>
          <button onClick={() => navigate("/settings")}
            style={{ fontFamily: "monospace", fontSize: "11px", color: "#555", letterSpacing: "2px", background: "none", border: "none", cursor: "pointer" }}
            className="hover:text-[#F0EDE8] transition-colors">⚙ SETTINGS</button>
          <button onClick={toggleTheme}
            style={{ fontFamily: "monospace", fontSize: "11px", color: "#555", letterSpacing: "2px", background: "none", border: "none", cursor: "pointer" }}
            className="hover:text-[#F0EDE8] transition-colors">{theme === "dark" ? "☀ LIGHT" : "🌙 DARK"}</button>
          <button onClick={() => { logout(); navigate("/login"); }}
            style={{ fontFamily: "monospace", fontSize: "11px", color: "#555", letterSpacing: "2px", background: "none", border: "none", cursor: "pointer" }}
            className="hover:text-[#E63946] transition-colors">LOGOUT</button>
        </div>

        {/* LOCAL / WORLD TABS */}
        <div className="max-w-7xl mx-auto px-6 flex gap-0 border-b border-[#111]">
          {hasLocation && (
            <button onClick={() => setActiveTab("local")}
              style={{
                fontFamily: "'Bebas Neue',sans-serif", letterSpacing: "3px", fontSize: "15px",
                padding: "12px 24px", background: "none", border: "none", cursor: "pointer",
                borderBottom: activeTab === "local" ? "3px solid #FF6B35" : "3px solid transparent",
                color: activeTab === "local" ? "#FF6B35" : "#444",
                transition: "all 0.2s",
              }}>
              📍 LOCAL — {user?.location_state?.toUpperCase()}
            </button>
          )}
          <button onClick={() => setActiveTab("world")}
            style={{
              fontFamily: "'Bebas Neue',sans-serif", letterSpacing: "3px", fontSize: "15px",
              padding: "12px 24px", background: "none", border: "none", cursor: "pointer",
              borderBottom: activeTab === "world" ? "3px solid #4361EE" : "3px solid transparent",
              color: activeTab === "world" ? "#4361EE" : "#444",
              transition: "all 0.2s",
            }}>
            🌍 WORLD NEWS
          </button>
        </div>

        {/* Search + Stats */}
        <div className="max-w-7xl mx-auto px-6 py-2 flex gap-3 items-center" style={{ background: "#0A0A0F" }}>
          <div className="relative flex-1">
            <span style={{ position: "absolute", left: "12px", top: "50%", transform: "translateY(-50%)", color: "#444", fontFamily: "monospace" }}>⌕</span>
            <input value={search} onChange={e => setSearch(e.target.value)}
              placeholder="SEARCH STORIES..."
              className="w-full focus:border-[#FF6B35] outline-none"
              style={{ background: "#111118", border: "2px solid #222", color: "#F0EDE8", padding: "10px 16px 10px 36px", fontFamily: "monospace", fontSize: "12px", letterSpacing: "1px" }} />
          </div>
          <span style={{ fontFamily: "monospace", fontSize: "11px", color: "#444" }}>
            SHOWING: <span style={{ color: "#FF6B35" }}>{filtered.length}</span>
          </span>
        </div>

        {/* Category tabs */}
        <div className="flex overflow-x-auto max-w-7xl mx-auto px-6" style={{ borderTop: "1px solid #111" }}>
          {CATEGORIES.map(cat => (
            <button key={cat} onClick={() => setActiveCategory(cat)}
              style={{
                fontFamily: "'Bebas Neue',sans-serif", fontSize: "13px", letterSpacing: "2px",
                padding: "12px 16px", background: "none", border: "none", cursor: "pointer",
                whiteSpace: "nowrap", transition: "all 0.2s",
                borderBottom: activeCategory === cat ? "3px solid #FF6B35" : "3px solid transparent",
                color: activeCategory === cat ? "#FF6B35" : "#444",
              }}>
              {CAT_ICONS[cat]} {cat.toUpperCase()}
            </button>
          ))}
        </div>
      </header>

      {/* Main */}
      <main className="max-w-7xl mx-auto px-6 py-8">

        {/* Location prompt if not set */}
        {!hasLocation && activeTab === "local" && (
          <div style={{ border: "1px solid #FF6B35", background: "#FF6B3510", padding: "20px", marginBottom: "24px", fontFamily: "monospace" }}>
            <p style={{ color: "#FF6B35", fontSize: "13px", letterSpacing: "1px" }}>
              📍 No location set — <button onClick={() => navigate("/settings")} style={{ color: "#FF9F1C", textDecoration: "underline", background: "none", border: "none", cursor: "pointer" }}>go to Settings</button> to set your state and get local news!
            </p>
          </div>
        )}

        {currentLoading && (
          <div className="flex justify-center items-center h-64" style={{ fontFamily: "monospace", color: "#444", letterSpacing: "4px", animation: "pulse 1s infinite" }}>
            {activeTab === "local" ? `LOADING ${user?.location_state?.toUpperCase()} NEWS...` : "LOADING WORLD NEWS..."}
          </div>
        )}

        {error && (
          <div style={{ border: "1px solid #E63946", background: "#E6394615", padding: "16px", fontFamily: "monospace", color: "#E63946", fontSize: "13px" }}>
            ERROR: {error}
          </div>
        )}

        {!currentLoading && !error && filtered.length === 0 && (
          <div style={{ textAlign: "center", padding: "80px 20px", fontFamily: "monospace", color: "#333" }}>
            <div style={{ fontSize: "40px", marginBottom: "16px" }}>◈</div>
            NO STORIES FOUND
          </div>
        )}

        <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(340px, 1fr))", gap: "2px", background: "#1A1A2E" }}>
          {filtered.map((item, i) => (
            <div key={item.feed_id} style={{ animationDelay: `${i * 0.04}s`, animation: "fadeIn 0.4s ease both" }}>
              <NewsCard
                article={item.article}
                relevanceScore={item.relevance_score}
                onClick={() => navigate(`/article/${item.article.article_id}`)}
              />
            </div>
          ))}
        </div>
      </main>
    </div>
  );
}
