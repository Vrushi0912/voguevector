export default function SkeletonCard() {
  return (
    <div className="flex flex-col rounded-[20px] bg-[#0d0d18] border border-white/5 overflow-hidden animate-pulse" style={{ minHeight: 480 }}>
      {/* Image skeleton */}
      <div className="h-[200px] skeleton" />

      <div className="p-4 flex flex-col gap-3 flex-1">
        {/* Platform + discount */}
        <div className="flex items-center justify-between">
          <div className="h-4 w-16 skeleton rounded-md" />
          <div className="h-3 w-12 skeleton rounded-md" />
        </div>

        {/* Brand */}
        <div className="h-3 w-20 skeleton rounded" />

        {/* Title */}
        <div className="space-y-1.5">
          <div className="h-3.5 w-full skeleton rounded" />
          <div className="h-3.5 w-3/4 skeleton rounded" />
        </div>

        {/* Price */}
        <div className="flex items-end gap-2 mt-1">
          <div className="h-7 w-24 skeleton rounded-lg" />
          <div className="h-4 w-14 skeleton rounded" />
        </div>

        {/* Rating */}
        <div className="flex items-center gap-2">
          <div className="h-3 w-20 skeleton rounded" />
          <div className="h-3 w-16 skeleton rounded ml-auto" />
        </div>

        {/* Delivery badge */}
        <div className="h-5 w-32 skeleton rounded-md" />

        {/* CTA */}
        <div className="mt-auto pt-3 border-t border-white/5">
          <div className="h-10 w-full skeleton rounded-xl" />
        </div>
      </div>
    </div>
  );
}
