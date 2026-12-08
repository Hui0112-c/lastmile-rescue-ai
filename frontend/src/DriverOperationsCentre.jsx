import React, { useEffect, useMemo, useState } from 'react';
import { api } from './api';

function toMinutes(value) {
  if (!value || typeof value !== 'string' || !value.includes(':')) return null;
  const [hours, minutes] = value.split(':').map(Number);
  if (!Number.isFinite(hours) || !Number.isFinite(minutes)) return null;
  return hours * 60 + minutes;
}

function formatMinutes(value) {
  if (value === null || value === undefined) return 'Not available';
  const hours = Math.floor(value / 60);
  const minutes = value % 60;
  return `${String(hours).padStart(2, '0')}:${String(minutes).padStart(2, '0')}`;
}

function getTimingAssessment(record) {
  const reference = toMinutes(record.reference_time);
  const travel = Number(record.original_travel_minutes);
  const eta = reference !== null && Number.isFinite(travel)
    ? reference + travel
    : null;

  const windowStart = toMinutes(record.customer_window_start);
  const windowEnd = toMinutes(record.customer_window_end);
  const deadline = toMinutes(record.delivery_deadline);
  const availableUntil = toMinutes(record.original_available_until);

  let windowMessage = 'Customer window information is incomplete.';
  if (eta !== null && windowStart !== null && windowEnd !== null) {
    if (eta < windowStart) {
      windowMessage = `${formatMinutes(eta)} is ${windowStart - eta} minutes before the customer window opens. Confirm whether early arrival is acceptable.`;
    } else if (eta <= windowEnd) {
      windowMessage = `${formatMinutes(eta)} falls within the supplied customer window.`;
    } else {
      windowMessage = `${formatMinutes(eta)} is after the supplied customer window ends.`;
    }
  }

  let deadlineMessage = 'Delivery deadline information is unavailable.';
  if (eta !== null && deadline !== null) {
    deadlineMessage = eta <= deadline
      ? `Estimated arrival is before the ${formatMinutes(deadline)} deadline.`
      : `Estimated arrival is after the ${formatMinutes(deadline)} deadline.`;
  }

  let availabilityMessage = 'Driver availability information is unavailable.';
  if (eta !== null && availableUntil !== null) {
    availabilityMessage = eta <= availableUntil
      ? `Estimated arrival is within the driver's stated availability until ${formatMinutes(availableUntil)}.`
      : `Estimated arrival is beyond the driver's stated availability ending ${formatMinutes(availableUntil)}.`;
  }

  const earlyArrival = eta !== null && windowStart !== null && eta < windowStart;

  return { eta, windowMessage, deadlineMessage, availabilityMessage, earlyArrival };
}

function display(value, suffix = '') {
  if (value === null || value === undefined || value === '') return 'Not supplied';
  return `${value}${suffix}`;
}

export default function DriverOperationsCentre({ cases = [] }) {
  const [selectedCaseId, setSelectedCaseId] = useState('');
  const [history, setHistory] = useState([]);
  const [historyLoading, setHistoryLoading] = useState(false);
  const [historyError, setHistoryError] = useState('');

  useEffect(() => {
    if (!cases.length) {
      setSelectedCaseId('');
      return;
    }

    if (!cases.some(item => String(item.id) === String(selectedCaseId))) {
      setSelectedCaseId(String(cases[0].id));
    }
  }, [cases, selectedCaseId]);

  const selectedCase = useMemo(
    () => cases.find(item => String(item.id) === String(selectedCaseId)),
    [cases, selectedCaseId]
  );

  useEffect(() => {
    let active = true;

    async function loadHistory() {
      if (!selectedCase?.id) {
        setHistory([]);
        return;
      }

      setHistoryLoading(true);
      setHistoryError('');

      try {
        const result = await api.history(selectedCase.id);
        const entries = Array.isArray(result)
          ? result
          : Array.isArray(result?.value)
            ? result.value
            : Array.isArray(result?.items)
              ? result.items
              : [];

        if (active) setHistory(entries);
      } catch (error) {
        if (active) {
          setHistory([]);
          setHistoryError('Case history could not be loaded. Other simulator information is still available.');
        }
      } finally {
        if (active) setHistoryLoading(false);
      }
    }

    loadHistory();

    return () => {
      active = false;
    };
  }, [selectedCase?.id]);

  if (!cases.length) {
    return (
      <section className="panel driver-operations">
        <h2>Driver Operations Centre</h2>
        <p>No delivery cases are available for the simulator.</p>
      </section>
    );
  }

  const record = selectedCase || {};
  const timing = getTimingAssessment(record);
  const originalDriver = record.original_driver_code || 'Not supplied';
  const alternativeDriver = record.alternative_driver_code;
  const stops = Number(record.original_remaining_stops);
  const parcels = Number(record.original_parcels_remaining);
  const travel = Number(record.original_travel_minutes);
  const hasTravel = record.original_travel_minutes !== null &&
    record.original_travel_minutes !== undefined &&
    record.original_travel_minutes !== '';

  const sortedHistory = [...history].sort((a, b) => {
    return new Date(a.created_at || 0) - new Date(b.created_at || 0);
  });

  const latestDecision = [...sortedHistory].reverse().find(item =>
    String(item.event_type || '').toLowerCase().includes('dispatcher decision')
  );

  return (
    <section className="panel driver-operations">
      <div className="driver-operations-heading">
        <div>
          <span className="driver-operations-eyebrow">RECOVERY WORKSPACE</span>
          <h2>Driver Operations Centre</h2>
          <p>Review recovery options, estimated operational impact and recorded case progress.</p>
        </div>
        <span className="driver-operations-demo">SIMULATED DATA</span>
      </div>

      <div className="driver-operations-case-select">
        <label htmlFor="operations-case-select">Select delivery case</label>
        <select
          id="operations-case-select"
          value={selectedCaseId}
          onChange={event => setSelectedCaseId(event.target.value)}
        >
          {cases.map(item => (
            <option key={item.id} value={String(item.id)}>
              {item.parcel_id || `Case ${item.id}`} — {item.delivery_location || 'Location not supplied'}
            </option>
          ))}
        </select>
        <p>
          Current case: <strong>{record.parcel_id || `Case ${record.id}`}</strong>
          {' · '}
          Status: <strong>{record.status || 'Not supplied'}</strong>
        </p>
      </div>

      <div className="driver-operations-section">
        <div className="driver-operations-section-title">
          <div>
            <span>01</span>
            <h3>Recovery What-If Simulator</h3>
          </div>
          <p>Options are assessments only. No driver or delivery action will be performed.</p>
        </div>

        <div className="recovery-option-grid">
          <article className="recovery-option">
            <span className="recovery-option-label">ORIGINAL DRIVER</span>
            <h4>Retry with original driver</h4>
            <strong className="recovery-option-status">Needs verification</strong>
            <p>Driver: {originalDriver}</p>
            <p>Estimated arrival: <strong>{timing.eta === null ? 'Not available' : formatMinutes(timing.eta)}</strong></p>
            <ul>
              <li className={timing.earlyArrival ? "timing-warning" : ""}>{timing.windowMessage}</li>
              <li>{timing.deadlineMessage}</li>
              <li>{timing.availabilityMessage}</li>
            </ul>
            <p className="recovery-option-note">Verify remaining commitments and confirm that the driver can make the attempt.</p>
          </article>

          <article className="recovery-option">
            <span className="recovery-option-label">ALTERNATIVE DRIVER</span>
            <h4>Reassign to another driver</h4>
            <strong className="recovery-option-status">
              {alternativeDriver ? 'Requires assessment' : 'Insufficient information'}
            </strong>
            <p>Alternative driver: {alternativeDriver || 'No alternative driver supplied'}</p>
            <p>
              {alternativeDriver
                ? 'Review the supplied alternative-driver snapshot before considering reassignment.'
                : 'No alternative-driver timing, workload or availability snapshot is recorded for this case.'}
            </p>
            <p className="recovery-option-note">The driver directory is not used as a substitute for missing case-specific information.</p>
          </article>

          <article className="recovery-option">
            <span className="recovery-option-label">CUSTOMER COORDINATION</span>
            <h4>Reschedule delivery</h4>
            <strong className="recovery-option-status">Conditional</strong>
            <p>Requires confirmation of a suitable alternative delivery time with the customer.</p>
            <p className="recovery-option-note">Do not treat a new delivery time as agreed until the customer confirms it.</p>
          </article>

          <article className="recovery-option">
            <span className="recovery-option-label">SAFETY OPTION</span>
            <h4>Escalate for review</h4>
            <strong className="recovery-option-status">Available safeguard</strong>
            <p>Use when no feasible option can be verified or the deadline and commitments may conflict.</p>
            <p className="recovery-option-note">Dispatcher review is required before any operational decision.</p>
          </article>
        </div>
      </div>

      <div className="driver-operations-section">
        <div className="driver-operations-section-title">
          <div>
            <span>02</span>
            <h3>Business Impact Estimator</h3>
          </div>
          <p>Uses supplied time and workload figures only. No monetary savings or productivity claims are inferred.</p>
        </div>

        <div className="impact-metric-grid">
          <article className="impact-metric">
            <span>Estimated travel</span>
            <strong>{hasTravel && Number.isFinite(travel) ? `${travel} min` : 'Not supplied'}</strong>
            <small>Original driver snapshot</small>
          </article>
          <article className="impact-metric">
            <span>Remaining stops</span>
            <strong>{Number.isFinite(stops) ? stops : 'Not supplied'}</strong>
            <small>Original driver snapshot</small>
          </article>
          <article className="impact-metric">
            <span>Remaining parcels</span>
            <strong>{Number.isFinite(parcels) ? parcels : 'Not supplied'}</strong>
            <small>Original driver snapshot</small>
          </article>
          <article className="impact-metric">
            <span>Estimated arrival</span>
            <strong>{timing.eta === null ? 'Not available' : formatMinutes(timing.eta)}</strong>
            <small>Reference time plus supplied travel duration</small>
          </article>
        </div>

        <div className="impact-assessment">
          <strong>Operational assessment</strong>
          <p>{timing.windowMessage}</p>
          <p>{timing.deadlineMessage}</p>
          <p>
            {alternativeDriver
              ? 'An alternative-driver snapshot is present, but its impact must be checked against the supplied case data.'
              : 'A workload or time comparison with another driver cannot be calculated because alternative-driver data is missing.'}
          </p>
        </div>
      </div>

      <div className="driver-operations-section">
        <div className="driver-operations-section-title">
          <div>
            <span>03</span>
            <h3>Smart Recovery Timeline</h3>
          </div>
          <p>Timeline entries come from the case history. Unrecorded stages are not assigned invented timestamps.</p>
        </div>

        <div className="recovery-timeline">
          <article className="recovery-timeline-stage recorded">
            <span className="recovery-timeline-dot" />
            <div>
              <strong>Case created</strong>
              <p>{record.created_at ? new Date(record.created_at).toLocaleString() : 'Creation time not supplied'}</p>
            </div>
          </article>

          <article className="recovery-timeline-stage">
            <span className="recovery-timeline-dot" />
            <div>
              <strong>Investigation and review</strong>
              <p>Not recorded as a separate timeline event.</p>
            </div>
          </article>

          <article className="recovery-timeline-stage">
            <span className="recovery-timeline-dot" />
            <div>
              <strong>Recovery recommendation</strong>
              <p>Recommendation history is not available in the recorded case events.</p>
            </div>
          </article>

          <article className={`recovery-timeline-stage ${latestDecision ? "recorded latest-decision" : ""}`}>
            <span className="recovery-timeline-dot" />
            <div>
              <strong>Dispatcher decision</strong>
                {latestDecision && <span className="latest-decision-label">LATEST RECORDED DECISION</span>}
              {latestDecision ? (
                <>
                  <p>{latestDecision.description || latestDecision.event_type}</p>
                  <small>{latestDecision.created_at ? new Date(latestDecision.created_at).toLocaleString() : 'Time not supplied'}</small>
                </>
              ) : (
                <p>No dispatcher decision recorded.</p>
              )}
            </div>
          </article>

          <article className="recovery-timeline-stage">
            <span className="recovery-timeline-dot" />
            <div>
              <strong>Operational outcome</strong>
              <p>Not recorded. No completed delivery or recovery outcome is assumed.</p>
            </div>
          </article>
        </div>

        <div className="operations-history">
          <div className="operations-history-heading">
            <strong>Recorded case events</strong>
            <span>{historyLoading ? 'Loading…' : `${history.length} event(s)`}</span>
          </div>

          {historyError && <p className="operations-history-error">{historyError}</p>}

          {!historyLoading && !historyError && sortedHistory.length === 0 && (
            <p>No case history events are currently available.</p>
          )}

          {sortedHistory.map((event, index) => (
            <article className="operations-history-event" key={event.id || `${event.event_type}-${index}`}>
              <div>
                <strong>{event.event_type || 'Case event'}</strong>
                <p>{event.description || 'No event description supplied.'}</p>
              </div>
              <small>{event.created_at ? new Date(event.created_at).toLocaleString() : 'Time not supplied'}</small>
            </article>
          ))}
        </div>
      </div>

      <div className="driver-operations-disclaimer">
        <strong>Demonstration and approval notice</strong>
        <p>Estimates are based on manually supplied demonstration records. They are not live GPS, verified road-navigation or courier-system data. The simulator does not assign drivers, contact customers, reschedule deliveries or perform operational actions. Dispatcher verification and approval remain required.</p>
      </div>
    </section>
  );
}