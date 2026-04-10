// src/pages/ArticleDetail.tsx
import { useEffect, useState, useRef } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { newsApi, audioApi, type Article } from "../api/client";
import { useAuth } from "../hooks/useAuth";
import { usePreferences } from "../hooks/usePreferences";
import { SUPPORTED_LANGUAGES } from "../api/client";

export default function ArticleDetail() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const { user } = useAuth();
  const { language } = usePreferences();
  const [article, setArticle] = useState<Article | null>(null);
  const [loading, setLoading] = useState(true);
  const [translatedSummary, setTranslatedSummary] = useState("");
  const [transLang, setTransLang] = useState(user?.preferred_language ?? language ?? "en");
  const [translating, setTranslating] = useState(false);
  const [audioUrl, setAudioUrl] = useState("");
  const [audioLoading, setAudioLoading] = useState(false);
  const audioRef = useRef<HTMLAudioElement>(null);

  useEffect(() => {
    if (!id) return;
    newsApi.getArticle(id, transLang)
      .then(setArticle)
      .finally(() => setLoading(false));
  }, [id, transLang]);

  const handleTranslate = async () => {
    if (!article || transLang === "en") return;
    setTranslating(true);
    try {
      const res = await newsApi.translate(article.article_id, transLang);
      setTranslatedSummary(res.translated_summary);
    } catch (e) { console.error(e); }
    finally { setTranslating(false); }
  };

  const handleAudio = async () => {
    if (!article) return;
    setAudioLoading(true);
    try {
      const res = await audioApi.generate(article.article_id, transLang);
      const url = audioApi.getUrl(res.audio_id);
      setAudioUrl(url);
      setTimeout(() => audioRef.current?.play(), 100);
    } catch (e) { console.error(e); }
    finally { setAudioLoading(false); }
  };

  if (loading) return (
    <div className="min-h-screen bg-[#0A0A0F] flex items-center justify-center font-mono text-[#444] tracking-widest animate-pulse">
      LOADING ARTICLE...
    </div>
  );

  if (!article) return (
    <div className="min-h-screen bg-[#0A0A0F] flex items-center justify-center font-mono text-[#E63946]">
      ARTICLE NOT FOUND
    </div>
  );

  return (
    <div className="min-h-screen bg-[#0A0A0F] text-[#F0EDE8]">
      {/* Top bar */}
      <div className="sticky top-0 z-50 bg-[rgba(10,10,15,0.97)] border-b border-[#1A1A2E] px-6 py-3 flex items-center gap-4">
        <button onClick={() => navigate(-1)} className="font-mono text-[11px] text-[#555] hover:text-[#FF6B35] tracking-widest transition-colors">
          ← BACK
        </button>
        <span className="font-['Bebas_Neue',sans-serif] text-xl tracking-[6px]"
          style={{ background: "linear-gradient(135deg,#FF6B35,#FF9F1C)", WebkitBackgroundClip: "text", WebkitTextFillColor: "transparent" }}>
          NEWSLYTIC
        </span>
      </div>

      <article className="max-w-3xl mx-auto px-6 py-12">
        {/* Category & meta */}
        <div className="flex items-center gap-3 mb-5">
          <span className="bg-[#FF6B35] text-[#0A0A0F] text-[10px] tracking-[2px] px-2 py-0.5 font-mono uppercase">
            {article.category}
          </span>
          <span className="font-mono text-[11px] text-[#444]">via {article.source}</span>
          <span className="font-mono text-[11px] text-[#333] ml-auto">
            {new Date(article.published_date).toLocaleDateString("en-US", { year: "numeric", month: "long", day: "numeric" })}
          </span>
        </div>

        {/* Title */}
        <h1 className="font-['Bebas_Neue',sans-serif] text-4xl md:text-5xl tracking-wide leading-tight mb-6">
          {article.title}
        </h1>

        {/* Image */}
        {article.image_url && (
          <img src={article.image_url} alt={article.title}
            className="w-full h-64 object-cover mb-8 opacity-90"
            onError={e => { (e.target as HTMLImageElement).style.display = "none"; }} />
        )}

        {/* AI Summary */}
        <div className="border-l-4 border-[#FF6B35] pl-5 mb-8 bg-[#111118] p-5">
          <div className="font-mono text-[10px] tracking-[3px] text-[#FF6B35] mb-3">✦ AI SUMMARY</div>
          <p className="font-serif text-[15px] leading-relaxed text-[#C0B9B0]">
            {translatedSummary || article.summary}
          </p>
        </div>

        {/* Translation & Audio controls */}
        <div className="flex flex-wrap gap-3 mb-8">
          <select
            value={transLang}
            onChange={e => { setTransLang(e.target.value); setTranslatedSummary(""); }}
            className="bg-[#111118] border border-[#222] text-[#F0EDE8] px-3 py-2 font-mono text-[11px] tracking-wider focus:border-[#FF6B35] outline-none">
            {SUPPORTED_LANGUAGES.map(l => <option key={l.code} value={l.code}>{l.label}</option>)}
          </select>

          {transLang !== "en" && (
            <button onClick={handleTranslate} disabled={translating}
              className="bg-[#111118] border border-[#333] text-[#F0EDE8] px-4 py-2 font-mono text-[11px] tracking-wider hover:border-[#FF6B35] transition-colors disabled:opacity-40">
              {translating ? "TRANSLATING..." : "⟳ TRANSLATE SUMMARY"}
            </button>
          )}

          <button onClick={handleAudio} disabled={audioLoading}
            className="bg-[#111118] border border-[#333] text-[#F0EDE8] px-4 py-2 font-mono text-[11px] tracking-wider hover:border-[#FF6B35] transition-colors disabled:opacity-40">
            {audioLoading ? "GENERATING..." : "🔊 LISTEN TO SUMMARY"}
          </button>
        </div>

        {/* Audio player */}
        {audioUrl && (
          <div className="mb-8">
            <audio ref={audioRef} controls src={audioUrl} className="w-full" />
          </div>
        )}

        {/* Read full article */}
        <a href={article.url} target="_blank" rel="noopener noreferrer"
          className="inline-block border border-[#FF6B35] text-[#FF6B35] px-6 py-3 font-['Bebas_Neue',sans-serif] tracking-[3px] text-sm hover:bg-[#FF6B35] hover:text-[#0A0A0F] transition-all">
          READ FULL ARTICLE →
        </a>
      </article>
    </div>
  );
}
