interface Props {
  value: number;
  label: string;
  size?: number;
}

const colorFor = (score: number): string => {
  if (score >= 80) return "stroke-emerald-500";
  if (score >= 60) return "stroke-amber-500";
  if (score >= 40) return "stroke-orange-500";
  return "stroke-rose-500";
};

export const ScoreCircle = ({ value, label, size = 120 }: Props) => {
  const clamped = Math.max(0, Math.min(100, value));
  const radius = size / 2 - 10;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference - (clamped / 100) * circumference;

  return (
    <div className="flex flex-col items-center gap-2">
      <div className="relative" style={{ width: size, height: size }}>
        <svg
          width={size}
          height={size}
          className="-rotate-90"
          aria-hidden="true"
          focusable="false"
        >
          <circle
            cx={size / 2}
            cy={size / 2}
            r={radius}
            className="stroke-slate-200"
            strokeWidth={10}
            fill="transparent"
          />
          <circle
            cx={size / 2}
            cy={size / 2}
            r={radius}
            className={colorFor(clamped)}
            strokeWidth={10}
            strokeLinecap="round"
            fill="transparent"
            strokeDasharray={circumference}
            strokeDashoffset={offset}
          />
        </svg>
        <div className="absolute inset-0 flex items-center justify-center">
          <span className="text-2xl font-semibold tabular-nums text-ink-900">{clamped}</span>
        </div>
      </div>
      <span className="text-sm text-ink-500" aria-label={`${label}: ${clamped} von 100`}>
        {label}
      </span>
    </div>
  );
};
