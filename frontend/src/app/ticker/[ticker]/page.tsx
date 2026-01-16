"use client";

import { useState, useEffect } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import RecommendationCard from "@/components/RecommendationCard";
import {
  getTicker,
  TickerStats,
  Recommendation,
  formatReturn,
  formatNumber,
  formatDate,
  getReturnColor,
} from "@/lib/api";

export default function TickerPage() {
  const params = useParams();
  const ticker = (params.ticker as string).toUpperCase();

  const [stats, setStats] = useState<TickerStats | null>(null);
  const [recommendations, setRecommendations] = useState<Recommendation[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    async function loadTicker() {
      try {
        setLoading(true);
        const data = await getTicker(ticker);
        setStats(data.stats);
        setRecommendations(data.recent_recommendations);
        setError(null);
      } catch (err) {
        setError("Ticker not found");
        console.error(err);
      } finally {
        setLoading(false);
      }
    }
    loadTicker();
  }, [ticker]);

  if (loading) {
    return (
      <div className="flex justify-center items-center h-64">
        <div className="animate-spin rounded-full h-12 w-12 border-t-2 border-b-2 border-wsb-gold"></div>
      </div>
    );
  }

  if (error || !stats) {
    return (
      <div className="max-w-7xl mx-auto px-4 py-8">
        <div className="bg-red-900/50 border border-red-700 rounded-lg p-8 text-center">
          <h1 className="text-2xl font-bold text-red-300 mb-2">Ticker Not Found</h1>
          <p className="text-gray-400 mb-4">
            No recommendations found for ${ticker}
          </p>
          <Link href="/recommendations" className="text-wsb-gold hover:underline">
            ← Browse All Recommendations
          </Link>
        </div>
      </div>
    );
  }

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
      {/* Ticker Header */}
      <div className="mb-8">
        <Link href="/recommendations" className="text-gray-400 hover:text-white text-sm mb-4 inline-block">
          ← Back to Recommendations
        </Link>
        <h1 className="text-4xl font-bold text-wsb-gold">${stats.ticker}</h1>
        <p className="text-gray-400 mt-2">
          First mentioned: {formatDate(stats.first_mention)} • 
          Last mentioned: {formatDate(stats.last_mention)}
        </p>
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
        <div className="bg-wsb-dark border border-gray-700 rounded-lg p-4 text-center">
          <p className="text-gray-500 text-sm mb-1">Total Mentions</p>
          <p className="text-2xl font-bold text-white">
            {formatNumber(stats.total_mentions)}
          </p>
        </div>

        <div className="bg-wsb-dark border border-gray-700 rounded-lg p-4 text-center">
          <p className="text-gray-500 text-sm mb-1">Unique Users</p>
          <p className="text-2xl font-bold text-white">
            {formatNumber(stats.unique_users)}
          </p>
        </div>

        <div className="bg-wsb-dark border border-gray-700 rounded-lg p-4 text-center">
          <p className="text-gray-500 text-sm mb-1">Avg 1M Return</p>
          <p className={`text-2xl font-bold ${getReturnColor(stats.avg_return_1mo)}`}>
            {formatReturn(stats.avg_return_1mo)}
          </p>
        </div>

        <div className="bg-wsb-dark border border-gray-700 rounded-lg p-4 text-center">
          <p className="text-gray-500 text-sm mb-1">Avg Current Return</p>
          <p className={`text-2xl font-bold ${getReturnColor(stats.avg_return_current)}`}>
            {formatReturn(stats.avg_return_current)}
          </p>
        </div>
      </div>

      {/* Returns Over Time */}
      <div className="bg-wsb-dark border border-gray-700 rounded-lg p-6 mb-8">
        <h2 className="text-lg font-semibold mb-4 text-gray-300">Average Returns</h2>
        <div className="grid grid-cols-3 gap-8 text-center">
          <div>
            <p className="text-gray-500 text-sm mb-2">1 Month</p>
            <p className={`text-3xl font-bold ${getReturnColor(stats.avg_return_1mo)}`}>
              {formatReturn(stats.avg_return_1mo)}
            </p>
          </div>
          <div>
            <p className="text-gray-500 text-sm mb-2">1 Year</p>
            <p className={`text-3xl font-bold ${getReturnColor(stats.avg_return_1yr)}`}>
              {formatReturn(stats.avg_return_1yr)}
            </p>
          </div>
          <div>
            <p className="text-gray-500 text-sm mb-2">Current</p>
            <p className={`text-3xl font-bold ${getReturnColor(stats.avg_return_current)}`}>
              {formatReturn(stats.avg_return_current)}
            </p>
          </div>
        </div>
      </div>

      {/* Recent Recommendations */}
      <section>
        <h2 className="text-xl font-bold mb-6">Recent Recommendations</h2>
        <div className="grid gap-4 md:grid-cols-2">
          {recommendations.map((rec) => (
            <RecommendationCard key={rec.id} recommendation={rec} />
          ))}
        </div>

        {recommendations.length === 0 && (
          <div className="text-center py-12 text-gray-500">
            No recommendations found for this ticker
          </div>
        )}
      </section>
    </div>
  );
}
