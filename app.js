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
