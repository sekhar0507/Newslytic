// src/components/NewsCard.tsx
import { useState } from "react";
import { type Article, newsApi, audioApi } from "../api/client";
import { useAuth } from "../hooks/useAuth";

const CATEGORY_COLORS: Record<string, string> = {
  technology: "bg-blue-500",
  business: "bg-green-600",
  politics: "bg-purple-600",
  sports: "bg-orange-500",
  health: "bg-rose-500",
  science: "bg-cyan-600",
  entertainment: "bg-pink-500",
  world: "bg-red-600",
};

interface Props {
  article: Article;
  relevanceScore?: number;
  onClick: () => void;
}

export default function NewsCard({ article, relevanceScore, onClick }: Props) {
  const { user } = useAuth();
  const [audioLoading, setAudioLoading] = useState(false);
  const [audioUrl, setAudioUrl] = useState<string | null>(null);
  const [translatedSummary, setTranslatedSummary] = useState<string | null>(null);
  const [translating, setTranslating] = useState(false);

  const catColor = CATEGORY_COLORS[article.category] ?? "bg-gray-600";
  const timeAgo = formatTimeAgo(article.published_date);

  const handleAudio = async (e: React.MouseEvent) => {
    e.stopPropagation();
    if (audioUrl) { new Audio(audioUrl).play(); return; }
    setAudioLoading(true);
    try {
      const lang = user?.preferred_language ?? "en";
      const res = await audioApi.generate(article.article_id, lang);
      const url = audioApi.getUrl(res.audio_id);
      setAudioUrl(url);
      new Audio(url).play();
    } catch (err) {
      console.error(err);
    } finally {
      setAudioLoading(false);
    }
  };

  const handleTranslate = async (e: React.MouseEvent) => {
    e.stopPropagation();
    if (!user || user.preferred_language === "en") return;
    if (translatedSummary) { setTranslatedSummary(null); return; }
    setTranslating(true);
    try {
      const res = await newsApi.translate(article.article_id, user.preferred_language);
      setTranslatedSummary(res.translated_summary);
    } catch (err) {
      console.error(err);
    } finally {
      setTranslating(false);
    }
  };

  return (
    <div
      className="bg-[#111118] border border-[#1A1A2E] hover:border-[#333] transition-all duration-200 cursor-pointer group relative overflow-hidden"
      onClick={onClick}
    >
      {/* Category accent bar */}
      <div className={`absolute top-0 left-0 w-1 h-full ${catColor}`} />

      <div className="p-5 pl-6">
        {/* Meta row */}
        <div className="flex items-center gap-2 mb-3">
          <span className={`${catColor} text-white text-[10px] tracking-[2px] px-2 py-0.5 font-mono uppercase`}>
            {article.category}
          </span>
          <span className="text-[#444] font-mono text-[11px]">·</span>
          <span className="text-[#444] font-mono text-[11px]">{article.source}</span>
          <span className="text-[#444] font-mono text-[11px] ml-auto">{timeAgo}</span>
          {relevanceScore && (
            <span className="text-[#FF6B35] font-mono text-[10px]">
              {Math.round(relevanceScore * 100)}% match
            </span>
          )}
        </div>

        {/* Image */}
        {article.image_url && (
          <img
            src={article.image_url}
            alt={article.title}
            className="w-full h-36 object-cover mb-3 opacity-80 group-hover:opacity-100 transition-opacity"
            onError={(e) => { (e.target as HTMLImageElement).style.display = "none"; }}
          />
        )}

        {/* Title */}
        <h3 className="font-['Bebas_Neue',sans-serif] text-lg tracking-wide leading-tight text-[#F0EDE8] mb-2 group-hover:text-white transition-colors">
          {article.title}
        </h3>

        {/* Summary */}
        <p className="text-[#777] text-[13px] leading-relaxed font-serif line-clamp-3">
          {translatedSummary ?? article.summary}
        </p>

        {/* Actions */}
        <div className="flex gap-3 mt-4 pt-3 border-t border-[#1A1A2E]" onClick={(e) => e.stopPropagation()}>
          <a
            href={article.url}
            target="_blank"
            rel="noopener noreferrer"
            className="text-[#FF6B35] font-mono text-[11px] tracking-widest hover:underline"
          >
            READ →
          </a>

          <button
            onClick={handleAudio}
            disabled={audioLoading}
            className="text-[#555] font-mono text-[11px] tracking-widest hover:text-[#F0EDE8] transition-colors disabled:opacity-40 ml-auto"
          >
            {audioLoading ? "LOADING..." : audioUrl ? "▶ PLAY" : "🔊 LISTEN"}
          </button>

          {user && user.preferred_language !== "en" && (
            <button
              onClick={handleTranslate}
              disabled={translating}
              className="text-[#555] font-mono text-[11px] tracking-widest hover:text-[#F0EDE8] transition-colors disabled:opacity-40"
            >
              {translating ? "..." : translatedSummary ? "EN" : "⟳ TRANSLATE"}
            </button>
          )}
        </div>
      </div>
    </div>
  );
}

function formatTimeAgo(dateStr: string): string {
  const diff = (Date.now() - new Date(dateStr).getTime()) / 1000;
  if (diff < 3600) return `${Math.floor(diff / 60)}m ago`;
  if (diff < 86400) return `${Math.floor(diff / 3600)}h ago`;
  return `${Math.floor(diff / 86400)}d ago`;
}
