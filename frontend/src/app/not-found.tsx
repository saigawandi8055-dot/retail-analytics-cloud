import Link from "next/link";

export default function NotFound() {
  return (
    <div className="min-h-screen flex items-center justify-center bg-[#F7F8FC] px-4">
      <div className="card-surface p-10 text-center max-w-md w-full">
        <p className="text-sm font-semibold text-[#168C83] mb-2">404</p>
        <h1 className="text-2xl font-bold text-[#172554] mb-2">Page not found</h1>
        <p className="text-sm text-slate-600 mb-6">
          The page you requested does not exist or has been moved.
        </p>
        <Link
          href="/"
          className="inline-block px-5 py-2.5 rounded-lg bg-[#172554] text-white text-sm font-medium hover:bg-[#1e3170]"
        >
          Return Home
        </Link>
      </div>
    </div>
  );
}
