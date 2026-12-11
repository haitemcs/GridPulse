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
  liveIndicator: document.querySelector(".live-indicator")
};

var vehicles = [];
var stations = [];

function setConnection(isConnected) {
  elements.liveIndicator.classList.toggle("connected", isConnected);
  elements.liveIndicator.classList.toggle("error", !isConnected);

  if (isConnected) {
    elements.liveIndicator.lastChild.textContent = " API connected";
  } else {
    elements.liveIndicator.lastChild.textContent = " API unavailable";
  }
}

async function apiRequest(path, options) {
  if (!options) {
    options = {};
  }

  var headers = {
    "Content-Type": "application/json"
  };

  if (options.headers) {
    for (var name in options.headers) {
      headers[name] = options.headers[name];
    }
  }

  var token = localStorage.getItem("gridpulse_token");
  if (token) {
    headers.Authorization = "Bearer " + token;
  }

  var response = await fetch(API_BASE_URL + path, {
    method: options.method || "GET",
    headers: headers,
    body: options.body
  });

  if (!response.ok) {
    var message = "Request failed (" + response.status + ")";

    try {
      var errorData = await response.json();
      if (errorData.detail) {
        message = errorData.detail;
      }
    } catch (error) {
      // Keep the default error message.
    }

    throw new Error(message);
  }

  if (response.status === 204) {
    return null;
  }

  return await response.json();
}

function formatStatus(status) {
  var words = String(status || "UNKNOWN").replace(/_/g, " ").toLowerCase();
  var result = "";
  var makeUppercase = true;

  for (var i = 0; i < words.length; i++) {
    var character = words[i];

    if (makeUppercase) {
      result += character.toUpperCase();
    } else {
      result += character;
    }

    makeUppercase = character === " ";
  }

  return result;
}

function statusClass(status) {
  return String(status || "").toLowerCase().replace(/_/g, "-");
}

function escapeHTML(value) {
  var text = String(value || "");

  text = text.replace(/&/g, "&amp;");
  text = text.replace(/</g, "&lt;");
  text = text.replace(/>/g, "&gt;");
  text = text.replace(/"/g, "&quot;");
  text = text.replace(/'/g, "&#39;");

  return text;
}

function renderVehicles() {
  var search = elements.search.value.trim().toLowerCase();
  var filter = elements.filter.value;
  var filteredVehicles = [];

  for (var i = 0; i < vehicles.length; i++) {
    var vehicle = vehicles[i];

    var model = String(vehicle.model || "").toLowerCase();
    var plate = String(vehicle.plate_number || "").toLowerCase();
    var state = String(vehicle.state || "").toLowerCase();

    var matchesSearch =
      model.includes(search) ||
      plate.includes(search) ||
      state.includes(search);

    var matchesStatus = filter === "ALL" || vehicle.state === filter;

    if (matchesSearch && matchesStatus) {
      filteredVehicles.push(vehicle);
    }
  }

  if (filteredVehicles.length === 0) {
    elements.vehicleTable.innerHTML =
      '<tr><td colspan="5" class="table-message">No vehicles match your search.</td></tr>';
  } else {
    var rows = "";

    for (var j = 0; j < filteredVehicles.length; j++) {
      var item = filteredVehicles[j];
      var battery = Number(item.battery_level_percent) || 0;

      if (battery < 0) battery = 0;
      if (battery > 100) battery = 100;

      var lowBattery = "";
      if (battery < 25) {
        lowBattery = "low";
      }

      rows += '<tr>';
      rows += '<td><div class="vehicle-name"><span class="vehicle-symbol">▣</span><span>';
      rows += escapeHTML(item.model);
      rows += '</span></div></td>';
      rows += '<td>' + escapeHTML(item.plate_number) + '</td>';
      rows += '<td><div class="battery-cell"><div class="battery-label"><span>';
      rows += battery + '%';
      rows += '</span></div><div class="battery-track"><div class="battery-fill ';
      rows += lowBattery + '" style="width:' + battery + '%"></div></div></div></td>';
      rows += '<td>' + (Number(item.estimated_range_km) || 0).toLocaleString() + ' km</td>';
      rows += '<td><span class="status ' + statusClass(item.state) + '">';
      rows += formatStatus(item.state) + '</span></td>';
      rows += '</tr>';
    }

    elements.vehicleTable.innerHTML = rows;
  }

  elements.vehicleCount.textContent =
    "Showing " + filteredVehicles.length + " of " + vehicles.length + " vehicles";
}

function renderStations() {
  if (stations.length === 0) {
    elements.stationList.innerHTML =
      '<div class="table-message">No charging stations registered yet.</div>';
    return;
  }

  var stationHTML = "";

  for (var i = 0; i < stations.length; i++) {
    var station = stations[i];
    var statusText = "Inactive";
    var statusName = "station-inactive";

    if (station.is_active) {
      statusText = "Active";
      statusName = "station-active";
    }

    stationHTML += '<div class="station-item">';
    stationHTML += '<div class="station-symbol">⌁</div>';
    stationHTML += '<div class="station-copy"><strong>';
    stationHTML += escapeHTML(station.name);
    stationHTML += '</strong><span>' + escapeHTML(station.location) + '</span></div>';
    stationHTML += '<span class="' + statusName + '">' + statusText + '</span>';
    stationHTML += '</div>';
  }

  elements.stationList.innerHTML = stationHTML;
}

function renderStats() {
  var available = 0;
  var inUse = 0;
  var activeStations = 0;

  for (var i = 0; i < vehicles.length; i++) {
    if (vehicles[i].state === "AVAILABLE") {
      available++;
    }

    if (vehicles[i].state === "IN_USE") {
      inUse++;
    }
  }

  for (var j = 0; j < stations.length; j++) {
    if (stations[j].is_active) {
      activeStations++;
    }
  }

  elements.totalVehicles.textContent = vehicles.length;
  elements.availableVehicles.textContent = available;
  elements.inUseVehicles.textContent = inUse;
  elements.totalStations.textContent = stations.length;
  elements.activeStations.textContent = activeStations;
  elements.stationCount.textContent = stations.length;
}

async function loadDashboard() {
  elements.refresh.disabled = true;
  elements.refresh.textContent = "...";

  try {
    vehicles = await apiRequest("/vehicles");
    stations = await apiRequest("/stations");

    renderStats();
    renderVehicles();
    renderStations();
    setConnection(true);
  } catch (error) {
    setConnection(false);

    elements.vehicleTable.innerHTML =
      '<tr><td colspan="5" class="table-message">Could not load vehicles. Start the GridPulse API and refresh.</td></tr>';

    elements.stationList.innerHTML =
      '<div class="table-message">Could not load stations.</div>';

    elements.vehicleCount.textContent = "Waiting for API connection";
    console.error("GridPulse dashboard:", error);
  }

  elements.refresh.disabled = false;
  elements.refresh.textContent = "↻";
}

function openLogin() {
  elements.loginError.textContent = "";
  elements.loginDialog.showModal();
}

async function signIn(event) {
  event.preventDefault();

  var submitButton = document.getElementById("submit-login");
  var email = document.getElementById("email").value;
  var password = document.getElementById("password").value;

  submitButton.disabled = true;
  submitButton.textContent = "Signing in...";
  elements.loginError.textContent = "";

  try {
    var result = await apiRequest("/auth/login", {
      method: "POST",
      body: JSON.stringify({
        email: email,
        password: password
      })
    });

    localStorage.setItem("gridpulse_token", result.access_token);
    elements.authStatus.textContent = "Signed in";
    elements.loginDialog.close();
  } catch (error) {
    elements.loginError.textContent = error.message;
  }

  submitButton.disabled = false;
  submitButton.textContent = "Sign in";
}

var today = new Date();
document.getElementById("today-label").textContent =
  new Intl.DateTimeFormat("en", {
    weekday: "long",
    month: "long",
    day: "numeric",
    year: "numeric"
  }).format(today);

document.getElementById("year").textContent = today.getFullYear();

if (localStorage.getItem("gridpulse_token")) {
  elements.authStatus.textContent = "Signed in";
}

elements.refresh.addEventListener("click", loadDashboard);
elements.search.addEventListener("input", renderVehicles);
elements.filter.addEventListener("change", renderVehicles);

document.getElementById("login-button").addEventListener("click", openLogin);
document.getElementById("login-button-top").addEventListener("click", openLogin);

document.getElementById("close-login").addEventListener("click", function () {
  elements.loginDialog.close();
});

elements.loginForm.addEventListener("submit", signIn);

loadDashboard();
