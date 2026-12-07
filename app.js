const input=document.getElementById('searchInput');const button=document.getElementById('searchBtn');const message=document.getElementById('searchMessage');button.addEventListener('click',()=>{const value=input.value.trim();message.textContent=value?`Search for “${value}” will be enabled when the research data engine is connected.`:'Company search is optional. The automatic opportunity scanner will work without a company name.';});if('serviceWorker'in navigator){window.addEventListener('load',()=>navigator.serviceWorker.register('./sw.js').catch(()=>{}));}

async function loadAmfiNav() {
  const statusElement = document.getElementById("amfi-status");
  const dataElement = document.getElementById("amfi-data");

  if (!statusElement || !dataElement) return;

  try {
    statusElement.textContent = "Loading Mutual Fund NAV data...";

    const response = await fetch("./data/amfi_nav.json");

    if (!response.ok) {
      throw new Error("NAV data not available");
    }

    const result = await response.json();

    const records = result.records || [];

    dataElement.innerHTML = `
      <p><strong>Total schemes:</strong> ${records.length}</p>
      <p><strong>Last collected:</strong> ${result.collected_at_utc}</p>
      <p><strong>Latest NAV records:</strong></p>
      ${records.slice(0, 10).map(item => `
        <div class="amfi-record">
          <strong>${item.scheme_name}</strong><br>
          NAV: ${item.nav} | Date: ${item.nav_date}
        </div>
      `).join("")}
    `;

    statusElement.textContent = "AMFI data loaded successfully.";

  } catch (error) {
    statusElement.textContent = "AMFI data could not be loaded.";
    console.error(error);
  }
}

document.addEventListener("DOMContentLoaded", loadAmfiNav);

async function loadMfPerformance() {
  const status = document.getElementById("mf-performance-status");
  const container = document.getElementById("mf-performance-data");

  if (!status || !container) return;

  try {
    status.textContent = "Loading Mutual Fund performance...";

    const response = await fetch("./data/mf_performance.json");

    if (!response.ok) {
      throw new Error("Performance data unavailable");
    }

    const result = await response.json();
    const records = result.records || [];

    const available = records
      .filter(item => item.return_1m_pct !== null ||
                      item.return_3m_pct !== null)
      .sort((a, b) =>
        (b.return_3m_pct ?? -Infinity) -
        (a.return_3m_pct ?? -Infinity)
      );

    const formatReturn = value =>
      value === null || value === undefined
        ? "Insufficient Data"
        : `${value > 0 ? "+" : ""}${value}%`;

    const escapeHTML = value =>
      String(value ?? "").replace(/[&<>"']/g, char => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#39;"
      })[char]);

    container.innerHTML = `
      <p><strong>Total schemes:</strong> ${records.length}</p>
      <p><strong>Last calculated:</strong>
        ${escapeHTML(result.calculated_at_utc)}</p>
      <h3>Top Mutual Funds by 3M Return</h3>
      ${available.slice(0, 10).map(item => `
        <div class="amfi-record">
          <strong>${escapeHTML(item.scheme_name)}</strong><br>
          Latest NAV: ${item.latest_nav}<br>
          NAV Date: ${escapeHTML(item.nav_date)}<br>
          1M Return: ${formatReturn(item.return_1m_pct)}<br>
          3M Return: ${formatReturn(item.return_3m_pct)}
        </div>
      `).join("")}
    `;

    status.textContent = "Mutual Fund performance loaded successfully.";

  } catch (error) {
    status.textContent = "Performance data could not be loaded.";
    console.error(error);
  }
}

document.addEventListener("DOMContentLoaded", loadMfPerformance);
