"use client";

export default function GlobalError({
  error,
  reset,
}: {
  error: Error;
  reset: () => void;
}) {
  return (
    <div className="min-h-screen flex items-center justify-center bg-[#F7F8FC] px-4">
      <div className="card-surface p-10 text-center max-w-md w-full">
        <h2 className="text-xl font-bold text-[#172554] mb-2">Something went wrong</h2>
        <p className="text-sm text-slate-600 mb-6">{error.message || "Unexpected application error."}</p>
        <button
          onClick={reset}
          className="px-5 py-2.5 rounded-lg bg-[#168C83] text-white text-sm font-medium hover:bg-[#12736b]"
        >
          Try Again
        </button>
      </div>
    </div>
  );
}
