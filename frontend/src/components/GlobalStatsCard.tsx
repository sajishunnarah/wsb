"use client";

import { GlobalStats, formatReturn, formatNumber, getReturnColor } from "@/lib/api";

interface GlobalStatsCardProps {
  stats: GlobalStats;
}

export default function GlobalStatsCard({ stats }: GlobalStatsCardProps) {
  return (
    <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4">
      <div className="bg-wsb-dark border border-gray-700 rounded-lg p-4 text-center">
        <p className="text-gray-500 text-sm mb-1">Users Tracked</p>
        <p className="text-2xl font-bold text-white">
          {formatNumber(stats.total_users)}
        </p>
      </div>

      <div className="bg-wsb-dark border border-gray-700 rounded-lg p-4 text-center">
        <p className="text-gray-500 text-sm mb-1">Total Picks</p>
        <p className="text-2xl font-bold text-white">
          {formatNumber(stats.total_recommendations)}
        </p>
      </div>

      <div className="bg-wsb-dark border border-gray-700 rounded-lg p-4 text-center">
        <p className="text-gray-500 text-sm mb-1">Unique Tickers</p>
        <p className="text-2xl font-bold text-white">
          {formatNumber(stats.unique_tickers)}
        </p>
      </div>

      <div className="bg-wsb-dark border border-gray-700 rounded-lg p-4 text-center">
        <p className="text-gray-500 text-sm mb-1">Avg 1M Return</p>
        <p className={`text-2xl font-bold ${getReturnColor(stats.avg_return_1mo)}`}>
          {formatReturn(stats.avg_return_1mo)}
        </p>
      </div>

      <div className="bg-wsb-dark border border-gray-700 rounded-lg p-4 text-center">
        <p className="text-gray-500 text-sm mb-1">Avg 1Y Return</p>
        <p className={`text-2xl font-bold ${getReturnColor(stats.avg_return_1yr)}`}>
          {formatReturn(stats.avg_return_1yr)}
        </p>
      </div>

      <div className="bg-wsb-dark border border-gray-700 rounded-lg p-4 text-center">
        <p className="text-gray-500 text-sm mb-1">Avg Current</p>
        <p className={`text-2xl font-bold ${getReturnColor(stats.avg_return_current)}`}>
          {formatReturn(stats.avg_return_current)}
        </p>
      </div>
    </div>
  );
}
