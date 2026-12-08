import React from 'react';

const demoPerformance = {
  'DRV-018': { delivered: 46, onTime: 41, failed: 5, recovered: 4 },
  'DRV-021': { delivered: 52, onTime: 44, failed: 8, recovered: 6 },
  'DRV-025': { delivered: 39, onTime: 37, failed: 2, recovered: 2 },
};

const weeklyTrend = [
  { week: 'Week 1', rate: 84 },
  { week: 'Week 2', rate: 87 },
  { week: 'Week 3', rate: 86 },
  { week: 'Week 4', rate: 91 },
  { week: 'Week 5', rate: 89 },
];
function rate(n, total) {
  return total ? `${Math.round((n / total) * 100)}%` : 'N/A';
}

function MetricCard({ label, value, detail }) {
  return (
    <div className="driver-analytics-metric">
      <span>{label}</span>
      <strong>{value}</strong>
      <small>{detail}</small>
    </div>
  );
}

export default function DriverAnalytics({ drivers = [] }) {
  const workload = drivers.map((driver) => {
    const performance = demoPerformance[driver.driver_code];
    const delivered = performance?.delivered ?? 0;
    const onTime = performance?.onTime ?? 0;

    return {
      ...driver,
      performance,
      onTimeRate: performance ? rate(onTime, delivered) : 'N/A',
      successRate: performance
        ? rate(delivered, delivered + performance.failed)
        : 'N/A',
    };
  });

  const totalStops = drivers.reduce(
    (sum, driver) => sum + Number(driver.remaining_stops || 0), 0
  );
  const totalParcels = drivers.reduce(
    (sum, driver) => sum + Number(driver.parcels_remaining || 0), 0
  );
  const available = drivers.filter(
    (driver) => String(driver.status || '').toLowerCase() === 'available'
  ).length;
  const maxStops = Math.max(1, ...drivers.map(
    (driver) => Number(driver.remaining_stops || 0)
  ));

  const totalDelivered = Object.values(demoPerformance).reduce(
    (sum, item) => sum + item.delivered, 0
  );
  const totalOnTime = Object.values(demoPerformance).reduce(
    (sum, item) => sum + item.onTime, 0
  );
  const totalFailed = Object.values(demoPerformance).reduce(
    (sum, item) => sum + item.failed, 0
  );

  return (
    <div className="driver-analytics">
      <div className="driver-analytics-heading">
        <div>
          <h3>Driver Performance Analytics</h3>
          <p className="muted">
            Compare current workload, availability and illustrative delivery
            performance across the driver team.
          </p>
        </div>
        <span className="driver-analytics-tag">TEAM OVERVIEW</span>
      </div>

      <div className="driver-analytics-metrics">
        <MetricCard label="Total drivers" value={drivers.length} detail="Drivers in demo database" />
        <MetricCard label="Available drivers" value={available} detail="Based on current driver status" />
        <MetricCard label="Remaining stops" value={totalStops} detail="Current recorded workload" />
        <MetricCard label="Remaining parcels" value={totalParcels} detail="Current recorded workload" />
      </div>

      <section className="driver-analytics-panel">
        <div className="driver-analytics-section-heading">
          <div>
            <h4>Current workload distribution</h4>
            <p>Remaining delivery stops assigned to each driver.</p>
          </div>
          <span className="driver-analytics-tag">CURRENT DATA</span>
        </div>

        {workload.length ? workload.map((driver) => {
          const stops = Number(driver.remaining_stops || 0);
          const parcels = Number(driver.parcels_remaining || 0);
          return (
            <div className="driver-workload-row" key={driver.driver_code}>
              <div className="driver-workload-label">
                <div>
                  <strong>{driver.name}</strong>
                  <small>{driver.driver_code}</small>
                </div>
                <b>{stops} stops · {parcels} parcels</b>
              </div>
              <div className="driver-workload-track">
                <div
                  className="driver-workload-fill"
                  style={{ width: `${(stops / maxStops) * 100}%` }}
                />
              </div>
            </div>
          );
        }) : <p className="muted">No driver records available.</p>}
      </section>

      <section className="driver-analytics-panel">
        <div className="driver-analytics-section-heading">
          <div>
            <h4>Driver comparison</h4>
            <p>Operational workload and availability details.</p>
          </div>
          <span className="driver-analytics-tag">CURRENT DATA</span>
        </div>

        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>DRIVER</th>
                <th>STATUS</th>
                <th>STOPS</th>
                <th>PARCELS</th>
                <th>TRAVEL EST.</th>
                <th>AVAILABLE UNTIL</th>
                <th>OTHER COMMITMENTS</th>
              </tr>
            </thead>
            <tbody>
              {workload.map((driver) => (
                <tr key={driver.driver_code}>
                  <td>
                    <strong>{driver.name}</strong>
                    <small>{driver.driver_code}</small>
                  </td>
                  <td>{driver.status || 'Not provided'}</td>
                  <td>{driver.remaining_stops ?? 0}</td>
                  <td>{driver.parcels_remaining ?? 0}</td>
                  <td>{driver.estimated_travel_minutes ?? 'N/A'} min</td>
                  <td>{driver.available_until || 'Not provided'}</td>
                  <td>{driver.other_deadlines || 'Not provided'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <section className="driver-analytics-panel">
        <div className="driver-analytics-section-heading">
          <div>
            <h4>Delivery performance indicators</h4>
            <p>Illustrative sample figures for demonstrating the analytics interface.</p>
          </div>
          <span className="driver-analytics-tag demo">SIMULATED SAMPLE</span>
        </div>

        <div className="driver-performance-summary">
          <MetricCard
            label="Sample deliveries"
            value={totalDelivered}
            detail="Across the illustrative sample"
          />
          <MetricCard
            label="Sample on-time rate"
            value={rate(totalOnTime, totalDelivered)}
            detail="On-time deliveries / sample deliveries"
          />
          <MetricCard
            label="Sample failed attempts"
            value={totalFailed}
            detail="Illustrative historical records"
          />
        </div>

        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>DRIVER</th>
                <th>DELIVERED</th>
                <th>ON-TIME RATE</th>
                <th>SUCCESS RATE</th>
                <th>FAILED ATTEMPTS</th>
                <th>RECOVERED</th>
              </tr>
            </thead>
            <tbody>
              {workload.map((driver) => {
                const p = driver.performance;
                return (
                  <tr key={driver.driver_code}>
                    <td>
                      <strong>{driver.name}</strong>
                      <small>{driver.driver_code}</small>
                    </td>
                    <td>{p?.delivered ?? 'No sample'}</td>
                    <td>{driver.onTimeRate}</td>
                    <td>{driver.successRate}</td>
                    <td>{p?.failed ?? 'No sample'}</td>
                    <td>{p?.recovered ?? 'No sample'}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      <section className="driver-analytics-panel">
        <div className="driver-analytics-section-heading">
          <div>
            <h4>Weekly on-time delivery trend</h4>
            <p>Illustrative on-time delivery rates across five sample weeks.</p>
          </div>
          <span className="driver-analytics-tag demo">SIMULATED TREND</span>
        </div>

        <div className="driver-trend-chart">
          {weeklyTrend.map((item) => (
            <div className="driver-trend-row" key={item.week}>
              <span className="driver-trend-week">{item.week}</span>
              <div className="driver-trend-track">
                <div
                  className="driver-trend-fill"
                  style={{ width: `${item.rate}%` }}
                />
              </div>
              <strong>{item.rate}%</strong>
            </div>
          ))}
        </div>

        <p className="driver-analytics-disclaimer">
          These weekly figures are simulated examples for demonstrating the
          trend chart. They do not represent actual historical delivery results.
        </p>

        <div className="driver-metric-definitions">
          <h4>How performance metrics are calculated</h4>
          <div>
            <strong>On-time rate</strong>
            <span>On-time deliveries ÷ total delivered deliveries × 100</span>
          </div>
          <div>
            <strong>Success rate</strong>
            <span>Successful deliveries ÷ (successful deliveries + failed attempts) × 100</span>
          </div>
          <div>
            <strong>Failed attempts</strong>
            <span>Illustrative count of unsuccessful delivery attempts.</span>
          </div>
          <div>
            <strong>Recovered deliveries</strong>
            <span>Illustrative count of previously unsuccessful deliveries later completed successfully.</span>
          </div>
        </div>
      </section>
        <p className="driver-analytics-disclaimer">
          Important: The historical performance figures above are simulated
          demonstration data, not actual employee performance records. Current
          workload figures come from the local demonstration database.
          Workload alone should not be treated as a measure of driver performance.
        </p>
      </section>

      <section className="driver-analytics-panel">
        <h4>Operational observations</h4>
        {workload.length ? workload.map((driver) => {
          const stops = Number(driver.remaining_stops || 0);
          const status = String(driver.status || 'Unknown');
          const notes = [];

          if (stops === maxStops && stops > 0) {
            notes.push('Highest remaining stop count in this driver group.');
          }
          if (status.toLowerCase() !== 'available') {
            notes.push(`Current status is ${status}; verify availability before considering reassignment.`);
          }
          if (!driver.available_until) {
            notes.push('Availability end time has not been provided.');
          }
          if (!driver.other_deadlines || /none|not provided/i.test(driver.other_deadlines)) {
            notes.push('Other delivery commitments should be verified.');
          }

          return (
            <div className="driver-observation" key={driver.driver_code}>
              <strong>{driver.name}</strong>
              <span>
                {notes.length
                  ? notes.join(' ')
                  : 'No immediate workload flag based on the supplied fields. Verify live commitments before making decisions.'}
              </span>
            </div>
          );
        }) : <p className="muted">No driver records available.</p>}
      </section>
    </div>
  );
}
