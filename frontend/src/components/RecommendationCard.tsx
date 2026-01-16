"use client";

import Link from "next/link";
import {
  Recommendation,
  formatReturn,
  formatPrice,
  formatDate,
  getReturnColor,
} from "@/lib/api";

interface RecommendationCardProps {
  recommendation: Recommendation;
  showUser?: boolean;
}

export default function RecommendationCard({
  recommendation,
  showUser = true,
}: RecommendationCardProps) {
  return (
    <div className="bg-wsb-dark border border-gray-700 rounded-lg p-4 hover:border-gray-600 transition-colors">
      <div className="flex items-start justify-between">
        <div className="flex-grow">
          <div className="flex items-center gap-3 mb-2">
            <Link
              href={`/ticker/${recommendation.ticker}`}
              className="text-xl font-bold text-wsb-gold hover:underline"
            >
              ${recommendation.ticker}
            </Link>
            <span
              className={`text-lg font-semibold ${getReturnColor(
                recommendation.return_current
              )}`}
            >
              {formatReturn(recommendation.return_current)}
            </span>
          </div>

          {showUser && recommendation.reddit_username && (
            <Link
              href={`/user/${recommendation.reddit_username}`}
              className="text-sm text-blue-400 hover:underline"
            >
              u/{recommendation.reddit_username}
            </Link>
          )}

          <p className="text-gray-400 text-sm mt-1">
            {formatDate(recommendation.recommended_at)}
          </p>

          {recommendation.post_title && (
            <p className="text-gray-300 text-sm mt-2 line-clamp-2">
              {recommendation.post_title}
            </p>
          )}
        </div>

        <div className="text-right text-sm">
          <div className="space-y-1">
            <div>
              <span className="text-gray-500">Entry: </span>
              <span className="text-white">
                {formatPrice(recommendation.price_at_recommendation)}
              </span>
            </div>
            {recommendation.price_current && (
              <div>
                <span className="text-gray-500">Now: </span>
                <span className="text-white">
                  {formatPrice(recommendation.price_current)}
                </span>
              </div>
            )}
          </div>
        </div>
      </div>

      <div className="grid grid-cols-3 gap-4 mt-4 pt-4 border-t border-gray-700">
        <div className="text-center">
          <p className="text-gray-500 text-xs mb-1">1 Month</p>
          <p
            className={`font-medium ${getReturnColor(
              recommendation.return_1mo
            )}`}
          >
            {formatReturn(recommendation.return_1mo)}
          </p>
        </div>
        <div className="text-center">
          <p className="text-gray-500 text-xs mb-1">1 Year</p>
          <p
            className={`font-medium ${getReturnColor(
              recommendation.return_1yr
            )}`}
          >
            {formatReturn(recommendation.return_1yr)}
          </p>
        </div>
        <div className="text-center">
          <p className="text-gray-500 text-xs mb-1">Current</p>
          <p
            className={`font-medium ${getReturnColor(
              recommendation.return_current
            )}`}
          >
            {formatReturn(recommendation.return_current)}
          </p>
        </div>
      </div>

      {recommendation.permalink && (
        <a
          href={`https://reddit.com${recommendation.permalink}`}
          target="_blank"
          rel="noopener noreferrer"
          className="block text-center text-sm text-gray-500 hover:text-gray-300 mt-3"
        >
          View on Reddit →
        </a>
      )}
    </div>
  );
}
