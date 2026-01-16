"use client";

import { useState, useEffect } from "react";
import RecommendationCard from "@/components/RecommendationCard";
import { getRecommendations, Recommendation } from "@/lib/api";

export default function RecommendationsPage() {
  const [recommendations, setRecommendations] = useState<Recommendation[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [sortBy, setSortBy] = useState("recommended_at");
  const [ticker, setTicker] = useState("");
  const [page, setPage] = useState(0);
  const [total, setTotal] = useState(0);
  const limit = 20;

  useEffect(() => {
    async function loadRecommendations() {
      try {
        setLoading(true);
        const data = await getRecommendations({
          sort_by: sortBy,
          order: "desc",
          ticker: ticker || undefined,
          limit,
          offset: page * limit,
        });
        setRecommendations(data.recommendations);
        setTotal(data.total);
        setError(null);
      } catch (err) {
        setError("Failed to load recommendations");
        console.error(err);
      } finally {
        setLoading(false);
      }
    }
    loadRecommendations();
  }, [sortBy, ticker, page]);

  const totalPages = Math.ceil(total / limit);

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
      <h1 className="text-3xl font-bold mb-2">📊 Recommendations Feed</h1>
      <p className="text-gray-400 mb-8">
        All stock picks from r/wallstreetbets
      </p>

      {/* Filters */}
      <div className="bg-wsb-dark border border-gray-700 rounded-lg p-4 mb-6">
        <div className="flex flex-wrap gap-4">
          <div>
            <label className="block text-sm text-gray-400 mb-1">Sort By</label>
            <select
              value={sortBy}
              onChange={(e) => {
                setSortBy(e.target.value);
                setPage(0);
              }}
              className="bg-gray-800 border border-gray-600 rounded px-3 py-1.5 text-sm"
            >
              <option value="recommended_at">Most Recent</option>
              <option value="return_current">Best Current Return</option>
              <option value="return_1mo">Best 1M Return</option>
              <option value="return_1yr">Best 1Y Return</option>
            </select>
          </div>

          <div>
            <label className="block text-sm text-gray-400 mb-1">
              Filter by Ticker
            </label>
            <input
              type="text"
              value={ticker}
              onChange={(e) => {
                setTicker(e.target.value.toUpperCase());
                setPage(0);
              }}
              placeholder="e.g., AAPL"
              className="bg-gray-800 border border-gray-600 rounded px-3 py-1.5 text-sm w-32"
            />
          </div>

          {ticker && (
            <div className="flex items-end">
              <button
                onClick={() => {
                  setTicker("");
                  setPage(0);
                }}
                className="text-sm text-gray-400 hover:text-white underline"
              >
                Clear filter
              </button>
            </div>
          )}
        </div>
      </div>

      {/* Results count */}
      <p className="text-gray-500 mb-4">
        Showing {recommendations.length} of {total.toLocaleString()} recommendations
        {ticker && ` for $${ticker}`}
      </p>

      {/* Loading */}
      {loading && (
        <div className="flex justify-center py-12">
          <div className="animate-spin rounded-full h-12 w-12 border-t-2 border-b-2 border-wsb-gold"></div>
        </div>
      )}

      {/* Error */}
      {error && !loading && (
        <div className="bg-red-900/50 border border-red-700 rounded-lg p-4 text-center">
          <p className="text-red-300">{error}</p>
        </div>
      )}

      {/* Recommendations Grid */}
      {!loading && !error && (
        <div className="grid gap-4 md:grid-cols-2">
          {recommendations.map((rec) => (
            <RecommendationCard key={rec.id} recommendation={rec} />
          ))}
        </div>
      )}

      {!loading && !error && recommendations.length === 0 && (
        <div className="text-center py-12 text-gray-500">
          No recommendations found
          {ticker && ` for ticker ${ticker}`}
        </div>
      )}

      {/* Pagination */}
      {totalPages > 1 && (
        <div className="flex justify-center gap-2 mt-8">
          <button
            onClick={() => setPage(Math.max(0, page - 1))}
            disabled={page === 0}
            className="px-4 py-2 bg-gray-800 rounded disabled:opacity-50 disabled:cursor-not-allowed hover:bg-gray-700"
          >
            Previous
          </button>
          <span className="px-4 py-2 text-gray-400">
            Page {page + 1} of {totalPages}
          </span>
          <button
            onClick={() => setPage(Math.min(totalPages - 1, page + 1))}
            disabled={page >= totalPages - 1}
            className="px-4 py-2 bg-gray-800 rounded disabled:opacity-50 disabled:cursor-not-allowed hover:bg-gray-700"
          >
            Next
          </button>
        </div>
      )}
    </div>
  );
}
