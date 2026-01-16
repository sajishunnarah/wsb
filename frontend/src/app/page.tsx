"use client";

import { useState, useEffect } from "react";
import Leaderboard from "@/components/Leaderboard";
import GlobalStatsCard from "@/components/GlobalStatsCard";
import { getGlobalStats, GlobalStats } from "@/lib/api";

export default function Home() {
  const [stats, setStats] = useState<GlobalStats | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function loadStats() {
      try {
        const data = await getGlobalStats();
        setStats(data);
      } catch (err) {
        console.error("Failed to load stats:", err);
      } finally {
        setLoading(false);
      }
    }
    loadStats();
  }, []);

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
      {/* Hero Section */}
      <div className="text-center mb-12">
        <h1 className="text-4xl md:text-5xl font-bold mb-4">
          <span className="text-wsb-gold">WSB</span> Stock Picks Tracker
        </h1>
        <p className="text-xl text-gray-400 max-w-2xl mx-auto">
          Track r/wallstreetbets stock recommendations and see who has the best track record. 
          Are the apes actually onto something? 🦍🚀
        </p>
      </div>

      {/* Global Stats */}
      {stats && (
        <div className="mb-8">
          <GlobalStatsCard stats={stats} />
        </div>
      )}

      {loading && !stats && (
        <div className="flex justify-center mb-8">
          <div className="animate-spin rounded-full h-8 w-8 border-t-2 border-b-2 border-wsb-gold"></div>
        </div>
      )}

      {/* Leaderboard Section */}
      <section>
        <div className="flex items-center justify-between mb-6">
          <h2 className="text-2xl font-bold">🏆 Leaderboard</h2>
          <p className="text-gray-500 text-sm">
            Ranked by average return on stock picks
          </p>
        </div>
        <Leaderboard />
      </section>

      {/* Disclaimer */}
      <div className="mt-12 p-4 bg-yellow-900/20 border border-yellow-700/50 rounded-lg">
        <p className="text-yellow-600 text-sm text-center">
          ⚠️ <strong>Disclaimer:</strong> This is for entertainment purposes only. 
          Past performance does not guarantee future results. 
          This is not financial advice. Do your own research before investing.
        </p>
      </div>
    </div>
  );
}
