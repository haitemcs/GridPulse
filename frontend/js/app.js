var API_BASE_URL = "http://127.0.0.1:8000";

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
  editVehicleDialog: document.getElementById("edit-vehicle-dialog")
};

var vehicles = [];
var stations = [];
var currentUser = null;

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
  var adminLink = document.getElementById("admin-nav-link");
  if (adminLink) adminLink.hidden = !isAdmin();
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
        (isAdmin() ? '<td><button class="table-action" type="button" data-edit-vehicle="' + escapeHTML(vehicle.id) + '">Edit</button></td>' : '') +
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
      '<span class="' + (station.is_active ? "station-active" : "station-inactive") + '">' +
      (station.is_active ? "Active" : "Inactive") + '</span></div>';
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
    setConnection(true);
  } catch (error) {
    setConnection(false);
    elements.vehicleTable.innerHTML = '<tr><td colspan="6" class="table-message">Could not load vehicles. Start the API and refresh.</td></tr>';
    elements.stationList.innerHTML = '<div class="table-message">Could not load stations.</div>';
    elements.vehicleCount.textContent = "Waiting for API connection";
    console.error("GridPulse dashboard:", error);
  } finally {
    elements.refresh.disabled = false;
    elements.refresh.textContent = "↻";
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

async function createStation(event) {
  event.preventDefault();
  var button = event.submitter;
  button.disabled = true;
  showMessage(document.getElementById("station-error"), "");
  try {
    await apiRequest("/stations", {
      method: "POST",
      body: JSON.stringify({
        name: document.getElementById("station-name").value.trim(),
        location: document.getElementById("station-location").value.trim()
      })
    });
    elements.stationDialog.close();
    document.getElementById("station-form").reset();
    await loadDashboard();
  } catch (error) {
    showMessage(document.getElementById("station-error"), error.message);
  } finally {
    button.disabled = false;
  }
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
  if (currentUser) signOut();
  else openLogin();
});
elements.logoutButton.addEventListener("click", signOut);
document.getElementById("close-login").addEventListener("click", function () { elements.loginDialog.close(); });
elements.loginForm.addEventListener("submit", signIn);
document.getElementById("vehicle-form").addEventListener("submit", createVehicle);
document.getElementById("station-form").addEventListener("submit", createStation);
document.getElementById("edit-vehicle-form").addEventListener("submit", updateVehicle);
document.getElementById("add-vehicle-button").addEventListener("click", openVehicleDialog);
document.getElementById("admin-add-vehicle").addEventListener("click", openVehicleDialog);
document.getElementById("add-station-button").addEventListener("click", function () { openDialog(elements.stationDialog); });
document.getElementById("admin-add-station").addEventListener("click", function () { openDialog(elements.stationDialog); });
elements.vehicleTable.addEventListener("click", function (event) {
  var button = event.target.closest("[data-edit-vehicle]");
  if (button && isAdmin()) openEditVehicle(button.getAttribute("data-edit-vehicle"));
});
document.querySelectorAll("[data-close]").forEach(function (button) {
  button.addEventListener("click", function () {
    document.getElementById(button.getAttribute("data-close")).close();
  });
});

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
