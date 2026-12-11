const API_BASE_URL = window.location.origin;

const elements = {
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

let vehicles = [];
let stations = [];

function setConnection(isConnected) {
  elements.liveIndicator.classList.toggle("connected", isConnected);
  elements.liveIndicator.classList.toggle("error", !isConnected);
  elements.liveIndicator.lastChild.textContent = isConnected ? " API connected" : " API unavailable";
}

async function apiRequest(path, options = {}) {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {}),
      ...(localStorage.getItem("gridpulse_token")
        ? { Authorization: `Bearer ${localStorage.getItem("gridpulse_token")}` }
        : {})
    }
  });

  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new Error(body.detail || `Request failed (${response.status})`);
  }

  return response.status === 204 ? null : response.json();
}

function formatStatus(status) {
  return String(status || "UNKNOWN").replaceAll("_", " ").toLowerCase()
    .replace(/\b\w/g, character => character.toUpperCase());
}

function statusClass(status) {
  return String(status || "").toLowerCase().replaceAll("_", "-");
}

function renderVehicles() {
  const search = elements.search.value.trim().toLowerCase();
  const filter = elements.filter.value;

  const filtered = vehicles.filter(vehicle => {
    const matchesSearch = [vehicle.model, vehicle.plate_number, vehicle.state]
      .some(value => String(value || "").toLowerCase().includes(search));
    const matchesStatus = filter === "ALL" || vehicle.state === filter;
    return matchesSearch && matchesStatus;
  });

  if (!filtered.length) {
    elements.vehicleTable.innerHTML = '<tr><td colspan="5" class="table-message">No vehicles match your search.</td></tr>';
  } else {
    elements.vehicleTable.innerHTML = filtered.map(vehicle => {
      const battery = Math.max(0, Math.min(100, Number(vehicle.battery_level_percent) || 0));
      const lowBattery = battery < 25 ? "low" : "";
      return `
        <tr>
          <td><div class="vehicle-name"><span class="vehicle-symbol">▣</span><span>${escapeHTML(vehicle.model)}</span></div></td>
          <td>${escapeHTML(vehicle.plate_number)}</td>
          <td><div class="battery-cell"><div class="battery-label"><span>${battery}%</span></div><div class="battery-track"><div class="battery-fill ${lowBattery}" style="width:${battery}%"></div></div></div></td>
          <td>${Number(vehicle.estimated_range_km || 0).toLocaleString()} km</td>
          <td><span class="status ${statusClass(vehicle.state)}">${formatStatus(vehicle.state)}</span></td>
        </tr>`;
    }).join("");
  }

  elements.vehicleCount.textContent = `Showing ${filtered.length} of ${vehicles.length} vehicles`;
}

function renderStations() {
  if (!stations.length) {
    elements.stationList.innerHTML = '<div class="table-message">No charging stations registered yet.</div>';
    return;
  }

  elements.stationList.innerHTML = stations.map(station => `
    <div class="station-item">
      <div class="station-symbol">⌁</div>
      <div class="station-copy">
        <strong>${escapeHTML(station.name)}</strong>
        <span>${escapeHTML(station.location)}</span>
      </div>
      <span class="${station.is_active ? "station-active" : "station-inactive"}">${station.is_active ? "Active" : "Inactive"}</span>
    </div>`).join("");
}

function escapeHTML(value) {
  return String(value ?? "").replace(/[&<>"']/g, character => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
  })[character]);
}

function renderStats() {
  elements.totalVehicles.textContent = vehicles.length;
  elements.availableVehicles.textContent = vehicles.filter(v => v.state === "AVAILABLE").length;
  elements.inUseVehicles.textContent = vehicles.filter(v => v.state === "IN_USE").length;
  elements.totalStations.textContent = stations.length;
  elements.activeStations.textContent = stations.filter(s => s.is_active).length;
  elements.stationCount.textContent = stations.length;
}

async function loadDashboard() {
  elements.refresh.disabled = true;
  elements.refresh.textContent = "…";

  try {
    const [vehicleData, stationData] = await Promise.all([
      apiRequest("/vehicles"),
      apiRequest("/stations")
    ]);
    vehicles = vehicleData;
    stations = stationData;
    renderStats();
    renderVehicles();
    renderStations();
    setConnection(true);
  } catch (error) {
    setConnection(false);
    elements.vehicleTable.innerHTML = '<tr><td colspan="5" class="table-message">Could not load vehicles. Start the GridPulse API and refresh.</td></tr>';
    elements.stationList.innerHTML = '<div class="table-message">Could not load stations.</div>';
    elements.vehicleCount.textContent = "Waiting for API connection";
    console.error("GridPulse dashboard:", error);
  } finally {
    elements.refresh.disabled = false;
    elements.refresh.textContent = "↻";
  }
}

function openLogin() {
  elements.loginError.textContent = "";
  elements.loginDialog.showModal();
}

async function signIn(event) {
  event.preventDefault();
  const submitButton = document.getElementById("submit-login");
  const email = document.getElementById("email").value;
  const password = document.getElementById("password").value;

  submitButton.disabled = true;
  submitButton.textContent = "Signing in...";
  elements.loginError.textContent = "";

  try {
    const result = await apiRequest("/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password })
    });
    localStorage.setItem("gridpulse_token", result.access_token);
    elements.authStatus.textContent = "Signed in";
    elements.loginDialog.close();
  } catch (error) {
    elements.loginError.textContent = error.message;
  } finally {
    submitButton.disabled = false;
    submitButton.textContent = "Sign in";
  }
}

document.getElementById("today-label").textContent = new Intl.DateTimeFormat("en", {
  weekday: "long", month: "long", day: "numeric", year: "numeric"
}).format(new Date());
document.getElementById("year").textContent = new Date().getFullYear();

if (localStorage.getItem("gridpulse_token")) {
  elements.authStatus.textContent = "Signed in";
}

elements.refresh.addEventListener("click", loadDashboard);
elements.search.addEventListener("input", renderVehicles);
elements.filter.addEventListener("change", renderVehicles);
document.getElementById("login-button").addEventListener("click", openLogin);
document.getElementById("login-button-top").addEventListener("click", openLogin);
document.getElementById("close-login").addEventListener("click", () => elements.loginDialog.close());
elements.loginForm.addEventListener("submit", signIn);

loadDashboard();
