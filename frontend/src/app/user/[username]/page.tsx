"use client";

import { useState, useEffect } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import UserStats from "@/components/UserStats";
import RecommendationCard from "@/components/RecommendationCard";
import {
  getUser,
  getUserRecommendations,
  UserDetail,
  Recommendation,
  formatDate,
} from "@/lib/api";

export default function UserPage() {
  const params = useParams();
  const username = params.username as string;

  const [user, setUser] = useState<UserDetail | null>(null);
  const [recommendations, setRecommendations] = useState<Recommendation[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [sortBy, setSortBy] = useState("recommended_at");
  const [page, setPage] = useState(0);
  const [total, setTotal] = useState(0);
  const limit = 20;

  useEffect(() => {
    async function loadUser() {
      try {
        setLoading(true);
        const userData = await getUser(username);
        setUser(userData);
        setError(null);
      } catch (err) {
        setError("User not found");
        console.error(err);
      } finally {
        setLoading(false);
      }
    }
    loadUser();
  }, [username]);

  useEffect(() => {
    async function loadRecommendations() {
      try {
        const data = await getUserRecommendations(username, {
          sort_by: sortBy,
          order: "desc",
          limit,
          offset: page * limit,
        });
        setRecommendations(data.recommendations);
        setTotal(data.total);
      } catch (err) {
        console.error(err);
      }
    }
    if (user) {
      loadRecommendations();
    }
  }, [username, user, sortBy, page]);

  if (loading) {
    return (
      <div className="flex justify-center items-center h-64">
        <div className="animate-spin rounded-full h-12 w-12 border-t-2 border-b-2 border-wsb-gold"></div>
      </div>
    );
  }

  if (error || !user) {
    return (
      <div className="max-w-7xl mx-auto px-4 py-8">
        <div className="bg-red-900/50 border border-red-700 rounded-lg p-8 text-center">
          <h1 className="text-2xl font-bold text-red-300 mb-2">User Not Found</h1>
          <p className="text-gray-400 mb-4">
            The user u/{username} was not found in our database.
          </p>
          <Link href="/" className="text-wsb-gold hover:underline">
            ← Back to Leaderboard
          </Link>
        </div>
      </div>
    );
  }

  const totalPages = Math.ceil(total / limit);

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
      {/* User Header */}
      <div className="mb-8">
        <Link href="/" className="text-gray-400 hover:text-white text-sm mb-4 inline-block">
          ← Back to Leaderboard
        </Link>
        <h1 className="text-3xl font-bold">
          <span className="text-wsb-gold">u/{user.reddit_username}</span>
        </h1>
        <p className="text-gray-400 mt-2">
          First seen: {formatDate(user.first_seen)} • 
          Last active: {formatDate(user.last_seen)}
        </p>
      </div>

      {/* Stats */}
      {user.stats && (
        <div className="mb-8">
          <UserStats stats={user.stats} />
        </div>
      )}

      {/* Recommendations */}
      <section>
        <div className="flex items-center justify-between mb-6">
          <h2 className="text-xl font-bold">Stock Picks ({total})</h2>
          <div>
            <select
              value={sortBy}
              onChange={(e) => {
                setSortBy(e.target.value);
                setPage(0);
              }}
              className="bg-gray-800 border border-gray-600 rounded px-3 py-1.5 text-sm"
            >
              <option value="recommended_at">Most Recent</option>
              <option value="return_current">Best Return</option>
              <option value="return_1mo">Best 1M Return</option>
              <option value="ticker">Ticker (A-Z)</option>
            </select>
          </div>
        </div>

        <div className="grid gap-4 md:grid-cols-2">
          {recommendations.map((rec) => (
            <RecommendationCard key={rec.id} recommendation={rec} showUser={false} />
          ))}
        </div>

        {recommendations.length === 0 && (
          <div className="text-center py-12 text-gray-500">
            No recommendations found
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
      </section>
    </div>
  );
}
