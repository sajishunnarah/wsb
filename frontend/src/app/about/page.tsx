import Link from "next/link";

export default function AboutPage() {
  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
      <h1 className="text-3xl font-bold mb-8">About WSB Stock Picks Tracker</h1>

      <div className="prose prose-invert max-w-none space-y-8">
        {/* What is this? */}
        <section className="bg-wsb-dark border border-gray-700 rounded-lg p-6">
          <h2 className="text-xl font-bold mb-4 text-wsb-gold">🎯 What is this?</h2>
          <p className="text-gray-300">
            WSB Stock Picks Tracker is a website that tracks stock recommendations 
            from r/wallstreetbets submissions and comments, monitors their performance 
            over time, and ranks users by their track record of successful picks.
          </p>
          <p className="text-gray-300 mt-4">
            Ever wondered if the &quot;apes&quot; actually know what they&apos;re doing? 
            This tool helps answer that question by tracking the actual performance 
            of stock picks mentioned on WSB.
          </p>
        </section>

        {/* How it works */}
        <section className="bg-wsb-dark border border-gray-700 rounded-lg p-6">
          <h2 className="text-xl font-bold mb-4 text-wsb-gold">⚙️ How It Works</h2>
          <ol className="list-decimal list-inside space-y-3 text-gray-300">
            <li>
              <strong>Data Collection:</strong> We scan submissions and comments 
              from r/wallstreetbets looking for stock ticker mentions (like $AAPL or TSLA).
            </li>
            <li>
              <strong>Ticker Detection:</strong> Our system identifies stock tickers 
              using pattern matching, filtering out common false positives like WSB slang.
            </li>
            <li>
              <strong>Deduplication:</strong> Each user gets credit for mentioning 
              a stock once every 30 days to avoid spam inflation.
            </li>
            <li>
              <strong>Price Tracking:</strong> We fetch the stock price at the time 
              of mention and track performance at 1 month, 1 year, and current.
            </li>
            <li>
              <strong>Ranking:</strong> Users are ranked by their average returns 
              across all their stock picks.
            </li>
          </ol>
        </section>

        {/* Data Sources */}
        <section className="bg-wsb-dark border border-gray-700 rounded-lg p-6">
          <h2 className="text-xl font-bold mb-4 text-wsb-gold">📊 Data Sources</h2>
          <ul className="list-disc list-inside space-y-2 text-gray-300">
            <li>
              <strong>Historical Data:</strong> Academic Torrents Reddit dump 
              (submissions and comments through 2024)
            </li>
            <li>
              <strong>Live Data:</strong> Reddit API for real-time tracking
            </li>
            <li>
              <strong>Stock Prices:</strong> Yahoo Finance (via yfinance)
            </li>
          </ul>
        </section>

        {/* Methodology */}
        <section className="bg-wsb-dark border border-gray-700 rounded-lg p-6">
          <h2 className="text-xl font-bold mb-4 text-wsb-gold">📐 Methodology</h2>
          <div className="space-y-4 text-gray-300">
            <p>
              <strong>Return Calculation:</strong>
            </p>
            <code className="block bg-gray-800 p-3 rounded text-sm">
              Return = ((Current Price - Entry Price) / Entry Price) × 100%
            </code>
            <p className="mt-4">
              <strong>User Ranking:</strong> Users are ranked by their average 
              return across all recommendations. Only users with at least 5 picks 
              are included in the leaderboard by default.
            </p>
            <p>
              <strong>30-Day Cooldown:</strong> If a user mentions the same ticker 
              multiple times within 30 days, only the first mention counts. This 
              prevents spamming the same stock from artificially inflating numbers.
            </p>
          </div>
        </section>

        {/* Limitations */}
        <section className="bg-wsb-dark border border-gray-700 rounded-lg p-6">
          <h2 className="text-xl font-bold mb-4 text-wsb-gold">⚠️ Limitations</h2>
          <ul className="list-disc list-inside space-y-2 text-gray-300">
            <li>
              We cannot determine if a mention is bullish (buy) or bearish (sell) - 
              all mentions are treated as buy recommendations.
            </li>
            <li>
              Some ticker mentions may be false positives or taken out of context.
            </li>
            <li>
              Options plays are not tracked - only the underlying stock price.
            </li>
            <li>
              Deleted posts and comments may not be captured.
            </li>
          </ul>
        </section>

        {/* Disclaimer */}
        <section className="bg-yellow-900/20 border border-yellow-700/50 rounded-lg p-6">
          <h2 className="text-xl font-bold mb-4 text-yellow-500">🚨 Disclaimer</h2>
          <p className="text-yellow-200">
            <strong>This is NOT financial advice.</strong> This website is for 
            entertainment and educational purposes only. Past performance does 
            not guarantee future results. Always do your own research before 
            making any investment decisions. The creators of this website are 
            not responsible for any financial losses incurred from using this 
            information.
          </p>
        </section>

        {/* Technical Stack */}
        <section className="bg-wsb-dark border border-gray-700 rounded-lg p-6">
          <h2 className="text-xl font-bold mb-4 text-wsb-gold">🛠️ Technical Stack</h2>
          <div className="grid md:grid-cols-2 gap-4 text-gray-300">
            <div>
              <p className="font-semibold mb-2">Backend:</p>
              <ul className="list-disc list-inside text-sm">
                <li>FastAPI (Python)</li>
                <li>PostgreSQL</li>
                <li>SQLAlchemy ORM</li>
                <li>yfinance for stock data</li>
              </ul>
            </div>
            <div>
              <p className="font-semibold mb-2">Frontend:</p>
              <ul className="list-disc list-inside text-sm">
                <li>Next.js 14</li>
                <li>React</li>
                <li>Tailwind CSS</li>
                <li>TypeScript</li>
              </ul>
            </div>
          </div>
        </section>

        {/* Back to home */}
        <div className="text-center pt-4">
          <Link href="/" className="text-wsb-gold hover:underline">
            ← Back to Leaderboard
          </Link>
        </div>
      </div>
    </div>
  );
}
