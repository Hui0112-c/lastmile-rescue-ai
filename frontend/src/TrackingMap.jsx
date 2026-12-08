
import React, { useEffect, useState } from 'react';
import {
  MapContainer,
  TileLayer,
  CircleMarker,
  Polyline,
  Popup
} from 'react-leaflet';
import 'leaflet/dist/leaflet.css';

const CENTRES = {
  kampar: [4.3267, 101.1433],
  ipoh: [4.5975, 101.0901],
  batuGajah: [4.4690, 101.0410],
  default: [4.3267, 101.1433]
};

function getCoordinates(location, index = 0) {
  const text = String(location || '').toLowerCase();
  let centre = CENTRES.default;

  if (text.includes('ipoh') || text.includes('bercham')) {
    centre = CENTRES.ipoh;
  } else if (text.includes('batu gajah')) {
    centre = CENTRES.batuGajah;
  } else if (text.includes('kampar')) {
    centre = CENTRES.kampar;
  }

  return [
    centre[0] + (index % 3) * 0.008,
    centre[1] + (index % 4) * 0.008
  ];
}

function getStatusColor(status) {
  const value = String(status || '').toLowerCase();

  if (value.includes('available')) return '#0d9488';
  if (value.includes('busy') || value.includes('on delivery')) return '#f59e0b';
  return '#64748b';
}

export default function TrackingMap({ drivers = [], cases = [] }) {
  const [selectedDriverId, setSelectedDriverId] = useState(null);
  const [selectedCaseId, setSelectedCaseId] = useState('');
  const [tick, setTick] = useState(0);

  useEffect(() => {
    const timer = setInterval(() => {
      setTick(value => value + 1);
    }, 2500);

    return () => clearInterval(timer);
  }, []);

  const driverPositions = drivers.map((driver, index) => {
    const base = getCoordinates(driver.current_location, index);
    const movement = tick * 0.00015;

    const position = [
      base[0] + Math.sin(tick * 0.35 + index) * movement,
      base[1] + Math.cos(tick * 0.35 + index) * movement
    ];

    // Illustrative path only. This is not a real road route.
    const route = [
      position,
      [position[0] + 0.009, position[1] + 0.006],
      [position[0] + 0.005, position[1] + 0.014]
    ];

    return {
      ...driver,
      position,
      route
    };
  });

  const casePositions = cases.map((item, index) => ({
    ...item,
    position: getCoordinates(item.delivery_location, index + 1)
  }));

  const selectedDriver = driverPositions.find(
    driver => driver.id === selectedDriverId
  );

  const selectedCase = casePositions.find(
    item => String(item.id) === String(selectedCaseId)
  );

  const selectedCaseRoute =
    selectedDriver && selectedCase
      ? [selectedDriver.position, selectedCase.position]
      : null;

  return (
    <section className="tracking-panel">
      <div className="tracking-heading">
        <div>
          <h3>Driver Tracking & Route Intelligence</h3>
          <p>Monitor simulated driver movement, workload and delivery destinations</p>
        </div>

        <span className="tracking-badge">
          <span className="tracking-dot" />
          SIMULATED LIVE TRACKING
        </span>
      </div>

      <div className="tracking-summary">
        <div className="tracking-summary-card">
          <span>Total drivers</span>
          <strong>{drivers.length}</strong>
        </div>
        <div className="tracking-summary-card">
          <span>Available drivers</span>
          <strong>
            {drivers.filter(d =>
              String(d.status || '').toLowerCase().includes('available')
            ).length}
          </strong>
        </div>
        <div className="tracking-summary-card">
          <span>Remaining stops</span>
          <strong>
            {drivers.reduce((sum, d) => sum + Number(d.remaining_stops || 0), 0)}
          </strong>
        </div>
        <div className="tracking-summary-card">
          <span>Remaining parcels</span>
          <strong>
            {drivers.reduce((sum, d) => sum + Number(d.parcels_remaining || 0), 0)}
          </strong>
        </div>
      </div>

      <div className="tracking-case-focus">
        <label htmlFor="tracking-case-select">Focus on delivery case</label>
        <select
          id="tracking-case-select"
          value={selectedCaseId}
          onChange={event => setSelectedCaseId(event.target.value)}
        >
          <option value="">Select a delivery case</option>
          {cases.map(item => (
            <option key={item.id} value={item.id}>
              {item.parcel_id} — {item.delivery_location}
            </option>
          ))}
        </select>
        <small>
          Selecting a case highlights its destination. It does not assign a driver.
        </small>
      </div>

      <div className="tracking-layout">
        <div className="tracking-map">
          <MapContainer
            center={[4.43, 101.12]}
            zoom={10}
            scrollWheelZoom={true}
            style={{ height: '430px', width: '100%' }}
          >
            <TileLayer
              attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
              url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
            />

            {driverPositions.map(driver => (
              <React.Fragment key={driver.id}>
                <Polyline
                  positions={driver.route}
                  pathOptions={{
                    color: selectedDriverId === driver.id
                      ? '#f59e0b'
                      : getStatusColor(driver.status),
                    weight: selectedDriverId === driver.id ? 5 : 3,
                    opacity: selectedDriverId === driver.id ? 0.9 : 0.45,
                    dashArray: '7 7'
                  }}
                />

                <CircleMarker
                  center={driver.position}
                  radius={selectedDriverId === driver.id ? 11 : 8}
                  pathOptions={{
                    color: '#ffffff',
                    weight: 2,
                    fillColor: selectedDriverId === driver.id
                      ? '#f59e0b'
                      : getStatusColor(driver.status),
                    fillOpacity: 1
                  }}
                  eventHandlers={{
                    click: () => setSelectedDriverId(driver.id)
                  }}
                >
                  <Popup>
                    <b>{driver.name}</b><br />
                    {driver.driver_code}<br />
                    {driver.status}<br />
                    {driver.current_location}<br />
                    {driver.remaining_stops} stops remaining
                  </Popup>
                </CircleMarker>
              </React.Fragment>
            ))}

            {casePositions.map(item => {
              const isFocused = String(item.id) === String(selectedCaseId);

              return (
                <CircleMarker
                  key={item.id}
                  center={item.position}
                  radius={isFocused ? 12 : 7}
                  pathOptions={{
                    color: '#ffffff',
                    weight: isFocused ? 3 : 2,
                    fillColor: isFocused ? '#a855f7' : '#ef4444',
                    fillOpacity: 1
                  }}
                >
                  <Popup>
                    <b>{item.parcel_id}</b><br />
                    {item.delivery_location}<br />
                    {item.failed_reason}
                  </Popup>
                </CircleMarker>
              );
            })}

            {selectedCaseRoute && (
              <Polyline
                positions={selectedCaseRoute}
                pathOptions={{
                  color: '#a855f7',
                  weight: 3,
                  dashArray: '5 8',
                  opacity: 0.9
                }}
              />
            )}
          </MapContainer>
        </div>

        <div className="tracking-sidebar">
          <div className="tracking-sidebar-heading">
            <h4>Driver list</h4>
            <span>{drivers.length} drivers</span>
          </div>

          {driverPositions.map(driver => (
            <button
              type="button"
              key={driver.id}
              className={`tracking-driver ${
                selectedDriverId === driver.id ? 'selected' : ''
              }`}
              onClick={() => setSelectedDriverId(driver.id)}
            >
              <span
                className="tracking-driver-icon"
                style={{ background: getStatusColor(driver.status) }}
              />
              <span>
                <b>{driver.name}</b>
                <small>{driver.driver_code} · {driver.status}</small>
                <small>{driver.current_location}</small>
              </span>
            </button>
          ))}

          {selectedDriver && (
            <div className="tracking-details">
              <div className="tracking-details-heading">
                <h4>Selected driver</h4>
                <span
                  className="tracking-status"
                  style={{
                    color: getStatusColor(selectedDriver.status)
                  }}
                >
                  {selectedDriver.status}
                </span>
              </div>

              <h3>{selectedDriver.name}</h3>
              <p>{selectedDriver.driver_code}</p>

              <div className="tracking-detail-grid">
                <div>
                  <small>Remaining stops</small>
                  <strong>{selectedDriver.remaining_stops}</strong>
                </div>
                <div>
                  <small>Remaining parcels</small>
                  <strong>{selectedDriver.parcels_remaining}</strong>
                </div>
                <div>
                  <small>Estimated travel</small>
                  <strong>{selectedDriver.estimated_travel_minutes} min</strong>
                </div>
                <div>
                  <small>Available until</small>
                  <strong>{selectedDriver.available_until || 'Not supplied'}</strong>
                </div>
              </div>

              <div className="tracking-location">
                <small>Last supplied location</small>
                <b>{selectedDriver.current_location || 'Not supplied'}</b>
              </div>

              <div className="tracking-location">
                <small>Other delivery commitments</small>
                <b>{selectedDriver.other_deadlines || 'Not supplied'}</b>
              </div>
            </div>
          )}

          {selectedCase && (
            <div className="tracking-focused-case">
              <h4>Focused delivery case</h4>
              <b>{selectedCase.parcel_id}</b>
              <p>{selectedCase.delivery_location}</p>
              <small>{selectedCase.failed_reason}</small>
              {selectedDriver && (
                <p className="tracking-reference-note">
                  Dashed purple line is a visual reference between the selected
                  driver and case, not an assigned route.
                </p>
              )}
            </div>
          )}

          <div className="tracking-legend">
            <span><i className="legend-driver" /> Available driver</span>
            <span><i className="legend-case" /> Delivery case</span>
            <span><i className="legend-route" /> Illustrative driver path</span>
            <span><i className="legend-focus" /> Focused case reference</span>
          </div>
        </div>
      </div>

      <div className="tracking-update">
        <span className="tracking-dot" />
        Simulation refreshes every 2.5 seconds · Update cycle {tick}
      </div>

      <p className="tracking-disclaimer">
        Demonstration simulation only. Driver coordinates and route paths are
        illustrative and are not connected to real GPS, live road navigation
        or courier systems. Travel durations and availability are based on
        manually supplied demonstration records. No driver is automatically
        assigned or reassigned.
      </p>
    </section>
  );
}
