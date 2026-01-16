"use client";

import { useState, useEffect } from "react";
import Link from "next/link";
import {
  getLeaderboard,
  LeaderboardEntry,
  formatReturn,
  formatNumber,
  getReturnColor,
} from "@/lib/api";

interface LeaderboardProps {
  initialData?: LeaderboardEntry[];
}

export default function Leaderboard({ initialData }: LeaderboardProps) {
  const [entries, setEntries] = useState<LeaderboardEntry[]>(initialData || []);
  const [loading, setLoading] = useState(!initialData);
  const [error, setError] = useState<string | null>(null);
  const [sortBy, setSortBy] = useState("avg_return_current");
  const [minRecs, setMinRecs] = useState(5);

  useEffect(() => {
    async function loadData() {
      try {
        setLoading(true);
        const data = await getLeaderboard({
          sort_by: sortBy,
          order: "desc",
          min_recommendations: minRecs,
          limit: 100,
        });
        setEntries(data.entries);
        setError(null);
      } catch (err) {
        setError("Failed to load leaderboard");
        console.error(err);
      } finally {
        setLoading(false);
      }
    }

    loadData();
  }, [sortBy, minRecs]);

  if (loading) {
    return (
      <div className="flex justify-center items-center h-64">
        <div className="animate-spin rounded-full h-12 w-12 border-t-2 border-b-2 border-wsb-gold"></div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="bg-red-900/50 border border-red-700 rounded-lg p-4 text-center">
        <p className="text-red-300">{error}</p>
      </div>
    );
  }

  return (
    <div className="overflow-hidden rounded-lg border border-gray-700">
      {/* Filters */}
      <div className="bg-wsb-darker p-4 border-b border-gray-700 flex flex-wrap gap-4">
        <div>
          <label className="block text-sm text-gray-400 mb-1">Sort By</label>
          <select
            value={sortBy}
            onChange={(e) => setSortBy(e.target.value)}
            className="bg-gray-800 border border-gray-600 rounded px-3 py-1.5 text-sm"
          >
            <option value="avg_return_current">Current Return</option>
            <option value="avg_return_1mo">1-Month Return</option>
            <option value="avg_return_1yr">1-Year Return</option>
            <option value="total_recommendations">Total Picks</option>
          </select>
        </div>
        <div>
          <label className="block text-sm text-gray-400 mb-1">Min. Picks</label>
          <select
            value={minRecs}
            onChange={(e) => setMinRecs(parseInt(e.target.value))}
            className="bg-gray-800 border border-gray-600 rounded px-3 py-1.5 text-sm"
          >
            <option value="3">3+</option>
            <option value="5">5+</option>
            <option value="10">10+</option>
            <option value="20">20+</option>
            <option value="50">50+</option>
          </select>
        </div>
      </div>

      {/* Table */}
      <div className="overflow-x-auto">
        <table className="w-full">
          <thead className="bg-wsb-dark text-gray-400 text-sm">
            <tr>
              <th className="px-4 py-3 text-left">Rank</th>
              <th className="px-4 py-3 text-left">User</th>
              <th className="px-4 py-3 text-right">Picks</th>
              <th className="px-4 py-3 text-right">Win Rate</th>
              <th className="px-4 py-3 text-right">1M Return</th>
              <th className="px-4 py-3 text-right">1Y Return</th>
              <th className="px-4 py-3 text-right">Current</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-800">
            {entries.map((entry) => (
              <tr
                key={entry.user_id}
                className="hover:bg-gray-800/50 transition-colors"
              >
                <td className="px-4 py-3">
                  <span
                    className={`
                    font-bold
                    ${entry.rank === 1 ? "text-yellow-400" : ""}
                    ${entry.rank === 2 ? "text-gray-300" : ""}
                    ${entry.rank === 3 ? "text-amber-600" : ""}
                  `}
                  >
                    #{entry.rank}
                  </span>
                </td>
                <td className="px-4 py-3">
                  <Link
                    href={`/user/${entry.reddit_username}`}
                    className="text-wsb-gold hover:underline font-medium"
                  >
                    u/{entry.reddit_username}
                  </Link>
                </td>
                <td className="px-4 py-3 text-right">
                  {formatNumber(entry.total_recommendations)}
                </td>
                <td className="px-4 py-3 text-right">
                  {entry.win_rate ? `${entry.win_rate.toFixed(1)}%` : "-"}
                </td>
                <td
                  className={`px-4 py-3 text-right font-medium ${getReturnColor(
                    entry.avg_return_1mo
                  )}`}
                >
                  {formatReturn(entry.avg_return_1mo)}
                </td>
                <td
                  className={`px-4 py-3 text-right font-medium ${getReturnColor(
                    entry.avg_return_1yr
                  )}`}
                >
                  {formatReturn(entry.avg_return_1yr)}
                </td>
                <td
                  className={`px-4 py-3 text-right font-medium ${getReturnColor(
                    entry.avg_return_current
                  )}`}
                >
                  {formatReturn(entry.avg_return_current)}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {entries.length === 0 && (
        <div className="text-center py-12 text-gray-500">
          No users found matching the criteria
        </div>
      )}
    </div>
  );
}
