import React from 'react';

function toMinutes(value) {
  if (!value || !/^\d{2}:\d{2}$/.test(value)) return null;
  const [hours, minutes] = value.split(':').map(Number);
  if (hours > 23 || minutes > 59) return null;
  return hours * 60 + minutes;
}

function addMinutes(value, amount) {
  const start = toMinutes(value);
  if (start === null || amount === null || amount === undefined) return null;
  const total = start + Number(amount);
  if (!Number.isFinite(total) || total < 0) return null;
  return `${String(Math.floor(total / 60) % 24).padStart(2, '0')}:${String(total % 60).padStart(2, '0')}`;
}

function assessArrival(eta, item) {
  if (eta === null) return 'Cannot calculate — time information missing';

  const arrival = toMinutes(eta);
  const start = toMinutes(item.customer_window_start);
  const end = toMinutes(item.customer_window_end);
  const deadline = toMinutes(item.delivery_deadline);
  const available = toMinutes(item.availableUntil);

  const results = [];

  if (deadline !== null) {
    results.push(arrival <= deadline
      ? 'Before delivery deadline'
      : 'After delivery deadline');
  } else {
    results.push('Deadline not supplied');
  }

  if (start !== null && end !== null) {
    if (arrival < start) results.push('Before customer window — confirm availability');
    else if (arrival <= end) results.push('Within customer window');
    else results.push('After customer window');
  } else {
    results.push('Customer window incomplete');
  }

  if (available !== null) {
    results.push(arrival <= available
      ? 'Within stated driver availability'
      : 'After stated driver availability');
  } else {
    results.push('Driver availability not supplied');
  }

  return results;
}

function DriverCard({ title, code, driver, item, referenceTime, customerWindowStart, customerWindowEnd, deliveryDeadline }) {
  const eta = addMinutes(referenceTime, item.travel);
  const checks = assessArrival(eta, { ...item, customer_window_start: customerWindowStart, customer_window_end: customerWindowEnd, delivery_deadline: deliveryDeadline });
  const commitments = item.commitments;

  return (
    <section className="comparison-card">
      <div className="comparison-card-heading">
        <div>
          <small>{title}</small>
          <h3>{driver?.name || code || 'Driver not supplied'}</h3>
          <span className="comparison-code">{code || 'No driver code'}</span>
        </div>
        <span className="comparison-review">For review</span>
      </div>

      <div className="comparison-stats">
        <div><small>Remaining stops</small><b>{item.stops ?? 'Not supplied'}</b></div>
        <div><small>Remaining parcels</small><b>{item.parcels ?? 'Not supplied'}</b></div>
        <div><small>Travel estimate</small><b>{item.travel ?? 'Not supplied'}{item.travel !== null ? ' min' : ''}</b></div>
        <div><small>Estimated arrival</small><b>{eta || 'Cannot calculate'}</b></div>
      </div>

      <div className="comparison-detail">
        <p><b>Current location:</b> {item.location || 'Not supplied'}</p>
        <p><b>Driver status:</b> {driver?.status || 'Not supplied'}</p>
        <p><b>Available until:</b> {item.availableUntil || 'Not supplied'}</p>
        <p><b>Other commitments:</b> {commitments || 'Not supplied'}</p>
      </div>

      <div className="comparison-checks">
        <b>Timing assessment</b>
        {checks.map((check, index) => <p key={index}>{check}</p>)}
      </div>

      {commitments && !/^(none supplied|none|not provided)$/i.test(commitments.trim()) && (
        <p className="comparison-warning">
          Existing commitments are listed. Their impact must be verified by the dispatcher.
        </p>
      )}
    </section>
  );
}

export default function DriverComparison({ selected, drivers = [] }) {
  if (!selected) return null;

  const originalDriver = drivers.find(
    driver => driver.driver_code === selected.original_driver_code
  );

  const alternativeDriver = drivers.find(
    driver => driver.driver_code === selected.alternative_driver_code
  );

  const original = {
    location: selected.original_driver_location || originalDriver?.current_location,
    stops: selected.original_remaining_stops,
    parcels: selected.original_parcels_remaining,
    travel: selected.original_travel_minutes,
    availableUntil: selected.original_available_until,
    commitments: selected.original_other_deadlines
  };

  const alternative = {
    location: selected.alternative_driver_location,
    stops: selected.alternative_remaining_stops,
    parcels: selected.alternative_parcels_remaining,
    travel: selected.alternative_travel_minutes,
    availableUntil: selected.alternative_available_until,
    commitments: selected.alternative_other_deadlines
  };

  const referenceTime = selected.reference_time;

  return (
    <div className="comparison-panel">
      <div className="comparison-intro">
        <div>
          <h2>Driver Workload & Availability Comparison</h2>
          <p>Compare the supplied driver information and estimated delivery timing.</p>
        </div>
        <span className="comparison-review">Dispatcher review required</span>
      </div>

      <div className="comparison-context">
        <span><b>Delivery:</b> {selected.parcel_id}</span>
        <span><b>Customer window:</b> {selected.customer_window_start}–{selected.customer_window_end}</span>
        <span><b>Deadline:</b> {selected.delivery_deadline}</span>
        <span><b>Reference time:</b> {referenceTime || 'Not supplied'}</span>
      </div>

      <div className="comparison-grid">
        <DriverCard
          title="ORIGINAL DRIVER"
          code={selected.original_driver_code}
          driver={originalDriver}
          item={original}
          referenceTime={referenceTime}
          customerWindowStart={selected.customer_window_start}
          customerWindowEnd={selected.customer_window_end}
          deliveryDeadline={selected.delivery_deadline}
        />

        {selected.alternative_driver_code ? (
          <DriverCard
            title="ALTERNATIVE DRIVER"
            code={selected.alternative_driver_code}
            driver={alternativeDriver}
            item={alternative}
            referenceTime={referenceTime}
          customerWindowStart={selected.customer_window_start}
          customerWindowEnd={selected.customer_window_end}
          deliveryDeadline={selected.delivery_deadline}
          />
        ) : (
          <section className="comparison-card comparison-empty">
            <h3>No alternative driver supplied</h3>
            <p>The system will not assume that another driver is available.</p>
          </section>
        )}
      </div>

      <div className="comparison-disclaimer">
        <b>Important:</b> Arrival times are estimates based on manually supplied travel durations.
        Workload and availability are not live operational data. Existing commitments,
        customer availability and delivery feasibility must be verified by the dispatcher.
        This comparison does not assign or reassign drivers.
      </div>
    </div>
  );
}