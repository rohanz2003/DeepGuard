const OUTCOMES = [
  ["suspicious", "Review recommended"],
  ["lower", "Lower signal"],
  ["inconclusive", "Inconclusive"],
];

export default function ScanResultsChart({ stats }) {
  const suspicious = stats?.suspicious_results || 0;
  const analyzed = stats?.analyzed_results || 0;
  const values = [
    suspicious,
    Math.max(0, analyzed - suspicious),
    stats?.inconclusive_results || 0,
  ];
  const total = values.reduce((sum, value) => sum + value, 0);

  if (!total) {
    return (
      <article className="card scan-chart empty-chart">
        <p className="eyebrow">Scan analytics</p>
        <h2 id="scan-outcomes-title">No scan outcomes yet</h2>
        <p>Outcome totals will appear after completed scans are stored.</p>
      </article>
    );
  }

  return (
    <article className="card scan-chart" aria-labelledby="scan-outcomes-title">
      <div className="scan-chart-heading">
        <div>
          <p className="eyebrow">Scan analytics</p>
          <h2 id="scan-outcomes-title">Outcome distribution</h2>
          <p className="chart-description">Summary of stored scan results</p>
        </div>
        <span className="outcome-total">
          {total} {total === 1 ? "outcome" : "outcomes"}
        </span>
      </div>
      <div className="outcome-list">
        {OUTCOMES.map(([tone, label], index) => {
          const value = values[index];
          const percentage = Math.round((value / total) * 100);

          return (
            <div className="outcome-row" key={tone}>
              <div className="outcome-row-heading">
                <span className="outcome-label">{label}</span>
                <span className="outcome-metrics">
                  <strong>{value}</strong>
                  <span>{percentage}%</span>
                </span>
              </div>
              <div
                className="outcome-track"
                role="progressbar"
                aria-label={label}
                aria-valuemin={0}
                aria-valuemax={total}
                aria-valuenow={value}
                aria-valuetext={`${value} of ${total} outcomes (${percentage}%)`}
              >
                <div
                  className={`outcome-fill ${tone}`}
                  style={{ width: `${percentage}%` }}
                />
              </div>
            </div>
          );
        })}
      </div>
    </article>
  );
}
