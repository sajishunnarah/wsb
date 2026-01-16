"use client";

import { UserStats as UserStatsType, formatReturn, formatNumber, getReturnColor } from "@/lib/api";

interface UserStatsProps {
  stats: UserStatsType;
}

export default function UserStats({ stats }: UserStatsProps) {
  return (
    <div className="bg-wsb-dark border border-gray-700 rounded-lg p-6">
      <h2 className="text-lg font-semibold mb-4 text-gray-300">Performance Stats</h2>
      
      <div className="grid grid-cols-2 md:grid-cols-4 gap-6">
        {/* Total Recommendations */}
        <div>
          <p className="text-gray-500 text-sm mb-1">Total Picks</p>
          <p className="text-2xl font-bold text-white">
            {formatNumber(stats.total_recommendations)}
          </p>
        </div>

        {/* Win Rate */}
        <div>
          <p className="text-gray-500 text-sm mb-1">Win Rate</p>
          <p className={`text-2xl font-bold ${getReturnColor(stats.win_rate_current)}`}>
            {stats.win_rate_current ? `${stats.win_rate_current.toFixed(1)}%` : '-'}
          </p>
        </div>

        {/* Avg Return 1M */}
        <div>
          <p className="text-gray-500 text-sm mb-1">Avg 1M Return</p>
          <p className={`text-2xl font-bold ${getReturnColor(stats.avg_return_1mo)}`}>
            {formatReturn(stats.avg_return_1mo)}
          </p>
        </div>

        {/* Avg Return Current */}
        <div>
          <p className="text-gray-500 text-sm mb-1">Avg Current Return</p>
          <p className={`text-2xl font-bold ${getReturnColor(stats.avg_return_current)}`}>
            {formatReturn(stats.avg_return_current)}
          </p>
        </div>
      </div>

      {/* Detailed Stats */}
      <div className="mt-6 pt-6 border-t border-gray-700">
        <div className="grid grid-cols-3 gap-4">
          {/* 1 Month */}
          <div className="text-center">
            <p className="text-gray-500 text-sm mb-2">1 Month</p>
            <p className={`text-lg font-semibold ${getReturnColor(stats.avg_return_1mo)}`}>
              {formatReturn(stats.avg_return_1mo)}
            </p>
            <p className="text-sm text-gray-400">
              {stats.winning_1mo}/{stats.total_recommendations} wins
            </p>
          </div>

          {/* 1 Year */}
          <div className="text-center">
            <p className="text-gray-500 text-sm mb-2">1 Year</p>
            <p className={`text-lg font-semibold ${getReturnColor(stats.avg_return_1yr)}`}>
              {formatReturn(stats.avg_return_1yr)}
            </p>
            <p className="text-sm text-gray-400">
              {stats.winning_1yr}/{stats.total_recommendations} wins
            </p>
          </div>

          {/* Current */}
          <div className="text-center">
            <p className="text-gray-500 text-sm mb-2">Current</p>
            <p className={`text-lg font-semibold ${getReturnColor(stats.avg_return_current)}`}>
              {formatReturn(stats.avg_return_current)}
            </p>
            <p className="text-sm text-gray-400">
              {stats.winning_current}/{stats.total_recommendations} wins
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
