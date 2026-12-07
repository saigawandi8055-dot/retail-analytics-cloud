import Link from "next/link";
import { FileSpreadsheet } from "lucide-react";

export function PublicHeader() {
  return (
    <header className="bg-white border-b border-slate-200 sticky top-0 z-30">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
        <Link href="/" className="flex items-center gap-2.5 font-bold text-[#172554]">
          <div className="w-8 h-8 rounded-lg bg-[#168C83] flex items-center justify-center">
            <FileSpreadsheet className="w-4 h-4 text-white" />
          </div>
          <span>Retail Analytics Cloud</span>
        </Link>
        <nav className="hidden md:flex items-center gap-6 text-sm font-medium text-[#40577F]">
          <Link href="/features" className="hover:text-[#172554]">Features</Link>
          <Link href="/pricing" className="hover:text-[#172554]">Usage Limits</Link>
          <Link href="/about" className="hover:text-[#172554]">About</Link>
          <Link href="/contact" className="hover:text-[#172554]">Contact</Link>
        </nav>
        <div className="flex items-center gap-3">
          <Link href="/login" className="text-sm font-medium text-[#40577F] hover:text-[#172554]">
            Sign In
          </Link>
          <Link
            href="/workspace"
            className="px-4 py-2 rounded-lg bg-[#172554] text-white text-sm font-medium hover:bg-[#1e3170] transition-colors"
          >
            Launch Workspace
          </Link>
        </div>
      </div>
    </header>
  );
}

export function PublicFooter() {
  return (
    <footer className="bg-white border-t border-slate-200 mt-16">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 flex flex-col sm:flex-row items-center justify-between gap-4 text-sm text-slate-500">
        <p>© {new Date().getFullYear()} Retail Analytics Cloud. Built for retail intelligence.</p>
        <div className="flex items-center gap-6">
          <Link href="/privacy" className="hover:text-[#172554]">Privacy Policy</Link>
          <Link href="/terms" className="hover:text-[#172554]">Terms & Conditions</Link>
          <Link href="/help" className="hover:text-[#172554]">Documentation</Link>
        </div>
      </div>
    </footer>
  );
}
