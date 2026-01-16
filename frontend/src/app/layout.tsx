import type { Metadata } from "next";
import { Inter } from "next/font/google";
import Link from "next/link";
import "./globals.css";

const inter = Inter({ subsets: ["latin"] });

export const metadata: Metadata = {
  title: "WSB Stock Picks Tracker",
  description: "Track r/wallstreetbets stock recommendations and their performance",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body className={inter.className}>
        <div className="min-h-screen flex flex-col">
          {/* Navigation */}
          <nav className="bg-wsb-darker border-b border-gray-800">
            <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
              <div className="flex items-center justify-between h-16">
                <div className="flex items-center">
                  <Link href="/" className="flex items-center">
                    <span className="text-2xl mr-2">🚀</span>
                    <span className="text-xl font-bold text-wsb-gold">WSB Tracker</span>
                  </Link>
                  <div className="hidden md:block ml-10">
                    <div className="flex items-baseline space-x-4">
                      <Link
                        href="/"
                        className="text-gray-300 hover:text-white px-3 py-2 rounded-md text-sm font-medium"
                      >
                        Leaderboard
                      </Link>
                      <Link
                        href="/recommendations"
                        className="text-gray-300 hover:text-white px-3 py-2 rounded-md text-sm font-medium"
                      >
                        Recommendations
                      </Link>
                      <Link
                        href="/about"
                        className="text-gray-300 hover:text-white px-3 py-2 rounded-md text-sm font-medium"
                      >
                        About
                      </Link>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </nav>

          {/* Main Content */}
          <main className="flex-grow">
            {children}
          </main>

          {/* Footer */}
          <footer className="bg-wsb-darker border-t border-gray-800 py-6">
            <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
              <p className="text-center text-gray-500 text-sm">
                WSB Stock Picks Tracker - Not financial advice. 
                Data sourced from r/wallstreetbets.
              </p>
            </div>
          </footer>
        </div>
      </body>
    </html>
  );
}
