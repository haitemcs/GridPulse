// Same-origin API in production; separate local frontend server during development.
var API_BASE_URL = (window.location.port === "5500" || window.location.port === "5501")
  ? "http://127.0.0.1:8000"
  : "";

var elements = {
  totalVehicles: document.getElementById("total-vehicles"),
  availableVehicles: document.getElementById("available-vehicles"),
  inUseVehicles: document.getElementById("in-use-vehicles"),
  totalStations: document.getElementById("total-stations"),
  activeStations: document.getElementById("active-stations"),
  vehicleTable: document.getElementById("vehicle-table"),
  vehicleCount: document.getElementById("vehicle-count"),
  stationList: document.getElementById("station-list"),
  stationCount: document.getElementById("station-count"),
  search: document.getElementById("vehicle-search"),
  filter: document.getElementById("status-filter"),
  refresh: document.getElementById("refresh-button"),
  loginDialog: document.getElementById("login-dialog"),
  loginForm: document.getElementById("login-form"),
  loginError: document.getElementById("login-error"),
  authStatus: document.getElementById("auth-status"),
  liveIndicator: document.querySelector(".live-indicator"),
  profileName: document.getElementById("profile-name"),
  profileAvatar: document.getElementById("profile-avatar"),
  accountButton: document.getElementById("account-button"),
  logoutButton: document.getElementById("logout-button"),
  vehicleDialog: document.getElementById("vehicle-dialog"),
  stationDialog: document.getElementById("station-dialog"),
  editVehicleDialog: document.getElementById("edit-vehicle-dialog"),
  adminUserDialog: document.getElementById("admin-user-dialog"),
  reservationForm: document.getElementById("reservation-form"),
  reservationTable: document.getElementById("reservation-table"),
  maintenanceForm: document.getElementById("maintenance-form"),
  maintenanceTable: document.getElementById("maintenance-table"),
  stationMap: document.getElementById("station-map"),
  stationPicker: document.getElementById("station-picker")
};

var vehicles = [];
var stations = [];
var currentUser = null;
var reservations = [];
var maintenanceRequests = [];
var profileReservations = [];
var profileMaintenance = [];
var availabilityRequest = 0;
var stationMap = null;
var stationPickerMap = null;
var stationPickerMarker = null;
var editingStationId = null;

function isFleetManager() {
  return currentUser && (currentUser.role === "ADMIN" || currentUser.role === "FLEET_OPERATOR");
}

function isAdmin() {
  return currentUser && currentUser.role === "ADMIN";
}

function showMessage(element, message) {
  element.textContent = message || "";
}

function setConnection(connected) {
  elements.liveIndicator.classList.toggle("connected", connected);
  elements.liveIndicator.classList.toggle("error", !connected);
  elements.liveIndicator.lastChild.textContent = connected ? " API connected" : " API unavailable";
}

async function apiRequest(path, options) {
  options = options || {};
  var headers = { "Content-Type": "application/json" };
  var token = localStorage.getItem("gridpulse_token");

  if (token) headers.Authorization = "Bearer " + token;
  if (options.headers) {
    Object.keys(options.headers).forEach(function (key) {
      headers[key] = options.headers[key];
    });
  }

  var response = await fetch(API_BASE_URL + path, {
    method: options.method || "GET",
    headers: headers,
    body: options.body
  });

  if (!response.ok) {
    var message = "Request failed (" + response.status + ")";
    try {
      var data = await response.json();
      if (data.detail) message = data.detail;
    } catch (error) {}
    if (response.status === 401 && path !== "/auth/login") {
      localStorage.removeItem("gridpulse_token");
      currentUser = null;
      renderAccount();
    }
    throw new Error(message);
  }

  if (response.status === 204) return null;
  return response.json();
}

function escapeHTML(value) {
  return String(value == null ? "" : value)
    .replace(/&/g, "&amp;").replace(/</g, "&lt;")
    .replace(/>/g, "&gt;").replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function formatStatus(status) {
  return String(status || "UNKNOWN").replace(/_/g, " ").toLowerCase()
    .replace(/(^| )\w/g, function (letter) { return letter.toUpperCase(); });
}

function statusClass(status) {
  return String(status || "").toLowerCase().replace(/_/g, "-");
}

function renderAccount() {
  var signedIn = Boolean(currentUser);
  elements.profileName.textContent = signedIn ? currentUser.full_name : "Guest";
  elements.profileAvatar.textContent = signedIn
    ? currentUser.full_name.split(/\s+/).map(function (part) { return part[0]; }).join("").slice(0, 2).toUpperCase()
    : "GP";
  elements.authStatus.textContent = signedIn ? currentUser.role.replace(/_/g, " ") : "Not signed in";
  elements.accountButton.textContent = signedIn ? "↗" : "↗";
  elements.accountButton.setAttribute("aria-label", signedIn ? "Sign out" : "Sign in");
  elements.logoutButton.hidden = !signedIn;
  document.getElementById("login-button-top").hidden = signedIn;

  document.querySelectorAll(".admin-only").forEach(function (element) {
    element.hidden = !isAdmin();
  });
  document.querySelectorAll(".fleet-manager-only").forEach(function (element) {
    element.hidden = !isFleetManager();
  });

  document.getElementById("admin-banner").hidden = !isAdmin();
  document.getElementById("reservation-create-panel").hidden = !currentUser || currentUser.role !== "CUSTOMER";
  document.getElementById("maintenance-create-panel").hidden = !currentUser;
  document.getElementById("my-reservations-panel").hidden = !currentUser;
  document.getElementById("my-maintenance-panel").hidden = !currentUser;
  document.getElementById("account-settings").hidden = !currentUser || currentUser.role !== "CUSTOMER";
  var adminLink = document.getElementById("admin-nav-link");
  if (adminLink) adminLink.hidden = !isAdmin();
  var profilePage = document.getElementById("my-profile");
  if (profilePage) profilePage.hidden = !signedIn;
  if (signedIn) renderProfile();
  if (!signedIn && currentPage === "profile") currentPage = "overview";
  showPage(currentPage);
}

function renderVehicles() {
  var search = elements.search.value.trim().toLowerCase();
  var filter = elements.filter.value;
  var filtered = vehicles.filter(function (vehicle) {
    var text = [vehicle.model, vehicle.plate_number, vehicle.state].join(" ").toLowerCase();
    return text.includes(search) && (filter === "ALL" || vehicle.state === filter);
  });

  if (!filtered.length) {
    elements.vehicleTable.innerHTML = '<tr><td colspan="' + (isAdmin() ? 6 : 5) + '" class="table-message">No vehicles match your search.</td></tr>';
  } else {
    elements.vehicleTable.innerHTML = filtered.map(function (vehicle) {
      var battery = Math.max(0, Math.min(100, Number(vehicle.battery_level_percent) || 0));
      return '<tr>' +
        '<td><div class="vehicle-name"><span class="vehicle-symbol">▣</span><span>' + escapeHTML(vehicle.model) + '</span></div></td>' +
        '<td>' + escapeHTML(vehicle.plate_number) + '</td>' +
        '<td><div class="battery-cell"><div class="battery-label"><span>' + battery + '%</span></div><div class="battery-track"><div class="battery-fill ' + (battery < 25 ? "low" : "") + '" style="width:' + battery + '%"></div></div></div></td>' +
        '<td>' + (Number(vehicle.estimated_range_km) || 0).toLocaleString() + ' km</td>' +
        '<td><span class="status ' + statusClass(vehicle.state) + '">' + formatStatus(vehicle.state) + '</span></td>' +
        (isAdmin() ? '<td><button class="table-action" type="button" data-edit-vehicle="' + escapeHTML(vehicle.id) + '">Edit</button> <button class="table-action danger" type="button" data-delete-vehicle="' + escapeHTML(vehicle.id) + '">Delete</button></td>' : '') +
        '</tr>';
    }).join("");
  }
  elements.vehicleCount.textContent = "Showing " + filtered.length + " of " + vehicles.length + " vehicles";
}

function renderStations() {
  if (!stations.length) {
    elements.stationList.innerHTML = '<div class="table-message">No charging stations registered yet.</div>';
    return;
  }
  elements.stationList.innerHTML = stations.map(function (station) {
    return '<div class="station-item"><div class="station-symbol">⌁</div>' +
      '<div class="station-copy"><strong>' + escapeHTML(station.name) + '</strong><span>' + escapeHTML(station.location) + '</span></div>' +
      '<span class="' + ((station.status || (station.is_active ? "ACTIVE" : "OUT_OF_SERVICE")) === "ACTIVE" ? "station-active" : "station-inactive") + '">' +
      formatStatus(station.status || (station.is_active ? "ACTIVE" : "OUT_OF_SERVICE")) + '</span>' +
      (isAdmin() ? '<button class="table-action station-edit-button" type="button" data-edit-station="' + escapeHTML(station.id) + '">Map</button>' : '') + '</div>';
  }).join("");
}

function renderStats() {
  var available = vehicles.filter(function (v) { return v.state === "AVAILABLE"; }).length;
  var inUse = vehicles.filter(function (v) { return v.state === "IN_USE"; }).length;
  var active = stations.filter(function (s) { return s.is_active; }).length;
  elements.totalVehicles.textContent = vehicles.length;
  elements.availableVehicles.textContent = available;
  elements.inUseVehicles.textContent = inUse;
  elements.totalStations.textContent = stations.length;
  elements.activeStations.textContent = active;
  elements.stationCount.textContent = stations.length;
}

async function loadDashboard() {
  elements.refresh.disabled = true;
  elements.refresh.textContent = "...";
  try {
    var data = await Promise.all([apiRequest("/vehicles"), apiRequest("/stations")]);
    vehicles = data[0];
    stations = data[1];
    renderStats();
    renderVehicles();
    renderStations();
    renderStationMap();
    await populateModuleVehicleOptions();
    await loadUserModules();
    if (isAdmin()) await loadAdminUsers();
    renderAdminAnalytics();
    setConnection(true);
  } catch (error) {
    setConnection(false);
    elements.vehicleTable.innerHTML = '<tr><td colspan="6" class="table-message">Could not load vehicles. Start the API and refresh.</td></tr>';
    elements.stationList.innerHTML = '<div class="table-message">Could not load stations.</div>';
    if (elements.stationMap) document.getElementById("map-footnote").textContent = "Could not load station locations.";
    elements.vehicleCount.textContent = "Waiting for API connection";
    console.error("GridPulse dashboard:", error);
  } finally {
    elements.refresh.disabled = false;
    elements.refresh.textContent = "↻";
  }
}

function toLocalDateTime(value) {
  if (!value) return "";
  var date = new Date(value);
  var local = new Date(date.getTime() - date.getTimezoneOffset() * 60000);
  return local.toISOString().slice(0, 16);
}

function formatDateTime(value) {
  if (!value) return "—";
  return new Date(value).toLocaleString();
}

function shortId(value) {
  return value ? value.slice(0, 8) : "—";
}

// Set a default one-hour booking period, rounded to the next 15 minutes.
function setDefaultReservationPeriod() {
  var startInput = document.getElementById("reservation-start");
  var endInput = document.getElementById("reservation-end");

  // Keep the dates already selected by the user.
  if (startInput.value && endInput.value) return;

  var start = new Date(Date.now() + 3600000);
  start.setMinutes(Math.ceil(start.getMinutes() / 15) * 15, 0, 0);

  var end = new Date(start.getTime() + 3600000);

  startInput.value = toLocalDateTime(start.toISOString());
  endInput.value = toLocalDateTime(end.toISOString());
}

// Fill the vehicle list used by the maintenance form.
async function populateModuleVehicleOptions() {
  var vehicleSelect = document.getElementById("maintenance-vehicle");

  vehicleSelect.innerHTML = vehicles.map(function (vehicle) {
    return '<option value="' + escapeHTML(vehicle.id) + '">' +
      escapeHTML(vehicle.model) + ' — ' +
      escapeHTML(vehicle.plate_number) + '</option>';
  }).join("") || '<option value="">No vehicles registered</option>';

  setDefaultReservationPeriod();
  await refreshAvailableVehicles();

  var submitButton = document.querySelector(
    "#maintenance-form button[type='submit']"
  );
  submitButton.disabled = !vehicles.length;
}

// Ask the backend which vehicles are free for the selected dates.
async function refreshAvailableVehicles() {
  var startValue = document.getElementById("reservation-start").value;
  var endValue = document.getElementById("reservation-end").value;
  var vehicleSelect = document.getElementById("reservation-vehicle");
  var submitButton = document.querySelector(
    "#reservation-form button[type='submit']"
  );
  var note = document.getElementById("availability-note");

  // Each request gets an ID so an older response cannot replace a newer one.
  var requestId = ++availabilityRequest;

  if (!startValue || !endValue) {
    vehicleSelect.innerHTML = '<option value="">Choose a booking period first</option>';
    submitButton.disabled = true;
    note.textContent = "Choose start and end times to check availability.";
    return;
  }

  var start = new Date(startValue);
  var end = new Date(endValue);
  var invalidDates =
    !Number.isFinite(start.getTime()) ||
    !Number.isFinite(end.getTime()) ||
    start <= new Date() ||
    end <= start;

  if (invalidDates) {
    vehicleSelect.innerHTML = '<option value="">Choose a valid future period</option>';
    submitButton.disabled = true;
    note.textContent = "The start must be in the future and the end must be later.";
    return;
  }

  vehicleSelect.innerHTML = '<option value="">Checking availability…</option>';
  submitButton.disabled = true;
  note.textContent = "Checking reservations, maintenance and vehicle status…";

  try {
    var url = "/vehicles/available?start_at=" +
      encodeURIComponent(start.toISOString()) +
      "&end_at=" + encodeURIComponent(end.toISOString());

    var available = await apiRequest(url);

    // Ignore this result if the user has already selected another period.
    if (requestId !== availabilityRequest) return;

    vehicleSelect.innerHTML = available.map(function (vehicle) {
      return '<option value="' + escapeHTML(vehicle.id) + '">' +
        escapeHTML(vehicle.model) + ' — ' +
        escapeHTML(vehicle.plate_number) + ' · ' +
        Number(vehicle.estimated_range_km).toLocaleString() + ' km</option>';
    }).join("") || '<option value="">No vehicles available for this period</option>';

    submitButton.disabled = !available.length;
    note.textContent = available.length +
      " genuinely available vehicle" +
      (available.length === 1 ? "" : "s") +
      " for this period.";
  } catch (error) {
    if (requestId !== availabilityRequest) return;

    vehicleSelect.innerHTML = '<option value="">Availability check failed</option>';
    submitButton.disabled = true;
    note.textContent = error.message;
  }
}

// Load all accounts for the administrator's account-management table.
async function loadAdminUsers() {
  var tableBody = document.getElementById("admin-users-table");

  try {
    var users = await apiRequest("/admin/users");

    if (!users.length) {
      tableBody.innerHTML =
        '<tr><td colspan="6" class="table-message">No accounts found.</td></tr>';
      return;
    }

    tableBody.innerHTML = users.map(function (user) {
      var active = user.is_active;
      var canManage = user.role !== "ADMIN";
      var statusClassName = active ? "completed" : "cancelled";
      var statusText = active ? "Active" : "Inactive";
      var actionButton = "Protected";

      if (canManage) {
        var actionText = active ? "Deactivate" : "Reactivate";
        actionButton =
          '<button class="table-action" type="button" ' +
          'data-account-id="' + escapeHTML(user.id) + '" ' +
          'data-account-active="' + String(active) + '">' +
          actionText + '</button> ' +
          '<button class="table-action danger" type="button" ' +
          'data-delete-account="' + escapeHTML(user.id) + '">Delete</button>';
      }

      return '<tr>' +
        '<td>' + escapeHTML(user.full_name) + '</td>' +
        '<td>' + escapeHTML(user.email) + '</td>' +
        '<td>' + formatStatus(user.role) + '</td>' +
        '<td>' + escapeHTML(user.employee_id || user.license_number || "—") + '</td>' +
        '<td><span class="status ' + statusClassName + '">' +
        statusText + '</span></td>' +
        '<td>' + actionButton + '</td>' +
        '</tr>';
    }).join("");
  } catch (error) {
    tableBody.innerHTML =
      '<tr><td colspan="6" class="table-message">' +
      escapeHTML(error.message) + '</td></tr>';
  }
}

async function loadUserModules() {
  if (!currentUser) {
    reservations = [];
    maintenanceRequests = [];
    profileReservations = [];
    profileMaintenance = [];
    elements.reservationTable.innerHTML = '<tr><td colspan="6" class="table-message">Sign in to view reservations.</td></tr>';
    elements.maintenanceTable.innerHTML = '<tr><td colspan="6" class="table-message">Sign in to view maintenance requests.</td></tr>';
    renderProfile();
    return;
  }

  try {
    var personalData = await Promise.all([
      apiRequest("/reservations/me"),
      apiRequest("/maintenance/me")
    ]);
    profileReservations = personalData[0];
    profileMaintenance = personalData[1];

    if (isAdmin()) {
      reservations = await apiRequest("/admin/reservations");
      renderReservations();
      maintenanceRequests = await apiRequest("/admin/maintenance");
      renderMaintenance();
    } else {
      reservations = profileReservations;
      maintenanceRequests = profileMaintenance;
      renderReservations();
      renderMaintenance();
    }
    renderProfile();
  } catch (error) {
    console.error("GridPulse reservations/maintenance:", error);
    elements.reservationTable.innerHTML = '<tr><td colspan="9" class="table-message">Could not load reservations.</td></tr>';
    elements.maintenanceTable.innerHTML = '<tr><td colspan="7" class="table-message">Could not load maintenance requests.</td></tr>';
    document.getElementById("profile-reservations-table").innerHTML = '<tr><td colspan="5" class="table-message">Could not load your reservations.</td></tr>';
    document.getElementById("profile-maintenance-table").innerHTML = '<tr><td colspan="5" class="table-message">Could not load your maintenance activity.</td></tr>';
  }
}

function renderProfile() {
  var section = document.getElementById("my-profile");
  if (!section || !currentUser) return;
  document.getElementById("profile-page-name").textContent = currentUser.full_name || "User";
  document.getElementById("profile-page-email").textContent = currentUser.email || "—";
  document.getElementById("profile-page-role").textContent = String(currentUser.role || "USER").replace(/_/g, " ");
  document.getElementById("profile-page-avatar").textContent = (currentUser.full_name || "GP").split(/\s+/).map(function (part) { return part[0]; }).join("").slice(0, 2).toUpperCase();

  // Group reservations by vehicle to build the user's vehicle history.
  var usedVehicles = {};

  profileReservations.forEach(function (reservation) {
    var vehicle = vehicles.find(function (item) {
      return item.id === reservation.vehicle_id;
    }) || {};

    var vehicleId = reservation.vehicle_id;

    if (!usedVehicles[vehicleId]) {
      usedVehicles[vehicleId] = {
        model: vehicle.model || reservation.vehicle_model || "Vehicle",
        plate: vehicle.plate_number || reservation.plate_number || "—",
        count: 0,
        last: reservation.start_at
      };
    }

    usedVehicles[vehicleId].count++;

    // Keep the most recent reservation date for this vehicle.
    if (new Date(reservation.start_at) > new Date(usedVehicles[vehicleId].last)) {
      usedVehicles[vehicleId].last = reservation.start_at;
    }
  });

  var vehicleRows = Object.keys(usedVehicles).map(function (vehicleId) {
    return usedVehicles[vehicleId];
  });
  document.getElementById("profile-reservation-count").textContent = profileReservations.length;
  document.getElementById("profile-vehicle-count").textContent = vehicleRows.length;
  document.getElementById("profile-maintenance-count").textContent = profileMaintenance.length;

  // Show every distinct vehicle in the user's reservation history.
  document.getElementById("profile-vehicles-table").innerHTML =
    vehicleRows.length
      ? vehicleRows.map(function (vehicle) {
          return '<tr>' +
            '<td>' + escapeHTML(vehicle.model) + '</td>' +
            '<td>' + escapeHTML(vehicle.plate) + '</td>' +
            '<td>' + vehicle.count + '</td>' +
            '<td>' + formatDateTime(vehicle.last) + '</td>' +
            '</tr>';
        }).join("")
      : '<tr><td colspan="4" class="table-message">' +
        'No vehicle use is recorded yet. Vehicles you reserve will appear here.' +
        '</td></tr>';

  // Show the customer's complete reservation history.
  document.getElementById("profile-reservations-table").innerHTML =
    profileReservations.length
      ? profileReservations.map(function (reservation) {
          var vehicle = vehicles.find(function (item) {
            return item.id === reservation.vehicle_id;
          }) || {};

          var model = vehicle.model || reservation.vehicle_model || "Vehicle";
          var plate = vehicle.plate_number || reservation.plate_number || "—";

          return '<tr>' +
            '<td>' + escapeHTML(model) + '</td>' +
            '<td>' + escapeHTML(plate) + '</td>' +
            '<td>' + formatDateTime(reservation.start_at) + '</td>' +
            '<td>' + formatDateTime(reservation.end_at) + '</td>' +
            '<td><span class="status ' + statusClass(reservation.status) + '">' +
            formatStatus(reservation.status) + '</span></td>' +
            '</tr>';
        }).join("")
      : '<tr><td colspan="5" class="table-message">' +
        'No reservations found for this account.</td></tr>';

  // Show maintenance issues reported by this user.
  document.getElementById("profile-maintenance-table").innerHTML =
    profileMaintenance.length
      ? profileMaintenance.map(function (request) {
          return '<tr>' +
            '<td>' + escapeHTML(request.vehicle_model || "Vehicle") +
            '<br><span class="muted-cell">' +
            escapeHTML(request.plate_number || "—") + '</span></td>' +
            '<td class="issue-cell">' + escapeHTML(request.description) + '</td>' +
            '<td>' + formatStatus(request.priority) + '</td>' +
            '<td><span class="status ' + statusClass(request.status) + '">' +
            formatStatus(request.status) + '</span></td>' +
            '<td>' + formatDateTime(request.created_at) + '</td>' +
            '</tr>';
        }).join("")
      : '<tr><td colspan="5" class="table-message">' +
        'You have not reported any maintenance issues.</td></tr>';
}

function renderReservations() {
  var head = document.getElementById("reservation-head");
  if (isAdmin()) {
    document.getElementById("reservation-table-title").textContent = "All reservations";
    document.getElementById("reservation-table-description").textContent = "Customer, vehicle, booking period and reservation status.";
    head.innerHTML = '<tr><th>RESERVATION ID</th><th>CUSTOMER ID</th><th>CUSTOMER</th><th>EMAIL</th><th>VEHICLE</th><th>PLATE</th><th>STATION</th><th>START</th><th>END</th><th>STATUS</th><th>CREATED</th><th>ACTION</th></tr>';
    elements.reservationTable.innerHTML = reservations.length ? reservations.map(function (item) {
      return '<tr><td title="' + escapeHTML(item.id) + '">' + escapeHTML(item.id) + '</td>' +
        '<td title="' + escapeHTML(item.customer_id) + '">' + escapeHTML(item.customer_id) + '</td>' +
        '<td>' + escapeHTML(item.customer_name) + '</td><td>' + escapeHTML(item.customer_email) + '</td>' +
        '<td>' + escapeHTML(item.vehicle_model) + '</td><td>' + escapeHTML(item.plate_number) + '</td><td>' + escapeHTML(item.station_name) + '</td>' +
        '<td>' + formatDateTime(item.start_at) + '</td><td>' + formatDateTime(item.end_at) + '</td>' +
        '<td><span class="status ' + statusClass(item.status) + '">' + formatStatus(item.status) + '</span></td>' +
        '<td>' + formatDateTime(item.created_at) + '</td>' +
        '<td><button class="table-action danger" type="button" data-delete-reservation="' + escapeHTML(item.id) + '">Delete</button></td></tr>';
    }).join("") : '<tr><td colspan="12" class="table-message">No reservations have been made yet.</td></tr>';
  } else {
    document.getElementById("reservation-table-title").textContent = "My reservations";
    document.getElementById("reservation-table-description").textContent = "Your booking history and current reservations.";
    head.innerHTML = '<tr><th>RESERVATION ID</th><th>VEHICLE</th><th>PLATE</th><th>START</th><th>END</th><th>STATUS</th></tr>';
    elements.reservationTable.innerHTML = reservations.length ? reservations.map(function (item) {
      var vehicle = vehicles.find(function (v) { return v.id === item.vehicle_id; }) || {};
      var canCancel=item.status==="CONFIRMED"&&new Date(item.start_at)>new Date();
      return '<tr><td title="'+escapeHTML(item.id)+'">'+shortId(item.id)+'</td>'+'<td>'+escapeHTML(vehicle.model||item.vehicle_id)+'</td><td>'+escapeHTML(vehicle.plate_number||"—")+'</td>'+'<td>'+formatDateTime(item.start_at)+'</td><td>'+formatDateTime(item.end_at)+'</td>'+'<td><span class="status '+statusClass(item.status)+'">'+formatStatus(item.status)+'</span>'+(canCancel?' <button class="table-action" type="button" data-cancel-reservation="'+escapeHTML(item.id)+'">Cancel</button>':'')+'</td></tr>';
    }).join("") : '<tr><td colspan="6" class="table-message">You have no reservations yet.</td></tr>';
  }
}

// Calculate and display the main fleet statistics for administrators.
function renderAdminAnalytics() {
  var panel = document.getElementById("admin-analytics");

  if (!panel || !isAdmin()) return;

  // Count reservations by status.
  var count = {
    CONFIRMED: 0,
    ACTIVE: 0,
    COMPLETED: 0,
    CANCELLED: 0
  };

  reservations.forEach(function (reservation) {
    if (count[reservation.status] !== undefined) {
      count[reservation.status]++;
    }
  });

  // Count open and urgent maintenance reports.
  var openStatuses = ["OPEN", "SCHEDULED", "IN_PROGRESS"];
  var openMaintenance = maintenanceRequests.filter(function (request) {
    return openStatuses.includes(request.status);
  }).length;

  var urgentMaintenance = maintenanceRequests.filter(function (request) {
    var urgent = ["HIGH", "URGENT"].includes(request.priority);
    return urgent && openStatuses.includes(request.status);
  }).length;

  // Count stations that are currently active.
  var activeStations = stations.filter(function (station) {
    var status = station.status ||
      (station.is_active ? "ACTIVE" : "OUT_OF_SERVICE");
    return status === "ACTIVE";
  }).length;

  // Count how many reservations each vehicle model has.
  var vehicleUsage = {};

  reservations.forEach(function (reservation) {
    var model = reservation.vehicle_model;
    vehicleUsage[model] = (vehicleUsage[model] || 0) + 1;
  });

  var mostReserved = Object.keys(vehicleUsage)
    .sort(function (first, second) {
      return vehicleUsage[second] - vehicleUsage[first];
    })
    .slice(0, 5);

  var availableVehicles = vehicles.filter(function (vehicle) {
    return vehicle.state === "AVAILABLE";
  }).length;

  var availableChargers = stations.reduce(function (total, station) {
    return total + Number(station.available_chargers || 0);
  }, 0);

  // Build the same dashboard cards with the calculated values.
  var cards =
    '<div class="analytics-grid">' +
      '<article class="analytics-card">' +
        '<span>Fleet vehicles</span><strong>' + vehicles.length + '</strong>' +
        '<small>' + availableVehicles + ' currently marked available</small>' +
      '</article>' +
      '<article class="analytics-card">' +
        '<span>Reservations</span><strong>' + reservations.length + '</strong>' +
        '<small>' + count.CONFIRMED + ' confirmed · ' + count.ACTIVE +
        ' active · ' + count.COMPLETED + ' completed · ' +
        count.CANCELLED + ' cancelled</small>' +
      '</article>' +
      '<article class="analytics-card">' +
        '<span>Maintenance</span><strong>' + openMaintenance + '</strong>' +
        '<small>' + urgentMaintenance + ' high/urgent open reports</small>' +
      '</article>' +
      '<article class="analytics-card">' +
        '<span>Charging stations</span><strong>' + stations.length + '</strong>' +
        '<small>' + activeStations + ' active · ' + availableChargers +
        ' charging points available</small>' +
      '</article>' +
    '</div>';

  var usageList = mostReserved.length
    ? '<ol>' + mostReserved.map(function (model) {
        return '<li>' + escapeHTML(model) +
          '<span>' + vehicleUsage[model] + ' bookings</span></li>';
      }).join("") + '</ol>'
    : '<p>No reservation activity yet.</p>';

  panel.innerHTML = cards +
    '<div class="analytics-usage">' +
      '<strong>Most reserved vehicles</strong>' + usageList +
    '</div>';
}

function renderMaintenance() {
  var head = document.getElementById("maintenance-head");
  if (isAdmin()) {
    document.getElementById("maintenance-table-title").textContent = "All maintenance requests";
    document.getElementById("maintenance-table-description").textContent = "Review issues reported by users and update their progress.";
    head.innerHTML = '<tr><th>REQUEST ID</th><th>USER ID</th><th>REPORTED BY</th><th>VEHICLE</th><th>ISSUE</th><th>PRIORITY</th><th>STATUS</th><th>SCHEDULED</th><th>REPORTED</th><th>ACTION</th></tr>';
    elements.maintenanceTable.innerHTML = maintenanceRequests.length ? maintenanceRequests.map(function (item) {
      return '<tr><td title="' + escapeHTML(item.id) + '">' + escapeHTML(item.id) + '</td>' +
        '<td title="' + escapeHTML(item.reported_by_id) + '">' + escapeHTML(item.reported_by_id) + '</td>' +
        '<td>' + escapeHTML(item.reporter_name) + '<br><span class="muted-cell">' + escapeHTML(item.reporter_email) + '</span></td>' +
        '<td>' + escapeHTML(item.vehicle_model) + '<br><span class="muted-cell">' + escapeHTML(item.plate_number) + '</span></td>' +
        '<td class="issue-cell">' + escapeHTML(item.description) + '</td><td>' + formatStatus(item.priority) + '</td>' +
        '<td><select class="table-select" data-maintenance-status="' + escapeHTML(item.id) + '">' +
        ["OPEN","SCHEDULED","IN_PROGRESS","COMPLETED","CANCELLED"].map(function (status) {
          return '<option value="' + status + '"' + (item.status === status ? " selected" : "") + '>' + formatStatus(status) + '</option>';
        }).join("") + '</select></td>' +
        '<td><input class="table-input" type="datetime-local" data-maintenance-schedule="' + escapeHTML(item.id) + '" value="' + toLocalDateTime(item.scheduled_at) + '"></td><td>' + formatDateTime(item.created_at) + '</td>' +
        '<td><button class="table-action" type="button" data-save-maintenance="' + escapeHTML(item.id) + '">Save</button></td></tr>';
    }).join("") : '<tr><td colspan="10" class="table-message">No maintenance requests have been submitted.</td></tr>';
  } else {
    document.getElementById("maintenance-table-title").textContent = "My maintenance requests";
    document.getElementById("maintenance-table-description").textContent = "Requests you have submitted.";
    head.innerHTML = '<tr><th>REQUEST ID</th><th>VEHICLE</th><th>ISSUE</th><th>PRIORITY</th><th>STATUS</th><th>REPORTED</th></tr>';
    elements.maintenanceTable.innerHTML = maintenanceRequests.length ? maintenanceRequests.map(function (item) {
      return '<tr><td title="' + escapeHTML(item.id) + '">' + shortId(item.id) + '</td>' +
        '<td>' + escapeHTML(item.vehicle_model) + '<br><span class="muted-cell">' + escapeHTML(item.plate_number) + '</span></td>' +
        '<td class="issue-cell">' + escapeHTML(item.description) + '</td><td>' + formatStatus(item.priority) + '</td>' +
        '<td><span class="status ' + statusClass(item.status) + '">' + formatStatus(item.status) + '</span></td>' +
        '<td>' + formatDateTime(item.created_at) + '</td></tr>';
    }).join("") : '<tr><td colspan="6" class="table-message">No maintenance requests yet.</td></tr>';
  }
}

async function createReservation(event) {
  event.preventDefault();
  var button = event.submitter;
  button.disabled = true;
  button.textContent = "Creating reservation...";
  showMessage(document.getElementById("reservation-error"), "");
  try {
    var start = new Date(document.getElementById("reservation-start").value);
    var end = new Date(document.getElementById("reservation-end").value);
    if (Number.isNaN(start.getTime()) || Number.isNaN(end.getTime()) || end <= start || start <= new Date()) {
      throw new Error("Choose a future start time and an end time later than the start.");
    }
    await apiRequest("/reservations", {
      method: "POST",
      body: JSON.stringify({
        vehicle_id: document.getElementById("reservation-vehicle").value,
        start_at: start.toISOString(),
        end_at: end.toISOString()
      })
    });
    elements.reservationForm.reset();
    await loadDashboard();
  } catch (error) {
    showMessage(document.getElementById("reservation-error"), error.message);
  } finally {
    button.disabled = false;
    button.textContent = "Create reservation";
  }
}

async function createMaintenance(event) {
  event.preventDefault();
  var button = event.submitter;
  button.disabled = true;
  button.textContent = "Submitting report...";
  showMessage(document.getElementById("maintenance-error"), "");
  try {
    await apiRequest("/maintenance", {
      method: "POST",
      body: JSON.stringify({
        vehicle_id: document.getElementById("maintenance-vehicle").value,
        description: document.getElementById("maintenance-description").value.trim(),
        priority: document.getElementById("maintenance-priority").value
      })
    });
    elements.maintenanceForm.reset();
    await loadDashboard();
  } catch (error) {
    showMessage(document.getElementById("maintenance-error"), error.message);
  } finally {
    button.disabled = false;
    button.textContent = "Submit maintenance request";
  }
}

async function saveMaintenanceStatus(requestId) {
  var select = document.querySelector('[data-maintenance-status="' + requestId + '"]');
  var button = document.querySelector('[data-save-maintenance="' + requestId + '"]');
  button.disabled = true;
  try {
    await apiRequest("/admin/maintenance/" + encodeURIComponent(requestId), {
      method: "PATCH",
      body: JSON.stringify({
        status: select.value,
        scheduled_at: document.querySelector('[data-maintenance-schedule="' + requestId + '"]').value
          ? new Date(document.querySelector('[data-maintenance-schedule="' + requestId + '"]').value).toISOString()
          : null
      })
    });
    await loadUserModules();
  } catch (error) {
    alert(error.message);
  } finally {
    button.disabled = false;
  }
}

async function loadProfile() {
  var token = localStorage.getItem("gridpulse_token");
  if (!token) {
    currentUser = null;
    renderAccount();
    return;
  }
  try {
    currentUser = await apiRequest("/auth/me");
  } catch (error) {
    currentUser = null;
    localStorage.removeItem("gridpulse_token");
  }
  renderAccount();
}

function openDialog(dialog) {
  dialog.showModal();
}

function openLogin() {
  showMessage(elements.loginError, "");
  openDialog(elements.loginDialog);
}

async function registerCustomer(event) {
  event.preventDefault();
  var button = event.submitter;
  button.disabled = true;
  showMessage(document.getElementById("register-error"), "");
  try {
    var payload = {
      full_name: document.getElementById("register-name").value.trim(),
      email: document.getElementById("register-email").value.trim(),
      license_number: document.getElementById("register-license").value.trim(),
      password: document.getElementById("register-password").value,
      role: "CUSTOMER"
    };
    await apiRequest("/auth/register", {
      method: "POST",
      body: JSON.stringify(payload)
    });
    var result = await apiRequest("/auth/login", {
      method: "POST",
      body: JSON.stringify({ email: payload.email, password: payload.password })
    });
    localStorage.setItem("gridpulse_token", result.access_token);
    await loadProfile();
    document.getElementById("register-dialog").close();
    document.getElementById("register-form").reset();
    await loadDashboard();
  } catch (error) {
    showMessage(document.getElementById("register-error"), error.message);
  } finally {
    button.disabled = false;
  }
}

async function signIn(event) {
  event.preventDefault();
  var button = document.getElementById("submit-login");
  button.disabled = true;
  button.textContent = "Signing in...";
  showMessage(elements.loginError, "");

  try {
    var result = await apiRequest("/auth/login", {
      method: "POST",
      body: JSON.stringify({
        email: document.getElementById("email").value.trim(),
        password: document.getElementById("password").value
      })
    });
    localStorage.setItem("gridpulse_token", result.access_token);
    await loadProfile();
    if (!currentUser) throw new Error("Your profile could not be loaded. Please sign in again.");
    elements.loginDialog.close();
    elements.loginForm.reset();
    await loadDashboard();
  } catch (error) {
    showMessage(elements.loginError, error.message);
  } finally {
    button.disabled = false;
    button.textContent = "Sign in";
  }
}

function openVehicleDialog() {
  showMessage(document.getElementById("vehicle-error"), "");
  var select = document.getElementById("vehicle-station");
  select.innerHTML = stations.map(function (station) {
    return '<option value="' + escapeHTML(station.id) + '">' + escapeHTML(station.name) + ' — ' + escapeHTML(station.location) + '</option>';
  }).join("");
  if (!stations.length) {
    showMessage(document.getElementById("vehicle-error"), "Create a charging station before adding a vehicle.");
  }
  openDialog(elements.vehicleDialog);
}

async function createVehicle(event) {
  event.preventDefault();
  var button = event.submitter;
  button.disabled = true;
  showMessage(document.getElementById("vehicle-error"), "");
  try {
    await apiRequest("/vehicles", {
      method: "POST",
      body: JSON.stringify({
        model: document.getElementById("vehicle-model").value.trim(),
        plate_number: document.getElementById("vehicle-plate").value.trim(),
        battery_level_percent: Number(document.getElementById("vehicle-battery").value),
        estimated_range_km: Number(document.getElementById("vehicle-range").value),
        station_id: document.getElementById("vehicle-station").value
      })
    });
    elements.vehicleDialog.close();
    document.getElementById("vehicle-form").reset();
    await loadDashboard();
  } catch (error) {
    showMessage(document.getElementById("vehicle-error"), error.message);
  } finally {
    button.disabled = false;
  }
}

function setStationPickerPosition(lat, lng) {
  document.getElementById("station-latitude").value = Number(lat).toFixed(6);
  document.getElementById("station-longitude").value = Number(lng).toFixed(6);
  if (stationPickerMarker) stationPickerMarker.setLatLng([lat, lng]);
}

function initializeStationPicker() {
  if (!window.L || stationPickerMap) return;
  stationPickerMap = L.map("station-picker").setView([36.90, 7.75], 12);
  L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 19,
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
  }).addTo(stationPickerMap);
  stationPickerMap.on("click", function (event) {
    var point = event.latlng;
    if (!stationPickerMarker) stationPickerMarker = L.marker(point).addTo(stationPickerMap);
    setStationPickerPosition(point.lat, point.lng);
  });
  document.getElementById("station-latitude").addEventListener("change", syncPickerFromInputs);
  document.getElementById("station-longitude").addEventListener("change", syncPickerFromInputs);
}

function syncPickerFromInputs() {
  var lat = Number(document.getElementById("station-latitude").value);
  var lng = Number(document.getElementById("station-longitude").value);
  if (!Number.isFinite(lat) || !Number.isFinite(lng) || Math.abs(lat) > 90 || Math.abs(lng) > 180) return;
  if (!stationPickerMarker) stationPickerMarker = L.marker([lat, lng]).addTo(stationPickerMap);
  else stationPickerMarker.setLatLng([lat, lng]);
  stationPickerMap.setView([lat, lng], Math.max(stationPickerMap.getZoom(), 13));
}

function openStationDialog(station) {
  editingStationId = station ? station.id : null;
  document.getElementById("station-form").reset();
  document.getElementById("station-name").value = station ? station.name : "";
  document.getElementById("station-location").value = station ? station.location : "";
  document.getElementById("station-virtual").checked = station ? Boolean(station.is_virtual) : true;
  var stationStatus = station
    ? (station.status || (station.is_active ? "ACTIVE" : "OUT_OF_SERVICE"))
    : "ACTIVE";

  document.getElementById("station-status").value = stationStatus;
  document.getElementById("station-chargers").value =
    station ? station.charger_count : 8;
  document.getElementById("station-available-chargers").value =
    station ? station.available_chargers : 8;
  document.getElementById("station-power").value =
    station ? station.charging_power_kw : 150;
  document.getElementById("station-submit").textContent = station ? "Save station" : "Create station";
  showMessage(document.getElementById("station-error"), "");
  document.getElementById("station-latitude").value = station && station.latitude != null ? station.latitude : "36.900000";
  document.getElementById("station-longitude").value = station && station.longitude != null ? station.longitude : "7.750000";
  openDialog(elements.stationDialog);
  initializeStationPicker();
  setTimeout(function () {
    stationPickerMap.invalidateSize();
    var lat = Number(document.getElementById("station-latitude").value);
    var lng = Number(document.getElementById("station-longitude").value);
    if (!stationPickerMarker) stationPickerMarker = L.marker([lat, lng]).addTo(stationPickerMap);
    else stationPickerMarker.setLatLng([lat, lng]);
    stationPickerMap.setView([lat, lng], 13);
  }, 100);
}

async function createStation(event) {
  event.preventDefault();
  var button = event.submitter;
  button.disabled = true;
  showMessage(document.getElementById("station-error"), "");
  var payload = {
    name: document.getElementById("station-name").value.trim(),
    location: document.getElementById("station-location").value.trim(),
    latitude: Number(document.getElementById("station-latitude").value),
    longitude: Number(document.getElementById("station-longitude").value),
    is_virtual: document.getElementById("station-virtual").checked,
    status: document.getElementById("station-status").value,
    charger_count: Number(document.getElementById("station-chargers").value),
    available_chargers: Number(
      document.getElementById("station-available-chargers").value
    ),
    charging_power_kw: Number(document.getElementById("station-power").value)
  };
  try {
    await apiRequest(editingStationId ? "/stations/" + encodeURIComponent(editingStationId) : "/stations", {
      method: editingStationId ? "PATCH" : "POST",
      body: JSON.stringify(payload)
    });
    elements.stationDialog.close();
    editingStationId = null;
    await loadDashboard();
  } catch (error) {
    showMessage(document.getElementById("station-error"), error.message);
  } finally {
    button.disabled = false;
  }
}

function renderStationMap() {
  if (!window.L || !elements.stationMap) return;
  if (!stationMap) {
    stationMap = L.map("station-map").setView([36.90, 7.75], 11);
    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      maxZoom: 19,
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
    }).addTo(stationMap);
  }
  stationMap.eachLayer(function (layer) {
    if (layer instanceof L.Marker || layer instanceof L.CircleMarker) stationMap.removeLayer(layer);
  });
  var located = stations.filter(function (station) {
    return station.latitude != null && station.longitude != null;
  });
  located.forEach(function (station) {
    var marker = L.circleMarker([station.latitude, station.longitude], {
      radius: 9,
      color: station.is_virtual ? "#16865c" : "#397da5",
      fillColor: station.is_virtual ? "#26ad78" : "#5b9fc5",
      fillOpacity: 0.9,
      weight: 2
    }).addTo(stationMap);
    var status = station.status ||
      (station.is_active ? "ACTIVE" : "OUT_OF_SERVICE");

    // Build the information shown when a user clicks a station marker.
    var popup =
      '<div class="station-popup">' +
        '<strong>' + escapeHTML(station.name) + '</strong>' +
        '<div class="muted-cell">Station ID: ' + escapeHTML(station.id) + '</div>' +
        '<p>' + escapeHTML(station.location) + '</p>' +
        '<div><b>Status:</b> ' + formatStatus(status) + '</div>' +
        '<div><b>Charging points:</b> ' +
          Number(station.available_chargers || 0) + ' available / ' +
          Number(station.charger_count || 0) + ' total</div>' +
        '<div><b>Power:</b> ' +
          Number(station.charging_power_kw || 0) + ' kW</div>' +
        '<div><b>Coordinates:</b> ' +
          Number(station.latitude).toFixed(5) + ', ' +
          Number(station.longitude).toFixed(5) + '</div>' +
        '<div>' +
          (station.is_virtual
            ? 'Virtual demonstration station'
            : 'Physical station') +
        '</div>' +
        (isAdmin()
          ? '<button class="map-popup-edit" type="button" data-map-edit="' +
            escapeHTML(station.id) + '">Edit station</button>'
          : '') +
      '</div>';

    marker.bindPopup(popup);
  });
  if (located.length) {
    var bounds = L.latLngBounds(located.map(function (station) { return [station.latitude, station.longitude]; }));
    stationMap.fitBounds(bounds.pad(0.18), { maxZoom: 14 });
  } else {
    stationMap.setView([36.90, 7.75], 11);
  }
  var missing = stations.length - located.length;
  document.getElementById("map-footnote").textContent = located.length + " of " + stations.length + " stations mapped" + (missing ? " · " + missing + " need coordinates (use the Map button in the station list)." : "");
}

function openEditVehicle(vehicleId) {
  var vehicle = vehicles.find(function (item) { return item.id === vehicleId; });
  if (!vehicle) return;
  document.getElementById("edit-vehicle-id").value = vehicle.id;
  document.getElementById("edit-vehicle-model").value = vehicle.model;
  document.getElementById("edit-vehicle-battery").value = vehicle.battery_level_percent;
  document.getElementById("edit-vehicle-range").value = vehicle.estimated_range_km;
  document.getElementById("edit-vehicle-state").value = vehicle.state;
  showMessage(document.getElementById("edit-vehicle-error"), "");
  openDialog(elements.editVehicleDialog);
}

async function updateVehicle(event) {
  event.preventDefault();
  var button = event.submitter;
  button.disabled = true;
  showMessage(document.getElementById("edit-vehicle-error"), "");
  var id = document.getElementById("edit-vehicle-id").value;
  try {
    await apiRequest("/vehicles/" + encodeURIComponent(id), {
      method: "PATCH",
      body: JSON.stringify({
        model: document.getElementById("edit-vehicle-model").value.trim(),
        battery_level_percent: Number(document.getElementById("edit-vehicle-battery").value),
        estimated_range_km: Number(document.getElementById("edit-vehicle-range").value),
        state: document.getElementById("edit-vehicle-state").value
      })
    });
    elements.editVehicleDialog.close();
    await loadDashboard();
  } catch (error) {
    showMessage(document.getElementById("edit-vehicle-error"), error.message);
  } finally {
    button.disabled = false;
  }
}


 // Navigation between independent workspace pages.
var currentPage = window.location.hash.slice(1) || "overview";

function showPage(pageName) {
  var allowedPages = ["overview", "fleet", "reservations", "maintenance", "admin", "profile"];
  if (allowedPages.indexOf(pageName) === -1) pageName = "overview";
  if (pageName === "admin" && !isAdmin()) pageName = "overview";
  if (pageName === "profile" && !currentUser) {
    openLogin();
    pageName = "overview";
  }

  currentPage = pageName;
  var pageSections = {
    overview: [".page-heading", "#admin-banner", ".stats-grid", ".map-panel"],
    fleet: ["#fleet-workspace"],
    reservations: ["#reservations"],
    maintenance: ["#maintenance"],
    admin: ["#admin-tools", "#admin-users-panel", "#admin-dashboard"],
    profile: ["#my-profile", "#account-settings"]
  };
  var allSections = [
    ".page-heading", "#admin-banner", ".stats-grid", ".map-panel",
    "#fleet-workspace", "#reservations", "#maintenance",
    "#admin-tools", "#admin-users-panel", "#admin-dashboard",
    "#my-profile", "#account-settings"
  ];

  allSections.forEach(function (selector) {
    document.querySelectorAll(selector).forEach(function (section) {
      section.hidden = true;
    });
  });

  pageSections[pageName].forEach(function (selector) {
    document.querySelectorAll(selector).forEach(function (section) {
      if (!section.classList.contains("admin-only") || isAdmin()) {
        section.hidden = false;
      }
    });
  });

  document.querySelectorAll(".navigation .nav-link").forEach(function (link) {
    link.classList.toggle("active", link.getAttribute("href") === "#" + pageName);
  });

  var titles = {
    overview: "Overview", fleet: "Fleet", reservations: "Reservations",
    maintenance: "Maintenance", admin: "Admin", profile: "My profile"
  };
  document.querySelector(".breadcrumb").innerHTML =
    "Workspace <span>/</span> " + titles[pageName];

  if (window.location.hash !== "#" + pageName) {
    history.pushState(null, "", "#" + pageName);
  }
  if (pageName === "overview" && stationMap) stationMap.invalidateSize();
  window.scrollTo(0, 0);
}

document.querySelectorAll(".navigation .nav-link").forEach(function (link) {
  link.addEventListener("click", function (event) {
    event.preventDefault();
    showPage(link.getAttribute("href").slice(1));
  });
});

document.querySelector(".brand").addEventListener("click", function (event) {
  event.preventDefault();
  showPage("overview");
});

window.addEventListener("popstate", function () {
  showPage(window.location.hash.slice(1) || "overview");
});

document.querySelectorAll(".profile-page a[href='#reservations'], .profile-page a[href='#maintenance']").forEach(function (link) {
  link.addEventListener("click", function (event) {
    event.preventDefault();
    showPage(link.getAttribute("href").slice(1));
  });
});



var today = new Date();
document.getElementById("today-label").textContent = new Intl.DateTimeFormat("en", {
  weekday: "long", month: "long", day: "numeric", year: "numeric"
}).format(today);
document.getElementById("year").textContent = today.getFullYear();

elements.refresh.addEventListener("click", loadDashboard);
elements.search.addEventListener("input", renderVehicles);
elements.filter.addEventListener("change", renderVehicles);
document.getElementById("login-button-top").addEventListener("click", openLogin);
elements.accountButton.addEventListener("click", function () {
  if (currentUser) showPage("profile");
  else openLogin();
});
elements.logoutButton.addEventListener("click", signOut);
document.getElementById("close-login").addEventListener("click", function () { elements.loginDialog.close(); });
document.getElementById("open-register").addEventListener("click", function () {
  elements.loginDialog.close();
  showMessage(document.getElementById("register-error"), "");
  document.getElementById("register-dialog").showModal();
});
document.getElementById("register-form").addEventListener("submit", registerCustomer);
elements.loginForm.addEventListener("submit", signIn);
document.getElementById("vehicle-form").addEventListener("submit", createVehicle);
// Open the form used by administrators to create customer and staff accounts.
document.getElementById("admin-create-user-button").addEventListener("click", function () {
  showMessage(document.getElementById("admin-user-error"), "");
  document.getElementById("admin-user-form").reset();
  updateAdminUserFields();
  openDialog(elements.adminUserDialog);
});
document.getElementById("admin-user-role").addEventListener("change",updateAdminUserFields);
document.getElementById("admin-user-form").addEventListener("submit",createAdminUser);
document.getElementById("admin-users-table").addEventListener("click", function (event) {
  var deleteButton = event.target.closest("[data-delete-account]");
  if (deleteButton && isAdmin()) {
    deleteManagedAccount(deleteButton.getAttribute("data-delete-account"));
    return;
  }

  var button = event.target.closest("[data-account-id]");
  if (button) changeManagedAccount(button);
});
document.getElementById("delete-account-button").addEventListener("click",deleteCustomerAccount);
document.getElementById("station-form").addEventListener("submit", createStation);
document.getElementById("edit-vehicle-form").addEventListener("submit", updateVehicle);
elements.reservationForm.addEventListener("submit", createReservation);
// Recheck vehicle availability whenever the customer changes the booking period.
document.getElementById("reservation-start").addEventListener(
  "change",
  refreshAvailableVehicles
);
document.getElementById("reservation-end").addEventListener(
  "change",
  refreshAvailableVehicles
);
// Let a customer cancel one of their future reservations.
elements.reservationTable.addEventListener("click", async function (event) {
  var deleteButton = event.target.closest("[data-delete-reservation]");
  if (deleteButton && isAdmin()) {
    var reservationIdToDelete = deleteButton.getAttribute("data-delete-reservation");
    if (!window.confirm("Permanently delete this reservation?")) return;
    deleteButton.disabled = true;
    try {
      await apiRequest("/admin/reservations/" + encodeURIComponent(reservationIdToDelete), { method: "DELETE" });
      await loadDashboard();
    } catch (error) {
      alert(error.message);
      deleteButton.disabled = false;
    }
    return;
  }

  var button = event.target.closest("[data-cancel-reservation]");
  if (!button || !currentUser || currentUser.role !== "CUSTOMER") return;
  button.disabled = true;
  try {
    var reservationId = button.getAttribute("data-cancel-reservation");
    var url = "/reservations/" + encodeURIComponent(reservationId) + "/cancel";
    await apiRequest(url, { method: "POST" });
    await loadDashboard();
  } catch (error) {
    alert(error.message);
    button.disabled = false;
  }
});
elements.maintenanceForm.addEventListener("submit", createMaintenance);
elements.maintenanceTable.addEventListener("click", function (event) {
  var button = event.target.closest("[data-save-maintenance]");
  if (button && isAdmin()) saveMaintenanceStatus(button.getAttribute("data-save-maintenance"));
});
document.getElementById("add-vehicle-button").addEventListener("click", openVehicleDialog);
document.getElementById("admin-add-vehicle").addEventListener("click", openVehicleDialog);
document.getElementById("add-station-button").addEventListener("click", function () { openStationDialog(null); });
document.getElementById("admin-add-station").addEventListener("click", function () { openStationDialog(null); });
elements.stationList.addEventListener("click", function (event) {
  var button = event.target.closest("[data-edit-station]");
  if (button && isAdmin()) {
    var station = stations.find(function (item) { return item.id === button.getAttribute("data-edit-station"); });
    if (station) openStationDialog(station);
  }
});
elements.stationMap.addEventListener("click", function (event) {
  var button = event.target.closest("[data-map-edit]");
  if (button && isAdmin()) {
    var station = stations.find(function (item) { return item.id === button.getAttribute("data-map-edit"); });
    if (station) openStationDialog(station);
  }
});
elements.vehicleTable.addEventListener("click", async function (event) {
  var deleteButton = event.target.closest("[data-delete-vehicle]");
  if (deleteButton && isAdmin()) {
    var vehicleId = deleteButton.getAttribute("data-delete-vehicle");
    if (!window.confirm("Delete this vehicle? Vehicles with reservation or maintenance history must be retired instead.")) return;
    deleteButton.disabled = true;
    try {
      await apiRequest("/vehicles/" + encodeURIComponent(vehicleId), { method: "DELETE" });
      await loadDashboard();
    } catch (error) {
      alert(error.message);
      deleteButton.disabled = false;
    }
    return;
  }
  var button = event.target.closest("[data-edit-vehicle]");
  if (button && isAdmin()) openEditVehicle(button.getAttribute("data-edit-vehicle"));
});
document.querySelectorAll("[data-close]").forEach(function (button) {
  button.addEventListener("click", function () {
    document.getElementById(button.getAttribute("data-close")).close();
  });
});

// Submit the administrator's new account form.
async function createAdminUser(event) {
  event.preventDefault();

  var button = event.submitter;
  var role = document.getElementById("admin-user-role").value;
  var errorMessage = document.getElementById("admin-user-error");

  button.disabled = true;
  showMessage(errorMessage, "");

  // Every account needs these fields.
  var payload = {
    full_name: document.getElementById("admin-user-name").value.trim(),
    email: document.getElementById("admin-user-email").value.trim(),
    password: document.getElementById("admin-user-password").value,
    role: role
  };

  // Customers use a driving licence; fleet operators use an employee ID.
  if (role === "FLEET_OPERATOR") {
    payload.employee_id = document.getElementById("admin-user-employee-id").value.trim();
  } else {
    payload.license_number = document.getElementById("admin-user-license").value.trim();
  }

  try {
    await apiRequest("/admin/users", {
      method: "POST",
      body: JSON.stringify(payload)
    });

    document.getElementById("admin-user-form").reset();
    updateAdminUserFields();
    elements.adminUserDialog.close();
    await loadAdminUsers();
  } catch (error) {
    showMessage(errorMessage, error.message);
  } finally {
    button.disabled = false;
  }
}

// Show the correct extra field for the selected account role.
function updateAdminUserFields() {
  var customer = document.getElementById("admin-user-role").value === "CUSTOMER";

  document.getElementById("admin-license-field").hidden = !customer;
  document.getElementById("admin-employee-field").hidden = customer;

  document.getElementById("admin-user-license").required = customer;
  document.getElementById("admin-user-employee-id").required = !customer;
}

// Permanently remove access while anonymizing the account and preserving its history.
async function deleteManagedAccount(userId) {
  if (!window.confirm("Delete this account? Its access will be disabled and personal details anonymized. Linked reservations and maintenance history will be preserved.")) return;
  var button = document.querySelector('[data-delete-account="' + userId + '"]');
  if (button) button.disabled = true;
  try {
    await apiRequest("/admin/users/" + encodeURIComponent(userId), { method: "DELETE" });
    await loadDashboard();
  } catch (error) {
    alert(error.message);
    if (button) button.disabled = false;
  }
}

// Activate or deactivate a non-administrator account.
async function changeManagedAccount(button) {
  var userId = button.getAttribute("data-account-id");
  var isActive = button.getAttribute("data-account-active") === "true";

  button.disabled = true;

  try {
    var url = "/admin/users/" + encodeURIComponent(userId) + "/status";

    await apiRequest(url, {
      method: "PATCH",
      body: JSON.stringify({ is_active: !isActive })
    });

    await loadAdminUsers();
  } catch (error) {
    alert(error.message);
    button.disabled = false;
  }
}

// Delete the signed-in customer's account after asking for confirmation.
async function deleteCustomerAccount() {
  var confirmed = window.confirm(
    "Delete your customer account? Your personal details will be anonymised, " +
    "future reservations cancelled, and you will be signed out. " +
    "This cannot be undone."
  );

  if (!confirmed) return;

  var button = document.getElementById("delete-account-button");
  button.disabled = true;

  try {
    await apiRequest("/auth/me", { method: "DELETE" });

    localStorage.removeItem("gridpulse_token");
    currentUser = null;
    renderAccount();

    await loadDashboard();
    alert("Your account has been deleted and your personal details anonymised.");
  } catch (error) {
    alert(error.message);
    button.disabled = false;
  }
}

// Sign out and return the interface to the guest view.
function signOut() {
  localStorage.removeItem("gridpulse_token");
  currentUser = null;
  renderAccount();
  renderVehicles();
}

async function initialize() {
  await loadProfile();
  await loadDashboard();
}
initialize();
