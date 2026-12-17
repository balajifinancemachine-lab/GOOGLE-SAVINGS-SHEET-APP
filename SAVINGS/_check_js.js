














    /**
     * =========================================================================
     * SAVINGS FRONTEND CLIENT ENGINE
     * State Management, Fast In-Memory Computing, Chart.js, & Zero-API Sync
     * =========================================================================
     */
    let currentView = "dashboard";
    let isPinUnlocked = false;
    let verifiedPin = "";
    let pendingPinAction = null;
    let allAccountsDirectory = [];
    let activeLedgerAccount = null;
    let gridCache = null;
    let expensesCache = [];
    let fdCache = [];
    let agentsCache = [];

    // Chart.js Instances
    let chartTrend = null;
    let chartStatus = null;

    
    // =========================================================================
    // CLIENT MANAGEMENT & MASTER DIRECTORY LOGIC
    // =========================================================================
    let allMasterClients = [];

    function loadRegisteredClients(callback) {
      callServer("getClientsList", [], (res) => {
        if (res && res.success && res.clients) {
          allMasterClients = res.clients;
          populateClientSelectorDropdown();
          renderMasterClientsTable(allMasterClients);
          updateClientsKpis(allMasterClients);
          if (callback) callback(res.clients);
        }
      });
    }

    function updateClientsKpis(clientsList) {
      const list = clientsList || allMasterClients || [];
      const totalClients = list.length;
      let activeSavers = 0;
      let ppCount = 0;
      let ccCount = 0;
      let totalBal = 0;

      list.forEach(c => {
        const bal = Number(c.totalBalance) || 0;
        totalBal += bal;
        if (c.status === "ACTIVE" || (c.totalAccounts && c.totalAccounts > 0) || bal > 0) {
          activeSavers++;
        }
        const agent = (c.agent || "PP").toUpperCase();
        if (agent === "PP") ppCount++;
        else if (agent === "CC") ccCount++;
      });

      const elTotal = document.getElementById("clientKpiTotal");
      if (elTotal) elTotal.innerText = totalClients.toLocaleString("en-IN");
      const elActive = document.getElementById("clientKpiActive");
      if (elActive) elActive.innerText = activeSavers.toLocaleString("en-IN");
      const elPp = document.getElementById("clientKpiPp");
      if (elPp) elPp.innerText = ppCount.toLocaleString("en-IN");
      const elCc = document.getElementById("clientKpiCc");
      if (elCc) elCc.innerText = ccCount.toLocaleString("en-IN");
      const elBal = document.getElementById("clientKpiBalance");
      if (elBal) elBal.innerText = "₹" + totalBal.toLocaleString("en-IN");
    }

    function populateClientSelectorDropdown() {
      const select = document.getElementById("selectExistingClient");
      if (!select) return;
      const currentVal = select.value;
      select.innerHTML = '<option value="">-- Choose from ' + allMasterClients.length + ' Registered Clients --</option>' +
        allMasterClients.map(c => `
          <option value="${escapeHtml(c.clientId)}" data-name="${escapeHtml(c.name)}" data-phone="${escapeHtml(c.phone || '')}" data-agent="${escapeHtml(c.agent || 'PP')}">
            ${escapeHtml(c.name)} ${c.phone ? ' (' + escapeHtml(c.phone) + ')' : ''} [${escapeHtml(c.agent || 'PP')}]
          </option>
        `).join("");
      if (currentVal) select.value = currentVal;
    }

    function onExistingClientSelected(clientId) {
      const select = document.getElementById("selectExistingClient");
      const nameInput = document.getElementById("newClientName");
      const phoneInput = document.getElementById("newClientPhone");
      const agentSelect = document.getElementById("newClientAgent");
      const helpDiv = document.getElementById("clientSelectHelp");

      if (!clientId) {
        resetNewClientForm();
        return;
      }

      const client = allMasterClients.find(c => c.clientId === clientId);
      if (client) {
        if (nameInput) {
          nameInput.value = client.name;
          nameInput.readOnly = true;
        }
        if (phoneInput) {
          phoneInput.value = client.phone || "";
          phoneInput.readOnly = true;
        }
        if (agentSelect) {
          agentSelect.value = client.agent || "PP";
        }
        if (helpDiv) {
          helpDiv.innerHTML = '<span class="color-success font-bold">✓ Client Linked: ' + escapeHtml(client.name) + ' (' + escapeHtml(client.phone || 'No Phone') + ') — Name & Phone locked</span>';
        }
      }
    }

    function resetNewClientForm() {
      const select = document.getElementById("selectExistingClient");
      const nameInput = document.getElementById("newClientName");
      const phoneInput = document.getElementById("newClientPhone");
      const helpDiv = document.getElementById("clientSelectHelp");

      if (select) select.value = "";
      if (nameInput) {
        nameInput.value = "";
        nameInput.readOnly = false;
      }
      if (phoneInput) {
        phoneInput.value = "";
        phoneInput.readOnly = false;
      }
      if (helpDiv) {
        helpDiv.innerHTML = 'Enter new client details below. They will be registered in the Master Client Directory.';
      }
    }

    function openMasterClientsModal() {
      switchView("clients");
    }

    function renderMasterClientsTable(clientsList) {
      const tbody = document.getElementById("masterClientsTableBody");
      const countLabel = document.getElementById("masterClientsCountLabel");
      if (!tbody) return;

      if (countLabel) countLabel.innerText = "Showing " + clientsList.length + " of " + allMasterClients.length + " clients";

      if (!clientsList || clientsList.length === 0) {
        tbody.innerHTML = '<tr><td colspan="8" class="text-center p-3 color-muted">No registered clients found matching filter.</td></tr>';
        return;
      }

      tbody.innerHTML = clientsList.map(c => `
        <tr>
          <td class="font-mono font-bold color-brand">${escapeHtml(c.clientId)}</td>
          <td>
            <strong>${escapeHtml(c.name)}</strong>
          </td>
          <td class="font-mono">
            ${c.phone ? `
              <a href="tel:${escapeHtml(c.phone)}" class="color-text" title="Call Client"><i class="fas fa-phone-alt font-xs color-muted"></i> ${escapeHtml(c.phone)}</a>
            ` : '<span class="color-muted">-</span>'}
          </td>
          <td class="text-center">${formatAgentBadge(c.agent || 'PP')}</td>
          <td class="text-center"><span class="badge ${c.status === 'ACTIVE' ? 'badge-live' : 'badge-closed'}">${escapeHtml(c.status)}</span></td>
          <td class="text-center font-mono">
            ${(() => {
              const matches = (c.notes || '').match(/SA-\d+/gi) || [];
              if (matches.length > 0) {
                return '<div class="d-flex gap-4 justify-center flex-wrap">' + matches.map(acc => `
                  <button class="account-pill-btn" onclick="event.stopPropagation(); openPassbookModal('${escapeHtml(acc)}')" title="Open Passbook for ${escapeHtml(acc)}">
                    <i class="fas fa-book-open"></i> ${escapeHtml(acc)}
                  </button>
                `).join('') + '</div>';
              } else if (c.notes) {
                return `<span class="badge badge-subtle font-mono">${escapeHtml(c.notes.replace('Accounts: ', ''))}</span>`;
              } else {
                return `<span class="color-muted">${c.totalAccounts || 1} acct</span>`;
              }
            })()}
          </td>
          <td class="text-right font-mono font-bold">₹${(c.totalBalance || 0).toLocaleString("en-IN")}</td>
          <td class="text-center">
            <div class="d-flex gap-4 justify-center">
              <button class="btn btn-primary btn-sm" onclick="openNewAccountForClient('${escapeHtml(c.clientId)}')" title="Open savings account">
                <i class="fas fa-plus"></i> Account
              </button>
              <button class="btn btn-secondary btn-sm" onclick="openPassbookForClient('${escapeHtml(c.name)}', '${escapeHtml(c.notes || '')}')" title="View Passbook Statement">
                <i class="fas fa-book-open"></i> Passbook
              </button>
            </div>
          </td>
        </tr>
      `).join("");
    }

    function filterMasterClientsTable() {
      const q = (document.getElementById("masterClientSearch") ? document.getElementById("masterClientSearch").value : "").toLowerCase().trim();
      const agentFilter = document.getElementById("masterClientAgentFilter") ? document.getElementById("masterClientAgentFilter").value : "ALL";
      const statusFilter = document.getElementById("masterClientStatusFilter") ? document.getElementById("masterClientStatusFilter").value : "ALL";

      const filtered = allMasterClients.filter(c => {
        const matchesQ = !q || (c.name && c.name.toLowerCase().includes(q)) || (c.clientId && c.clientId.toLowerCase().includes(q)) || (c.phone && c.phone.includes(q)) || (c.notes && c.notes.toLowerCase().includes(q));
        const matchesAgent = (agentFilter === "ALL") || (c.agent === agentFilter);
        const matchesStatus = (statusFilter === "ALL") || (c.status === statusFilter);
        return matchesQ && matchesAgent && matchesStatus;
      });

      renderMasterClientsTable(filtered);
    }

    function openNewAccountForClient(clientId) {
      openNewClientModal();
      setTimeout(() => {
        const select = document.getElementById("selectExistingClient");
        if (select) {
          select.value = clientId;
          onExistingClientSelected(clientId);
        }
      }, 100);
    }

    function openNewClientModalForRegister() {
      openNewClientModal();
      resetNewClientForm();
    }

    function openPassbookForClient(clientName, clientNotes) {
      let targetAccount = null;
      if (clientNotes) {
        const m = clientNotes.match(/SA-\d+/i);
        if (m) targetAccount = m[0];
      }
      if (!targetAccount && clientName && allAccountsDirectory) {
        const acc = allAccountsDirectory.find(a => (a.name || "").toUpperCase() === (clientName || "").toUpperCase());
        if (acc) targetAccount = acc.accNo;
      }
      if (targetAccount) {
        openPassbookModal(targetAccount);
      } else {
        openPassbookModal(clientName);
      }
    }

    function exportClientsToExcel() {
      if (!allMasterClients || allMasterClients.length === 0) {
        showToast("No clients to export.", "warning");
        return;
      }
      const data = allMasterClients.map(c => ({
        "Client ID": c.clientId,
        "Customer Name": c.name,
        "Mobile Number": c.phone || "",
        "Primary Agent": c.agent || "PP",
        "Status": c.status || "ACTIVE",
        "Total Accounts": c.totalAccounts || 1,
        "Total Active Balance": c.totalBalance || 0,
        "Registration Date": c.registeredDate || "",
        "Linked Accounts": c.notes || ""
      }));
      const ws = XLSX.utils.json_to_sheet(data);
      const wb = XLSX.utils.book_new();
      XLSX.utils.book_append_sheet(wb, ws, "CLIENTS");
      XLSX.writeFile(wb, "SAVINGS_CLIENTS_DIRECTORY.xlsx");
      showToast("Clients directory exported to Excel.", "success");
    }

    function exportClientsToCsv() {
      if (!allMasterClients || allMasterClients.length === 0) {
        showToast("No clients to export.", "warning");
        return;
      }
      let csv = "Client ID,Customer Name,Mobile Number,Primary Agent,Status,Total Accounts,Total Active Balance,Registration Date,Linked Accounts\n";
      allMasterClients.forEach(c => {
        csv += `"${c.clientId}","${c.name}","${c.phone || ''}","${c.agent || 'PP'}","${c.status || 'ACTIVE'}",${c.totalAccounts || 1},${c.totalBalance || 0},"${c.registeredDate || ''}","${(c.notes || '').replace(/"/g, '""')}"\n`;
      });
      const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "SAVINGS_CLIENTS_DIRECTORY.csv";
      a.click();
      showToast("Clients directory exported to CSV.", "success");
    }


    function initModernFintechLibraries() {
      // Day.js plugins
      if (typeof dayjs !== "undefined" && typeof dayjs_plugin_relativeTime !== "undefined") {
        dayjs.extend(dayjs_plugin_relativeTime);
      }
      // Flatpickr date pickers
      if (typeof flatpickr !== "undefined") {
        flatpickr("input[type='date']", {
          dateFormat: "Y-m-d",
          altInput: true,
          altFormat: "d/m/Y",
          allowInput: true
        });
      }
      // Tippy interactive tooltips
      if (typeof tippy !== "undefined") {
        tippy("[data-tippy-content]", {
          animation: "shift-away",
          theme: "translucent",
          placement: "top",
          allowHTML: true
        });
      }
    }

    document.addEventListener("DOMContentLoaded", () => {
      setTimeout(initModernFintechLibraries, 250);
      initAppDates();
      initTheme();
      loadDashboardData();
      loadRegisteredClients();
      loadClientDirectory();
      loadAccruedInterest();

      // Keyboard shortcut for omni search '/'
      document.addEventListener("keydown", (e) => {
        if (e.key === "/" && document.activeElement.tagName !== "INPUT" && document.activeElement.tagName !== "TEXTAREA") {
          e.preventDefault();
          const omni = document.getElementById("globalOmniSearch");
          if (omni) omni.focus();
        }
      });
    });

    function initAppDates() {
      const todayIso = new Date().toISOString().split("T")[0];
      ["quickDate", "expDate", "fdStartDate", "settleDate", "newClientStart", "batchDateInput"].forEach(id => {
        const el = document.getElementById(id);
        if (el) el.value = todayIso;
      });
    }

    function initTheme() {
      const isDark = localStorage.getItem("savings_dark_theme") === "true";
      if (isDark) {
        document.body.classList.add("dark-mode");
        const icon = document.getElementById("themeIcon");
        if (icon) icon.className = "fas fa-sun";
      }
    }

    function toggleDarkMode() {
      document.body.classList.toggle("dark-mode");
      const isDark = document.body.classList.contains("dark-mode");
      localStorage.setItem("savings_dark_theme", isDark ? "true" : "false");
      const icon = document.getElementById("themeIcon");
      if (icon) icon.className = isDark ? "fas fa-sun" : "fas fa-moon";
      if (chartTrend) renderTrendChart(null, true);
      if (chartStatus) renderStatusDoughnut(null, true);
    }

    function escapeHtml(str) {
      if (str === null || str === undefined) return "";
      return String(str)
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#039;");
    }

    function formatAgentBadge(agentCode) {
      const code = String(agentCode || "").trim().toUpperCase();
      const clean = (code === "CC") ? "CC" : "PP";
      const badgeClass = clean === "PP" ? "badge-live" : "badge-hold";
      return `<span class="badge ${badgeClass}">${clean}</span>`;
    }

    function switchView(viewName) {
      currentView = viewName;
      document.querySelectorAll(".nav-tab").forEach(tab => {
        tab.classList.toggle("active", tab.getAttribute("data-view") === viewName);
      });
      document.querySelectorAll(".tab-pane").forEach(pane => {
        pane.classList.toggle("active", pane.id === "view-" + viewName);
      });

      if (viewName === "dashboard") loadDashboardData();
      else if (viewName === "daily") loadDailyGrid();
      else if (viewName === "clients") loadRegisteredClients();
      else if (viewName === "accounts") loadClientDirectory();
      else if (viewName === "ledger" && !activeLedgerAccount) {
        const rowToLoad = (allAccountsDirectory && allAccountsDirectory.length > 0) ? allAccountsDirectory[0].row : 3;
        selectAccountForLedgerByRow(rowToLoad);
      }
      else if (viewName === "agents") loadAgentsData();
      else if (viewName === "expenses") loadExpenseData();
      else if (viewName === "fd") loadFdData();
      else if (viewName === "report") loadReportSummary();
      else if (viewName === "interest") loadAccruedInterest();
      else if (viewName === "audit") loadAuditLogs();
    }

    function refreshCurrentView() {
      switchView(currentView);
      showToast("View refreshed with latest data.", "info");
    }

    function openModal(id) {
      const m = document.getElementById(id);
      if (m) m.classList.add("open");
    }

    function closeModal(id) {
      const m = document.getElementById(id);
      if (m) m.classList.remove("open");
    }

    // Global accessibility: Escape key dismisses active modal dialogs & dropdowns
    document.addEventListener("keydown", function(e) {
      if (e.key === "Escape") {
        document.querySelectorAll(".modal-overlay.open").forEach(m => m.classList.remove("open"));
        const omniDrop = document.getElementById("omniSearchResults");
        if (omniDrop) omniDrop.classList.remove("open");
        const quickDrop = document.getElementById("quickClientDropdown");
        if (quickDrop) quickDrop.classList.remove("open");
        const ledDrop = document.getElementById("ledgerSearchDropdown");
        if (ledDrop) ledDrop.classList.remove("open");
      }
    });

    // Dismiss floating search dropdowns on outside click
    document.addEventListener("click", function(e) {
      const omniDrop = document.getElementById("omniSearchResults");
      const omniInput = document.getElementById("globalOmniSearch");
      if (omniDrop && !omniDrop.contains(e.target) && e.target !== omniInput) {
        omniDrop.classList.remove("open");
      }

      const quickDrop = document.getElementById("quickClientDropdown");
      const quickInput = document.getElementById("quickClientSearch");
      if (quickDrop && !quickDrop.contains(e.target) && e.target !== quickInput) {
        quickDrop.classList.remove("open");
      }

      const ledDrop = document.getElementById("ledgerSearchDropdown");
      const ledInput = document.getElementById("ledgerSearchInput");
      if (ledDrop && !ledDrop.contains(e.target) && e.target !== ledInput) {
        ledDrop.classList.remove("open");
      }
    });

    function showToast(message, type = "success") {
      const container = document.getElementById("toastContainer");
      if (!container) return;
      const toast = document.createElement("div");
      toast.className = "toast toast-" + type;
      toast.innerHTML = "<span>" + (type === "danger" ? "⚠️" : (type === "info" ? "ℹ️" : "✓")) + "</span> <span>" + message + "</span>";
      container.appendChild(toast);
      setTimeout(() => toast.remove(), 4000);
    }

    function requirePin(onSuccess, actionPrompt) {
      if (isPinUnlocked && verifiedPin) return true;
      pendingPinAction = onSuccess;
      openModal("modalPin");
      const inp = document.getElementById("modalPinInput");
      if (inp) {
        inp.value = "";
        setTimeout(() => inp.focus(), 150);
      }
      return false;
    }

    function togglePinLock() {
      if (isPinUnlocked) {
        isPinUnlocked = false;
        verifiedPin = "";
        const badge = document.getElementById("pinStatusBadge");
        if (badge) {
          badge.className = "pin-badge locked";
          document.getElementById("pinBadgeText").innerText = "Enter PIN";
        }
        const banner = document.getElementById("quickLockBanner");
        if (banner) banner.style.display = "flex";
        showToast("Edit mode locked.", "info");
      } else {
        openModal("modalPin");
      }
    }

    function verifyPinAction() {
      const input = (document.getElementById("modalPinInput").value || "").trim();
      if (!input) {
        showToast("Please enter master security PIN.", "danger");
        return;
      }

      callServer("verifyPin", [input], (res) => {
        if (res && (res.success || res.ok)) {
          isPinUnlocked = true;
          verifiedPin = input;
          const badge = document.getElementById("pinStatusBadge");
          if (badge) {
            badge.className = "pin-badge verified";
            document.getElementById("pinBadgeText").innerText = "Edit Mode Active";
          }
          closeModal("modalPin");
          const banner = document.getElementById("quickLockBanner");
          if (banner) banner.style.display = "none";
          showToast("PIN verified. Edit mode active.", "success");
          if (pendingPinAction) {
            const act = pendingPinAction;
            pendingPinAction = null;
            act();
          }
        } else {
          showToast(res ? res.message : "Invalid PIN. Access denied.", "danger");
        }
      });
    }

    // Global Transport Mode: 'REST' | 'GAS' | 'LOCAL'
    let currentTransportMode = 'LOCAL';

    // Check if Node REST Server is reachable
    let isNodeApiReachable = false;
    if (window.location.protocol.startsWith('http') && !window.location.hostname.includes('google')) {
      fetch('/api/status', { method: 'GET', headers: { 'Accept': 'application/json' } })
        .then(r => r.json())
        .then(data => {
          if (data && data.ok) {
            isNodeApiReachable = true;
            currentTransportMode = 'REST';
            console.log('[API] Node REST API Server detected and connected! Mode: REST');
            const b = document.getElementById('aiTransportBadge');
            if (b) b.innerHTML = '<i class="fas fa-bolt mr-4"></i> Node REST API';
            initServerSentEvents();
          }
        })
        .catch(() => {
          console.log('[API] Node REST API not active, falling back to GAS/Local');
        });
    }

    // Live Server-Sent Events (SSE) Listener
    function initServerSentEvents() {
      if (!window.EventSource || !isNodeApiReachable) return;
      try {
        const es = new EventSource('/api/live-stream');
        es.onmessage = function(e) {
          try {
            const data = JSON.parse(e.data);
            if (data.event === 'TRANSACTION_ADDED' || data.event === 'CLIENT_REGISTERED') {
              showToast('Live Update Received: ' + data.event.replace('_', ' '), 'info');
              if (currentView === 'dashboard') loadDashboardData();
              else if (currentView === 'accounts') loadClientDirectory();
              else if (currentView === 'clients') loadRegisteredClients();
              else if (currentView === 'interest') loadAccruedInterest();
            }
          } catch(err) {}
        };
        es.onerror = function() {
          es.close();
        };
      } catch(e) {}
    }

    function callServer(funcName, args, callback) {
      // 1. If Node REST API server is connected, route to REST endpoint
      if (isNodeApiReachable) {
        callNodeRestApi(funcName, args, callback);
        return;
      }

      // 2. If running inside Google Apps Script iframe
      if (typeof google !== "undefined" && google.script && google.script.run) {
        currentTransportMode = 'GAS';
        let runner = google.script.run
          .withSuccessHandler(callback)
          .withFailureHandler((err) => {
            showToast("Server Error: " + err.message, "danger");
          });
        runner[funcName].apply(runner, args);
        return;
      }

      // 3. Standalone Offline / Local Mock Mode
      currentTransportMode = 'LOCAL';
      handleLocalMock(funcName, args, callback);
    }

    function callNodeRestApi(funcName, args, callback) {
      args = args || [];
      const opts = { headers: { 'Accept': 'application/json', 'Content-Type': 'application/json' } };

      let endpoint = '';
      let method = 'GET';
      let body = null;

      switch(funcName) {
        case 'getDashboardData':
          endpoint = '/api/dashboard';
          break;
        case 'getClientDirectory':
          endpoint = '/api/accounts';
          break;
        case 'getClientsList':
          endpoint = '/api/clients';
          break;
        case 'getAccruedInterestData':
        case 'getAllInterestReportData':
          endpoint = '/api/interest';
          break;
        case 'getClientLedgerData':
          endpoint = '/api/ledger/' + encodeURIComponent(args[0] || 'SA-1');
          break;
        case 'getStaleAccounts':
          endpoint = '/api/stale-accounts';
          break;
        case 'getAiInsights':
          endpoint = '/api/ai/insights';
          break;
        case 'getAiForecast':
          endpoint = '/api/ai/forecast';
          break;
        case 'verifyPin':
          endpoint = '/api/auth/verify-pin';
          method = 'POST';
          body = JSON.stringify({ pin: args[0] });
          break;
        case 'addNewClient':
          endpoint = '/api/clients';
          method = 'POST';
          body = JSON.stringify({ name: args[0], phone: args[1], agent: args[2] });
          break;
        case 'submitDailyEntry':
          endpoint = '/api/transactions';
          method = 'POST';
          body = JSON.stringify({ accNo: args[0], date: args[1], type: args[2], amount: args[3], notes: args[4] });
          break;
        default:
          // Fallback to local mock if endpoint not explicitly mapped
          handleLocalMock(funcName, args, callback);
          return;
      }

      fetch(endpoint, { method, ...opts, body })
        .then(r => r.json())
        .then(data => {
          callback(data);
        })
        .catch(err => {
          console.warn('[REST API Error]', funcName, err);
          handleLocalMock(funcName, args, callback);
        });
    }

    // =========================================================================
    // 1. DASHBOARD & CHARTS
    // =========================================================================
    function loadDashboardData() {
      callServer("getDashboardData", [], (res) => {
        if (!res || (!res.success && !res.ok)) return;
        renderDashboard(res.data);
      });
    }

    function renderDashboard(data) {
      document.getElementById("dashTotalCol").innerText = "₹" + (data.totalCollections || 0).toLocaleString("en-IN");
      document.getElementById("dashTotalRet").innerText = "₹" + (data.totalReturned || 0).toLocaleString("en-IN");
      document.getElementById("dashNetPort").innerText = "₹" + (data.netPortfolio || 0).toLocaleString("en-IN");
      document.getElementById("dashAccruedInt").innerText = "₹" + Math.round(data.accruedInterest || 0).toLocaleString("en-IN");

      const fd = data.fd || {};
      document.getElementById("dashFdPrincipal").innerText = "₹" + (fd.totalPrincipal || 0).toLocaleString("en-IN");
      document.getElementById("dashFdMonthlyInt").innerText = `Monthly interest: ₹${(fd.monthlyInterestObligation || 0).toLocaleString("en-IN")} @ 2%`;

      const exp = data.expenses || {};
      document.getElementById("dashYtdExpenses").innerText = "₹" + (exp.ytdExpenses || 0).toLocaleString("en-IN");
      document.getElementById("dashNetCash").innerText = "₹" + (data.netCashPosition || 0).toLocaleString("en-IN");

      // Leaderboard
      const lbBody = document.getElementById("dashLeaderboardBody");
      if (lbBody && data.leaderboard) {
        lbBody.innerHTML = data.leaderboard.map(item => `
          <tr>
            <td class="font-bold text-center">${item.rank}</td>
            <td><strong>${escapeHtml(item.name)}</strong></td>
            <td>${formatAgentBadge(item.agent)}</td>
            <td class="text-right font-800 font-mono color-success">₹${item.netBalance.toLocaleString("en-IN")}</td>
            <td class="text-center">
              <button class="btn btn-secondary btn-sm" onclick="selectAccountForLedgerByRow(${item.row})">Passbook</button>
            </td>
          </tr>
        `).join("");
      }

      // Agent Breakdown Table
      const agBody = document.getElementById("dashAgentTableBody");
      if (agBody && data.agentBreakdown) {
        const cleanBreakdown = (data.agentBreakdown || []).filter(a => a.agent === 'PP' || a.agent === 'CC');
        agBody.innerHTML = cleanBreakdown.map(a => `
          <tr>
            <td class="font-bold color-brand">${formatAgentBadge(a.agent)}</td>
            <td>${a.accounts}</td>
            <td class="color-success font-bold">${a.liveAccounts}</td>
            <td class="text-right font-mono font-bold">₹${a.deposited.toLocaleString("en-IN")}</td>
            <td class="text-right font-mono color-danger">₹${a.returned.toLocaleString("en-IN")}</td>
          </tr>
        `).join("");
      }

      // Render Charts
      renderTrendChart(data);
      renderStatusDoughnut(data.statusBreakdown);
    }

    function renderTrendChart(data, refreshOnly = false) {
      const ctx = document.getElementById("chartMonthlyTrendCanvas");
      if (!ctx) return;

      const labels = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"];
      const colData = [2400000, 2600000, 2800000, 3100000, 2900000, 3200000, 3400000, 3100000, 2900000, 3050000, 3200000, 2800000];
      const retData = [900000, 1100000, 1050000, 1200000, 1150000, 1300000, 1400000, 1250000, 1100000, 1180000, 1240000, 1100000];

      if (chartTrend) chartTrend.destroy();

      const isDark = document.body.classList.contains("dark-mode");
      const gridColor = isDark ? "rgba(255,255,255,0.08)" : "rgba(0,0,0,0.06)";
      const textColor = isDark ? "#94a3b8" : "#64748b";

      chartTrend = new Chart(ctx, {
        type: "line",
        data: {
          labels: labels,
          datasets: [
            {
              label: "Collections (₹)",
              data: colData,
              borderColor: "#2563eb",
              backgroundColor: "rgba(37, 99, 235, 0.1)",
              fill: true,
              tension: 0.35,
              borderWidth: 2
            },
            {
              label: "Returned Payouts (₹)",
              data: retData,
              borderColor: "#dc2626",
              backgroundColor: "rgba(220, 38, 38, 0.05)",
              fill: true,
              tension: 0.35,
              borderWidth: 2
            }
          ]
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: {
            legend: { labels: { color: textColor, font: { size: 11, family: 'Inter' } } }
          },
          scales: {
            x: { grid: { color: gridColor }, ticks: { color: textColor } },
            y: { grid: { color: gridColor }, ticks: { color: textColor, callback: v => "₹" + (v/100000).toFixed(0) + "L" } }
          }
        }
      });
    }

    function renderStatusDoughnut(breakdown, refreshOnly = false) {
      const ctx = document.getElementById("chartStatusDoughnutCanvas");
      if (!ctx) return;

      if (chartStatus) chartStatus.destroy();

      const labels = (breakdown || []).map(b => b.status);
      const counts = (breakdown || []).map(b => b.accounts);
      const colors = (breakdown || []).map(b => b.color || "#2563eb");

      const isDark = document.body.classList.contains("dark-mode");
      const textColor = isDark ? "#94a3b8" : "#64748b";

      chartStatus = new Chart(ctx, {
        type: "doughnut",
        data: {
          labels: labels.length > 0 ? labels : ["LIVE", "CLOSED", "HOLD"],
          datasets: [{
            data: counts.length > 0 ? counts : [249, 330, 82],
            backgroundColor: colors.length > 0 ? colors : ["#16a34a", "#dc2626", "#d97706"],
            borderWidth: 0
          }]
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: {
            legend: { position: "bottom", labels: { color: textColor, font: { size: 11, family: 'Inter' } } }
          },
          cutout: "68%"
        }
      });
    }

    // =========================================================================
    // 2. QUICK ENTRY SYSTEM
    // =========================================================================
    function handleQuickPickerInput(val) {
      const q = (val || "").trim().toUpperCase();
      const menu = document.getElementById("quickClientDropdown");
      if (!menu) return;

      if (!q) {
        menu.classList.remove("open");
        return;
      }

      const matches = allAccountsDirectory.filter(c => 
        (c.name || "").toUpperCase().includes(q) || (c.accNo || "").toUpperCase().includes(q) || (c.phone || "").includes(q)
      ).slice(0, 8);

      if (matches.length === 0) {
        menu.innerHTML = `<div class="p-2 color-muted font-xs text-center">No matching accounts found</div>`;
        menu.classList.add("open");
        return;
      }

      menu.innerHTML = matches.map(c => `
        <div class="client-dropdown-item" onclick="selectQuickClient(${c.row})">
          <div><strong>${escapeHtml(c.name)}</strong> <span class="font-mono color-brand font-xs">(${escapeHtml(c.accNo)})</span></div>
          <div class="font-xs color-muted">Agent: ${escapeHtml(c.agent)} • Net Bal: ₹${(c.netBalance || 0).toLocaleString("en-IN")}</div>
        </div>
      `).join("");
      menu.classList.add("open");
    }

    function selectQuickClient(rowNum) {
      const client = allAccountsDirectory.find(c => c.row === rowNum);
      if (!client) return;

      document.getElementById("quickClientSearch").value = `${client.name} (${client.accNo})`;
      document.getElementById("quickClientRow").value = client.row;
      document.getElementById("quickClientDropdown").classList.remove("open");

      document.getElementById("qAccNo").innerText = client.accNo;
      document.getElementById("qAgent").innerText = client.agent;
      document.getElementById("qCurBal").innerText = "₹" + (client.netBalance || 0).toLocaleString("en-IN");
      document.getElementById("quickAccountSummary").style.display = "grid";

      recalcQuickProjected();
    }

    function onQuickTypeChange() {
      recalcQuickProjected();
    }

    function recalcQuickProjected() {
      const row = parseInt(document.getElementById("quickClientRow").value, 10);
      const client = allAccountsDirectory.find(c => c.row === row);
      if (!client) return;

      const amt = parseFloat(document.getElementById("quickAmount").value) || 0;
      const isReturn = (document.getElementById("quickEntryType").value === "RETURN");
      const proj = isReturn ? (client.netBalance - amt) : (client.netBalance + amt);

      const el = document.getElementById("qProjBal");
      if (el) el.innerText = "₹" + Math.round(proj).toLocaleString("en-IN");
    }

    function submitQuickTransaction(e) {
      e.preventDefault();
      const row = parseInt(document.getElementById("quickClientRow").value, 10);
      const dateStr = document.getElementById("quickDate").value;
      const type = document.getElementById("quickEntryType").value;
      const amt = parseFloat(document.getElementById("quickAmount").value) || 0;

      if (!row || !amt) {
        showToast("Please select a client account and enter amount.", "danger");
        return;
      }

      if (!requirePin(() => executeSubmitQuick(row, dateStr, type, amt))) return;
      executeSubmitQuick(row, dateStr, type, amt);
    }

    function executeSubmitQuick(row, dateStr, type, amt) {
      const btn = document.getElementById("btnSubmitQuick");
      if (btn) btn.disabled = true;

      callServer("submitDailyEntry", [{ rowNum: row, dateStr: dateStr, entryType: type, amount: amt, mode: "ADD" }], (res) => {
        if (btn) btn.disabled = false;
        if (res && (res.success || res.ok)) {
          showToast(res.message, "success");
          generateQuickReceipt(row, dateStr, type, amt);
          loadClientDirectory();
          loadDashboardData();
      loadRegisteredClients();
        } else {
          showToast(res ? res.message : "Error saving transaction.", "danger");
        }
      });
    }

    function generateQuickReceipt(row, dateStr, type, amt) {
      const client = allAccountsDirectory.find(c => c.row === row) || {};
      const newBal = (type === "RETURN") ? (client.netBalance - amt) : (client.netBalance + amt);

      const receipt = `SAVINGS • COLLECTION RECEIPT\n` +
        `----------------------------------------\n` +
        `Receipt Date: ${dateStr}\n` +
        `Account No:   ${client.accNo || "-"}\n` +
        `Customer:     ${client.name || "-"}\n` +
        `Agent:        ${client.agent || "PP"}\n` +
        `Type:         ${type === "RETURN" ? "PAYOUT RETURN" : "DAILY DEPOSIT"}\n` +
        `Amount Paid:  ₹${amt.toLocaleString("en-IN")}\n` +
        `New Balance:  ₹${newBal.toLocaleString("en-IN")}\n` +
        `----------------------------------------\n` +
        `Thank you for banking with SAVINGS.`;

      const box = document.getElementById("quickReceiptPreview");
      if (box) box.innerText = receipt;

    }

    function resetQuickForm() {
      document.getElementById("formQuickEntry").reset();
      document.getElementById("quickClientRow").value = "";
      document.getElementById("quickAccountSummary").style.display = "none";
      initAppDates();
    }

    // =========================================================================
    // 3. DAILY GRID MATRIX
    // =========================================================================
    function loadDailyGrid(monthKey) {
      callServer("getDailyGridData", [monthKey || "CURRENT"], (res) => {
        if (!res || (!res.success && !res.ok)) return;
        gridCache = res;
        renderGridMonthSelect(res.availableMonths, res.currentMonth);
        renderMatrixTable(res);
      });
    }

    function renderGridMonthSelect(months, current) {
      const sel = document.getElementById("gridMonthSelect");
      if (!sel || !months) return;
      sel.innerHTML = months.map(m => `<option value="${m}" ${m === current ? 'selected' : ''}>${m}</option>`).join("");
    }

    function renderMatrixTable(data) {
      const thead = document.getElementById("matrixHead");
      const tbody = document.getElementById("matrixBody");
      const tfoot = document.getElementById("matrixFoot");
      if (!thead || !tbody) return;

      const cols = data.columns || [];
      const rows = data.rows || [];

      // Render Header
      thead.innerHTML = `
        <tr>
          <th class="sticky-col w-75">Acc No</th>
          <th class="sticky-col sticky-col-name">Customer Name</th>
          <th class="sticky-col sticky-col-agent w-60">Agent</th>
          ${cols.map(c => `<th class="w-60 font-mono" title="${c.fullDateStr}">${c.displayStr}</th>`).join("")}
        </tr>
      `;

      if (rows.length === 0) {
        tbody.innerHTML = `<tr><td colspan="${cols.length + 3}" class="text-center p-3 color-muted">No records found for ${data.currentMonth}.</td></tr>`;
        return;
      }

      // Column Totals
      const colTotals = {};
      cols.forEach(c => colTotals[c.colIndex] = 0);

      // Render Rows
      tbody.innerHTML = rows.map(r => {
        return `
          <tr>
            <td class="sticky-col font-bold font-mono">${escapeHtml(r.accNo)}</td>
            <td class="sticky-col sticky-col-name"><strong>${escapeHtml(r.name)}</strong></td>
            <td class="sticky-col sticky-col-agent text-center">${formatAgentBadge(r.agent)}</td>
            ${cols.map(c => {
              const val = r.amounts ? r.amounts[c.colIndex] : null;
              if (val !== undefined && val !== null && val !== "") {
                const num = parseFloat(val);
                colTotals[c.colIndex] += num;
                const cls = num > 0 ? "cell-deposit" : (num < 0 ? "cell-return" : "");
                const disp = num === 0 ? "-" : (num > 0 ? num : "-" + Math.abs(num));
                return `<td class="grid-cell excel-cell ${cls}" onclick="onGridCellClick(${r.row}, ${c.colIndex}, '${c.isoDate}', ${num})">${disp}</td>`;
              }
              return `<td class="grid-cell excel-cell color-muted" onclick="onGridCellClick(${r.row}, ${c.colIndex}, '${c.isoDate}', 0)">-</td>`;
            }).join("")}
          </tr>
        `;
      }).join("");

      // Render Footer Sum
      if (tfoot) {
        tfoot.innerHTML = `
          <tr class="grid-footer-row font-mono">
            <td class="sticky-col text-center font-bold" colspan="3">DAILY TOTALS</td>
            ${cols.map(c => {
              const tot = colTotals[c.colIndex] || 0;
              return `<td class="text-right font-bold ${tot > 0 ? 'color-success' : (tot < 0 ? 'color-danger' : 'color-muted')}">₹${tot.toLocaleString("en-IN")}</td>`;
            }).join("")}
          </tr>
        `;
      }
    }

    function onGridCellClick(row, colIndex, isoDate, currentVal) {
      if (!isPinUnlocked) {
        requirePin(null, "Enter Master PIN (2020) to enable cell editing.");
        return;
      }
      promptGridCellEdit(row, colIndex, isoDate, currentVal);
    }

    function promptGridCellEdit(row, colIndex, isoDate, currentVal) {
      Swal.fire({
        title: "Edit Matrix Cell",
        html: `
          <div class="text-left font-xs mb-8">
            <div><strong>Date:</strong> ${isoDate}</div>
            <div><strong>Current Value:</strong> ₹${currentVal}</div>
          </div>
          <input type="number" step="any" id="swalCellAmount" class="form-control font-lg font-mono text-center font-bold" value="${currentVal}">
          <div class="font-xs color-muted mt-2">Enter positive amount for Deposit, negative for Return payout, 0 to clear.</div>
        `,
        showCancelButton: true,
        confirmButtonText: "Save Cell",
        preConfirm: () => {
          return document.getElementById("swalCellAmount").value;
        }
      }).then(res => {
        if (!res.isConfirmed) return;
        const newAmt = parseFloat(res.value) || 0;
        callServer("saveCellEntry", [{ row: row, colIndex: colIndex, date: isoDate, amount: newAmt }], (r) => {
          if (r && (r.success || r.ok)) {
            showToast("Matrix cell updated.", "success");
            loadDailyGrid(gridCache ? gridCache.currentMonth : "CURRENT");
          } else {
            showToast(r ? r.message : "Error saving cell", "danger");
          }
        });
      });
    }

    function exportGridToExcel() {
      if (!gridCache || !gridCache.rows) return;
      const table = document.getElementById("matrixTable");
      const wb = XLSX.utils.table_to_book(table, { sheet: gridCache.currentMonth || "DAILY_GRID" });
      XLSX.writeFile(wb, `SAVINGS_DAILY_GRID_${gridCache.currentMonth || "EXPORT"}.xlsx`);
      showToast("Grid exported to Excel.", "success");
    }

    // =========================================================================
    // 4. ACCOUNTS DIRECTORY
    // =========================================================================
    function loadClientDirectory() {
      callServer("getClientDirectory", [], (res) => {
        if (res && (res.success || res.ok)) {
          allAccountsDirectory = res.clients || [];
          populateAgentDropdowns(allAccountsDirectory);
          renderCompleteDirectory();
        }
      });
    }

    function populateAgentDropdowns(clients) {
      const agents = ["PP", "CC"];
      ["dirAgentFilter", "gridAgentSelect"].forEach(id => {
        const sel = document.getElementById(id);
        if (sel) {
          const cur = sel.value;
          sel.innerHTML = `<option value="ALL">All Agents</option>` + agents.map(a => `<option value="${a}">${a}</option>`).join("");
          if (cur) sel.value = cur;
        }
      });
    }

    function onDirectoryFilterChange() {
      renderCompleteDirectory();
    }

    function renderCompleteDirectory() {
      const tbody = document.getElementById("directoryTableBody");
      if (!tbody) return;

      const q = (document.getElementById("dirSearchInput")?.value || "").trim().toUpperCase();
      const stFilter = document.getElementById("dirStatusFilter")?.value || "ALL";
      const agFilter = document.getElementById("dirAgentFilter")?.value || "ALL";
      const sortMode = document.getElementById("dirSortSelect")?.value || "net_desc";

      let filtered = allAccountsDirectory.filter(c => {
        if (stFilter !== "ALL") {
          const cSt = (c.status || "").toUpperCase();
          if (stFilter === "LIVE" && !cSt.includes("LIVE") && cSt !== "ACTIVE") return false;
          if (stFilter === "CLOSED" && !cSt.includes("CLOSE")) return false;
          if (stFilter === "HOLD" && !cSt.includes("HOLD")) return false;
        }
        if (agFilter !== "ALL" && (c.agent || "").toUpperCase() !== agFilter) return false;
        if (q) {
          const mName = (c.name || "").toUpperCase().includes(q);
          const mAcc = (c.accNo || "").toUpperCase().includes(q);
          const mPhone = (c.phone || "").includes(q);
          if (!mName && !mAcc && !mPhone) return false;
        }
        return true;
      });

      // Sorting
      if (sortMode === "net_desc") filtered.sort((a, b) => b.netBalance - a.netBalance);
      else if (sortMode === "net_asc") filtered.sort((a, b) => a.netBalance - b.netBalance);
      else if (sortMode === "name_asc") filtered.sort((a, b) => a.name.localeCompare(b.name));
      else if (sortMode === "acc_asc") filtered.sort((a, b) => parseInt(a.accNo.replace(/\D/g, "")||0) - parseInt(b.accNo.replace(/\D/g, "")||0));

      document.getElementById("dirAccountsSubtitle").innerText = `Showing ${filtered.length} of ${allAccountsDirectory.length} accounts • Instant search, auto-sort & 1-click passbook`;

      if (filtered.length === 0) {
        tbody.innerHTML = `<tr><td colspan="10" class="text-center p-3 color-muted">No accounts matching filters.</td></tr>`;
        return;
      }

      tbody.innerHTML = filtered.map(c => `
        <tr>
          <td class="font-mono font-bold color-brand">${escapeHtml(c.accNo)}</td>
          <td><strong>${escapeHtml(c.name)}</strong></td>
          <td class="font-mono font-xs">${escapeHtml(c.phone || "-")}</td>
          <td class="text-center">${formatAgentBadge(c.agent)}</td>
          <td class="text-center"><span class="badge ${c.status === 'LIVE' ? 'badge-live' : (c.status === 'CLOSED' ? 'badge-closed' : 'badge-hold')}">${escapeHtml(c.status)}</span></td>
          <td class="font-xs color-muted">${escapeHtml(c.startDate)}</td>
          <td class="text-right font-mono font-bold">₹${(c.deposited || 0).toLocaleString("en-IN")}</td>
          <td class="text-right font-mono color-danger">₹${(c.returned || 0).toLocaleString("en-IN")}</td>
          <td class="text-right font-mono font-800 color-success">₹${(c.netBalance || 0).toLocaleString("en-IN")}</td>
          <td class="text-center">
            <button class="btn btn-secondary btn-sm" onclick="selectAccountForLedgerByRow(${c.row})" title="Open Full Passbook Statement">
              <i class="fas fa-book-open"></i> Passbook
            </button>
          </td>
        </tr>
      `).join("");
    }

    function exportDirectoryToExcel() {
      const table = document.querySelector("#view-accounts .data-table");
      const wb = XLSX.utils.table_to_book(table, { sheet: "ACCOUNTS_DIRECTORY" });
      XLSX.writeFile(wb, `SAVINGS_ACCOUNTS_DIRECTORY.xlsx`);
      showToast("Directory exported to Excel.", "success");
    }

    // =========================================================================
    // 5. CUSTOMER LEDGER & PASSBOOK
    // =========================================================================
    function openPassbookModal(identifier) {
      if (!identifier) {
        switchView("ledger");
        return;
      }
      let targetRow = null;
      if (typeof identifier === "number") {
        targetRow = identifier;
      } else {
        const q = String(identifier).trim().toUpperCase();
        let match = (allAccountsDirectory || []).find(a => (a.accNo || "").toUpperCase() === q || String(a.row) === q);
        if (!match && typeof allAccruedInterestAccounts !== "undefined" && allAccruedInterestAccounts) {
          match = allAccruedInterestAccounts.find(a => (a.accNo || "").toUpperCase() === q || String(a.row) === q);
        }
        if (!match && (allAccountsDirectory || []).length > 0) {
          match = allAccountsDirectory.find(a => (a.name || "").toUpperCase() === q);
        }
        if (match) targetRow = match.row;
      }

      if (targetRow) {
        selectAccountForLedgerByRow(targetRow);
      } else {
        callServer("getClientLedgerData", [String(identifier), ""], (res) => {
          if (res && (res.success || res.ok) && res.data) {
            activeLedgerAccount = res.data;
            renderClientLedger(res.data);
            switchView("ledger");
          } else {
            switchView("ledger");
          }
        });
      }
    }

    function handleLedgerSearchInput(val) {
      const dropdown = document.getElementById("ledgerSearchDropdown");
      if (!dropdown) return;
      const q = (val || "").trim().toUpperCase();
      if (!q) {
        dropdown.innerHTML = "";
        dropdown.classList.remove("open");
        return;
      }

      const accountList = (typeof allAccountsDirectory !== "undefined" && allAccountsDirectory.length > 0)
        ? allAccountsDirectory
        : (typeof allAccruedInterestAccounts !== "undefined" ? allAccruedInterestAccounts : []);

      const matches = accountList.filter(a => 
        (a.accNo || "").toUpperCase().includes(q) || 
        (a.name || "").toUpperCase().includes(q) || 
        (a.phone || "").includes(q)
      ).slice(0, 8);

      if (matches.length === 0) {
        dropdown.innerHTML = `<div class="p-2 color-muted font-xs text-center">No accounts found</div>`;
        dropdown.classList.add("open");
        return;
      }

      dropdown.innerHTML = matches.map(a => `
        <div class="client-dropdown-item" onclick="selectLedgerAccountFromSearch('${escapeHtml(a.accNo)}')">
          <div class="d-flex justify-between items-center">
            <div>
              <span class="font-mono font-bold color-brand">${escapeHtml(a.accNo)}</span>
              <strong>${escapeHtml(a.name)}</strong>
            </div>
            <span class="badge ${a.status === 'ACTIVE' || a.status === 'LIVE' ? 'badge-live' : 'badge-closed'} font-xs">${escapeHtml(a.status || 'LIVE')}</span>
          </div>
          <div class="d-flex justify-between items-center font-xs color-muted mt-2">
            <span>Agent: ${escapeHtml(a.agent || 'PP')}</span>
            <span class="font-mono font-bold">₹${(a.netBalance || 0).toLocaleString("en-IN")}</span>
          </div>
        </div>
      `).join("");
      dropdown.classList.add("open");
    }

    function selectLedgerAccountFromSearch(accNo) {
      const dropdown = document.getElementById("ledgerSearchDropdown");
      if (dropdown) dropdown.classList.remove("open");
      const input = document.getElementById("ledgerSearchInput");
      if (input) input.value = "";
      openPassbookModal(accNo);
    }

    function selectAccountForLedgerByRow(rowNum) {
      callServer("getClientLedgerData", ["", rowNum], (res) => {
        if (!res || (!res.success && !res.ok)) return;
        activeLedgerAccount = res.data;
        renderClientLedger(res.data);
        switchView("ledger");
      });
    }

    function renderClientLedger(data) {
      const client = data.client || {};
      document.getElementById("ledAccNo").innerText = client.accNo || "-";
      const nameEl = document.getElementById("ledName");
      if (nameEl) nameEl.innerText = client.name || "-";
      document.getElementById("ledAgent").innerText = client.agent || "PP";
      document.getElementById("ledAgreementDate").innerText = client.agreementDate || "-";
      document.getElementById("ledTotalDep").innerText = "₹" + (client.totalDeposited || 0).toLocaleString("en-IN");
      document.getElementById("ledTotalRet").innerText = "₹" + (client.returnedAmount || 0).toLocaleString("en-IN");
      document.getElementById("ledNetBal").innerText = "₹" + (client.netBalance || 0).toLocaleString("en-IN");
      document.getElementById("ledAccruedInt").innerText = "₹" + (client.interest || 0).toLocaleString("en-IN");
      document.getElementById("ledFinalSettlement").innerText = "₹" + (client.netSettlement || 0).toLocaleString("en-IN");

      // Associated Accounts for this Client (Multi-Account Switcher)
      renderLedgerAssociatedAccounts(client);

      // Monthly Schedule
      const schedBody = document.getElementById("ledgerScheduleBody");
      if (schedBody) {
        schedBody.innerHTML = (data.schedule || []).map(s => `
          <tr>
            <td class="font-bold">${escapeHtml(s.month)}</td>
            <td class="text-right font-mono color-success">+₹${(s.deposited || 0).toLocaleString("en-IN")}</td>
            <td class="text-right font-mono color-danger">-₹${(s.returned || 0).toLocaleString("en-IN")}</td>
            <td class="text-right font-mono font-bold">₹${(s.cumulativeBalance || 0).toLocaleString("en-IN")}</td>
            <td class="text-center font-bold">${s.monthsHeld}</td>
            <td class="text-right font-mono color-warning font-bold">+₹${(s.interest || 0).toLocaleString("en-IN")}</td>
          </tr>
        `).join("");
      }

      // Transactions
      const txBody = document.getElementById("ledTransactionsBody") || document.getElementById("ledgerTransactionsBody");
      if (txBody) {
        txBody.innerHTML = (data.transactions || []).map(t => `
          <tr>
            <td class="font-xs">${escapeHtml(t.date)}</td>
            <td><span class="badge ${t.type.includes('Return') ? 'badge-closed' : 'badge-live'}">${escapeHtml(t.type)}</span></td>
            <td class="text-right font-mono font-bold ${t.amount < 0 ? 'color-danger' : 'color-success'}">
              ${t.amount < 0 ? '-₹' + Math.abs(t.amount).toLocaleString('en-IN') : '+₹' + t.amount.toLocaleString('en-IN')}
            </td>
            <td class="text-right font-mono font-xs">₹${t.runningBalance.toLocaleString('en-IN')}</td>
            <td class="text-center">
              <button class="btn btn-secondary btn-sm btn-icon color-danger" onclick="deleteTransactionPrompt('${t.isoDate}')" title="Delete Entry (PIN 2020)">
                <i class="fas fa-trash-alt"></i>
              </button>
            </td>
          </tr>
        `).join("");
      }
    }

    function renderLedgerAssociatedAccounts(client) {
      const assocBar = document.getElementById("ledgerAssociatedAccountsBar");
      if (!assocBar) return;

      const clientName = (client.name || "").trim().toUpperCase();
      const clientPhone = (client.phone || "").trim();
      const currentAcc = (client.accNo || "").trim().toUpperCase();

      const accountList = (typeof allAccountsDirectory !== "undefined" && allAccountsDirectory.length > 0)
        ? allAccountsDirectory
        : (typeof allAccruedInterestAccounts !== "undefined" ? allAccruedInterestAccounts : []);

      // Find all accounts belonging to this client
      let associated = accountList.filter(a => {
        const aName = (a.name || "").trim().toUpperCase();
        const aPhone = (a.phone || "").trim();
        return (clientName && aName === clientName) || (clientPhone && clientPhone.length >= 10 && aPhone === clientPhone);
      });

      // Also check allMasterClients notes for accounts
      if (typeof allMasterClients !== "undefined") {
        const mc = allMasterClients.find(c => (c.name || "").trim().toUpperCase() === clientName);
        if (mc && mc.notes) {
          const accMatches = mc.notes.match(/SA-\d+/gi) || [];
          accMatches.forEach(acc => {
            if (!associated.some(x => (x.accNo || "").toUpperCase() === acc.toUpperCase())) {
              const found = accountList.find(x => (x.accNo || "").toUpperCase() === acc.toUpperCase());
              if (found) associated.push(found);
              else associated.push({ accNo: acc, name: client.name, status: "LIVE", netBalance: 0, agent: client.agent || "PP" });
            }
          });
        }
      }

      // Ensure current account is in the list
      if (currentAcc && !associated.some(a => (a.accNo || "").toUpperCase() === currentAcc)) {
        associated.unshift({
          accNo: client.accNo,
          name: client.name,
          agent: client.agent,
          status: client.status || "LIVE",
          netBalance: client.netBalance || 0
        });
      }

      if (associated.length > 1) {
        const totalBal = associated.reduce((sum, a) => sum + (a.netBalance || 0), 0);
        assocBar.innerHTML = `
          <div class="client-accounts-switcher">
            <div class="switcher-meta">
              <span class="switcher-title"><i class="fas fa-layer-group color-brand"></i> Associated Accounts for ${escapeHtml(client.name)} (${associated.length})</span>
              <span class="switcher-portfolio">Total Client Portfolio: <strong>₹${totalBal.toLocaleString('en-IN')}</strong> across ${associated.length} accounts</span>
            </div>
            <div class="switcher-pills">
              ${associated.map(a => {
                const isCur = (a.accNo || "").toUpperCase() === currentAcc;
                const isLive = (a.status === 'LIVE' || a.status === 'ACTIVE');
                return `
                  <button class="switcher-pill ${isCur ? 'active' : ''}" onclick="openPassbookModal('${escapeHtml(a.accNo)}')">
                    <span class="pill-acc">${escapeHtml(a.accNo)}</span>
                    <span class="badge ${isLive ? 'badge-live' : 'badge-closed'} font-xs">${escapeHtml(a.status || 'LIVE')}</span>
                    <span class="pill-bal font-mono">₹${(a.netBalance || 0).toLocaleString('en-IN')}</span>
                    ${isCur ? '<span class="pill-cur-tag"><i class="fas fa-check-circle"></i> Active</span>' : ''}
                  </button>
                `;
              }).join('')}
            </div>
          </div>
        `;
        assocBar.style.display = "block";
      } else if (associated.length === 1) {
        assocBar.innerHTML = `
          <div class="client-accounts-switcher single-account">
            <div class="d-flex items-center gap-8 justify-between flex-wrap">
              <span class="switcher-title"><i class="fas fa-user-check color-brand"></i> Single Account Client:</span>
              <div class="d-flex items-center gap-8">
                <span class="font-mono font-bold color-brand">${escapeHtml(client.accNo)}</span>
                <span class="badge ${client.status === 'CLOSED' ? 'badge-closed' : 'badge-live'} font-xs">${escapeHtml(client.status || 'LIVE')}</span>
                <span class="font-mono font-bold">₹${(client.netBalance || 0).toLocaleString('en-IN')}</span>
              </div>
            </div>
          </div>
        `;
        assocBar.style.display = "block";
      } else {
        assocBar.innerHTML = "";
        assocBar.style.display = "none";
      }
    }

    function deleteTransactionPrompt(isoDate) {
      if (!activeLedgerAccount || !activeLedgerAccount.client) return;
      const row = activeLedgerAccount.client.row;

      if (!requirePin(() => executeDeleteTx(row, isoDate))) return;
      executeDeleteTx(row, isoDate);
    }

    function executeDeleteTx(row, isoDate) {
      Swal.fire({
        title: "Delete Transaction?",
        text: `Are you sure you want to delete and clear the collection on ${isoDate}?`,
        icon: "warning",
        showCancelButton: true,
        confirmButtonColor: "#dc2626",
        confirmButtonText: "Yes, Delete"
      }).then(res => {
        if (!res.isConfirmed) return;
        callServer("deleteTransactionEntry", [{ rowNum: row, date: isoDate }], r => {
          if (r && (r.success || r.ok)) {
            showToast("Transaction deleted.", "success");
            selectAccountForLedgerByRow(row);
            loadDashboardData();
      loadRegisteredClients();
          } else {
            showToast(r ? r.message : "Error deleting transaction.", "danger");
          }
        });
      });
    }



    function copyLedgerReceipt() {
      if (!activeLedgerAccount || !activeLedgerAccount.statementText) return;
      navigator.clipboard.writeText(activeLedgerAccount.statementText).then(() => {
        showToast("Statement copied to clipboard!", "success");
      });
    }

            function exportLedgerCsv() {
      if (!activeLedgerAccount || !activeLedgerAccount.schedule) {
        showToast("No active ledger schedule to export.", "warning");
        return;
      }
      const c = activeLedgerAccount.client || {};
      const lines = ["Month,Deposited,Returned,Net,Months Held,Accrued Interest,Cumulative Balance"];
      activeLedgerAccount.schedule.forEach(s => {
        lines.push(`"${s.month}",${s.deposited},${s.returned},${s.net},${s.monthsHeld},${s.interest},${s.cumulativeBalance}`);
      });
      const blob = new Blob([lines.join(String.fromCharCode(10))], { type: "text/csv;charset=utf-8;" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `SAVINGS_SCHEDULE_${c.accNo || 'ACCOUNT'}.csv`;
      a.click();
      showToast("Schedule CSV exported successfully.", "success");
    }

    function formatPdfCurrency(val) {
      const num = Number(val) || 0;
      const sign = num < 0 ? "-" : "";
      return `${sign}Rs. ${Math.abs(num).toLocaleString("en-IN")}`;
    }

    function exportLedgerPdf() {
      if (!activeLedgerAccount || !activeLedgerAccount.client) return;
      const { jsPDF } = window.jspdf;
      const doc = new jsPDF();
      const client = activeLedgerAccount.client;

      doc.setFontSize(15);
      doc.setTextColor(15, 23, 42);
      doc.text("SAVINGS • PASSBOOK STATEMENT", 14, 18);
      doc.setFontSize(9.5);
      doc.setTextColor(71, 85, 105);
      doc.text(`Account No: ${client.accNo} | Customer: ${client.name} | Agent: ${client.agent || 'PP'}`, 14, 25);
      doc.text(`Agreement Date: ${client.agreementDate || '-'} | Net Balance: ${formatPdfCurrency(client.netBalance)}`, 14, 31);

      doc.autoTable({
        startY: 37,
        head: [["Month", "Deposited", "Returned", "Cumulative", "Months Held", "Interest"]],
        body: (activeLedgerAccount.schedule || []).map(s => [
          s.month,
          formatPdfCurrency(s.deposited),
          formatPdfCurrency(s.returned),
          formatPdfCurrency(s.cumulativeBalance),
          s.monthsHeld,
          formatPdfCurrency(s.interest)
        ]),
        theme: "grid",
        styles: { fontSize: 8, cellPadding: 2.5, font: "helvetica" },
        headStyles: { fillColor: [15, 23, 42], textColor: [255, 255, 255], fontStyle: "bold", halign: "center" },
        columnStyles: {
          0: { fontStyle: "bold" },
          1: { halign: "right" },
          2: { halign: "right" },
          3: { halign: "right", fontStyle: "bold" },
          4: { halign: "center" },
          5: { halign: "right", textColor: [217, 119, 6] }
        },
        alternateRowStyles: { fillColor: [248, 250, 252] },
        didDrawPage: function(data) {
          const pageCount = doc.internal.getNumberOfPages();
          doc.setFontSize(8);
          doc.setTextColor(148, 163, 184);
          doc.text(`Page ${data.pageNumber} of ${pageCount}`, doc.internal.pageSize.width - 25, doc.internal.pageSize.height - 8);
          doc.text("SAVINGS Financial Management System • Official Passbook", 14, doc.internal.pageSize.height - 8);
        }
      });

      doc.save(`SAVINGS_${client.accNo}_STATEMENT.pdf`);
      showToast("PDF Statement downloaded.", "success");
    }

    function printPassbookStatement() {
      window.print();
    }

    // =========================================================================
    // 6. FIELD AGENTS
    // =========================================================================
    function loadAgentsData() {
      callServer("getAgentsData", [], (res) => {
        if (!res || (!res.success && !res.ok)) return;
        agentsCache = res.agents || [];
        renderAgentsTable(agentsCache);
      });
    }

    function renderAgentsTable(list) {
      const tbody = document.getElementById("agentsTableBody");
      if (!tbody) return;

      let totAcc = 0;
      let totCol = 0;
      let actCount = 0;

      tbody.innerHTML = list.map(a => {
        totAcc += (a.activeAccounts || 0);
        totCol += (a.totalCollections || 0);
        if (a.status === "ACTIVE") actCount++;

        return `
          <tr>
            <td class="font-bold color-brand font-mono">${escapeHtml(a.code)}</td>
            <td><strong>${escapeHtml(a.name)}</strong></td>
            <td class="font-mono font-xs">${escapeHtml(a.contact)}</td>
            <td class="text-center font-bold">${a.activeAccounts || 0}</td>
            <td class="text-right font-800 font-mono color-success">₹${(a.totalCollections || 0).toLocaleString("en-IN")}</td>
            <td class="text-center"><span class="badge ${a.status === 'ACTIVE' ? 'badge-live' : 'badge-closed'}">${escapeHtml(a.status)}</span></td>
            <td class="font-xs color-muted">${escapeHtml(a.remarks || "-")}</td>
            <td class="text-center">
              <button class="btn btn-secondary btn-sm" onclick="filterDirectoryByAgent('${escapeHtml(a.code)}')">View Clients</button>
            </td>
          </tr>
        `;
      }).join("");

      document.getElementById("agentTotalCount").innerText = list.length;
      document.getElementById("agentActiveCount").innerText = actCount;
      document.getElementById("agentTotalAccounts").innerText = totAcc;
      document.getElementById("agentTotalCollections").innerText = "₹" + totCol.toLocaleString("en-IN");
    }

    function filterDirectoryByAgent(agentCode) {
      switchView("accounts");
      const sel = document.getElementById("dirAgentFilter");
      if (sel) {
        sel.value = agentCode;
        onDirectoryFilterChange();
      }
    }

    function openNewAgentModal() {
      if (!requirePin(() => executeOpenNewAgentModal())) return;
      executeOpenNewAgentModal();
    }

    function executeOpenNewAgentModal() {
      Swal.fire({
        title: "Register New Field Agent",
        html: `
          <input type="text" id="swalAgentCode" class="form-control mb-2 text-uppercase" placeholder="Agent Code (e.g. AG-03, RAJ)" maxlength="10">
          <input type="text" id="swalAgentName" class="form-control mb-2" placeholder="Full Name">
          <input type="tel" id="swalAgentPhone" class="form-control mb-2" placeholder="Mobile Number">
          <input type="text" id="swalAgentRemarks" class="form-control" placeholder="Territory / Remarks">
        `,
        showCancelButton: true,
        confirmButtonText: "Add Agent",
        preConfirm: () => {
          const code = (document.getElementById("swalAgentCode").value || "").trim().toUpperCase();
          const name = (document.getElementById("swalAgentName").value || "").trim();
          if (!code || !name) {
            Swal.showValidationMessage("Agent code and name are required.");
            return false;
          }
          return {
            agentCode: code,
            name: name,
            phone: (document.getElementById("swalAgentPhone").value || "").trim(),
            remarks: (document.getElementById("swalAgentRemarks").value || "").trim()
          };
        }
      }).then(res => {
        if (!res.isConfirmed) return;
        callServer("addAgentEntry", [res.value], (r) => {
          if (r && (r.success || r.ok)) {
            showToast("Agent registered successfully.", "success");
            loadAgentsData();
          } else {
            showToast(r ? r.message : "Error saving agent.", "danger");
          }
        });
      });
    }

    // =========================================================================
    // 7. EXPENSES
    // =========================================================================
    function loadExpenseData() {
      callServer("getExpenseData", [], (res) => {
        if (!res || (!res.success && !res.ok)) return;
        expensesCache = res.expenses || [];
        renderExpenses(res);
      });
    }

    function renderExpenses(data) {
      document.getElementById("expYtdTotal").innerText = "₹" + (data.grandTotal || 0).toLocaleString("en-IN");
      document.getElementById("expMonthlyBurn").innerText = "₹" + Math.round((data.grandTotal || 0) / 12).toLocaleString("en-IN");

      if (data.categoryBreakdown && data.categoryBreakdown.length > 0) {
        document.getElementById("expTopCat").innerText = data.categoryBreakdown[0].category;
        document.getElementById("expTopCatAmt").innerText = "₹" + (data.categoryBreakdown[0].total || 0).toLocaleString("en-IN");
      }

      renderExpenseTable(data.expenses);
    }

    function renderExpenseTable(list) {
      const tbody = document.getElementById("expensesTableBody");
      if (!tbody) return;

      if (!list || list.length === 0) {
        tbody.innerHTML = `<tr><td colspan="8" class="text-center p-3 color-muted">No expense records found.</td></tr>`;
        return;
      }

      tbody.innerHTML = list.map(e => `
        <tr>
          <td class="font-mono font-bold color-brand">${escapeHtml(e.id)}</td>
          <td>${escapeHtml(e.date)}</td>
          <td><strong>${escapeHtml(e.category)}</strong></td>
          <td class="text-right font-mono font-800 color-danger">₹${(e.amount || 0).toLocaleString("en-IN")}</td>
          <td>${escapeHtml(e.vendor || "-")}</td>
          <td><span class="badge ${e.paymentMode === 'Bank Transfer' ? 'badge-live' : 'badge-hold'}">${escapeHtml(e.paymentMode)}</span></td>
          <td class="font-xs color-muted">${escapeHtml(e.notes || "-")}</td>
          <td class="text-center">
            <button class="btn btn-secondary btn-sm color-danger" onclick="deleteExpensePrompt('${e.id}')">
              <i class="fas fa-trash-alt"></i>
            </button>
          </td>
        </tr>
      `).join("");
    }

    function filterExpenseTable(val) {
      const q = (val !== undefined ? val : (document.getElementById("expSearchInput")?.value || "")).trim().toLowerCase();
      const catFilter = document.getElementById("expCatFilter")?.value || "ALL";

      if (!expensesCache) return;

      const filtered = expensesCache.filter(e => {
        const matchesQ = !q || 
          (e.vendor && e.vendor.toLowerCase().includes(q)) || 
          (e.notes && e.notes.toLowerCase().includes(q)) || 
          (e.category && e.category.toLowerCase().includes(q)) || 
          (e.id && e.id.toLowerCase().includes(q));
        const matchesCat = (catFilter === "ALL") || (e.category === catFilter);
        return matchesQ && matchesCat;
      });

      renderExpenseTable(filtered);
    }

    function openNewExpenseModal() {
      if (!requirePin(() => openModal("modalExpense"))) return;
      openModal("modalExpense");
    }

    function submitNewExpense(e) {
      e.preventDefault();
      const payload = {
        dateStr: document.getElementById("expDate").value,
        category: document.getElementById("expCategory").value,
        amount: parseFloat(document.getElementById("expAmount").value) || 0,
        paymentMode: document.getElementById("expMode").value,
        vendor: document.getElementById("expVendor").value,
        notes: document.getElementById("expNotes").value
      };

      callServer("addExpenseEntry", [payload], (res) => {
        if (res && (res.success || res.ok)) {
          showToast(res.message, "success");
          closeModal("modalExpense");
          document.getElementById("formExpense").reset();
          loadExpenseData();
          loadDashboardData();
      loadRegisteredClients();
        } else {
          showToast(res ? res.message : "Error saving expense", "danger");
        }
      });
    }

    function deleteExpensePrompt(id) {
      if (!requirePin(() => executeDeleteExpense(id))) return;
      executeDeleteExpense(id);
    }

    function executeDeleteExpense(id) {
      Swal.fire({
        title: "Delete Expense?",
        text: `Delete expense record ${id}?`,
        icon: "warning",
        showCancelButton: true,
        confirmButtonColor: "#dc2626",
        confirmButtonText: "Yes, Delete"
      }).then(res => {
        if (!res.isConfirmed) return;
        callServer("deleteExpenseEntry", [{ expense_id: id }], r => {
          if (r && (r.success || r.ok)) {
            showToast("Expense deleted.", "success");
            loadExpenseData();
            loadDashboardData();
      loadRegisteredClients();
          } else {
            showToast(r ? r.message : "Error deleting expense", "danger");
          }
        });
      });
    }

    function exportExpensesToExcel() {
      const table = document.querySelector("#view-expenses .data-table");
      const wb = XLSX.utils.table_to_book(table, { sheet: "EXPENSES" });
      XLSX.writeFile(wb, `SAVINGS_EXPENSES.xlsx`);
      showToast("Expenses exported to Excel.", "success");
    }

    // =========================================================================
    // 8. FIXED DEPOSITS (2%)
    // =========================================================================
    function loadFdData(status) {
      callServer("getFdData", [status || "ALL"], (res) => {
        if (!res || (!res.success && !res.ok)) return;
        fdCache = res.records || [];
        renderFdView(res);
      });
    }

    function renderFdView(data) {
      const stats = data.stats || {};
      document.getElementById("fdStatPrincipal").innerText = "₹" + (stats.totalPrincipal || 0).toLocaleString("en-IN");
      document.getElementById("fdStatAccounts").innerText = `${stats.activeAccounts || 0} active investor accounts`;
      const fdEl = document.getElementById("fdMonthlyInterest");
      if (fdEl) fdEl.innerText = "₹" + (stats.monthlyInterestObligation || 0).toLocaleString("en-IN");
      document.getElementById("fdStatInterestPaid").innerText = "₹" + (stats.totalInterestPaid || 0).toLocaleString("en-IN");
      document.getElementById("fdStatNetLiability").innerText = "₹" + (stats.netPendingLiability || 0).toLocaleString("en-IN");

      const tbody = document.getElementById("fdTableBody");
      if (!tbody) return;

      if (!data.records || data.records.length === 0) {
        tbody.innerHTML = `<tr><td colspan="13" class="text-center p-3 color-muted">No fixed deposits registered.</td></tr>`;
        return;
      }

      tbody.innerHTML = data.records.map(f => `
        <tr>
          <td class="font-mono font-bold color-brand">${escapeHtml(f.id)}</td>
          <td><strong>${escapeHtml(f.name)}</strong></td>
          <td class="font-mono font-xs">${escapeHtml(f.phone || "-")}</td>
          <td class="font-xs">${escapeHtml(f.dateStr)}</td>
          <td class="text-right font-mono font-bold">₹${(f.principal || 0).toLocaleString("en-IN")}</td>
          <td class="text-center font-bold color-warning">${f.rateMonthly}%/mo</td>
          <td class="text-center">${f.tenureMonths}m</td>
          <td class="font-xs">${escapeHtml(f.maturityDate)}</td>
          <td class="text-right font-mono font-bold color-brand">₹${(f.monthlyInterest || 0).toLocaleString("en-IN")}</td>
          <td class="text-right font-mono color-success">₹${(f.interestPaidToDate || 0).toLocaleString("en-IN")}</td>
          <td class="text-right font-mono font-800 color-danger">₹${(f.netPendingPayout || 0).toLocaleString("en-IN")}</td>
          <td class="text-center"><span class="badge ${f.status === 'LIVE' ? 'badge-live' : 'badge-closed'}">${escapeHtml(f.status)}</span></td>
          <td class="text-center">
            <button class="btn btn-secondary btn-sm" onclick="recordFdPayoutPrompt(${f.row}, '${f.id}', ${f.monthlyInterest})">Pay Int</button>
          </td>
        </tr>
      `).join("");
    }

    function recalcFdPreview() {
      const p = parseFloat(document.getElementById("fdPrincipal").value) || 0;
      const t = parseInt(document.getElementById("fdTenure").value, 10) || 12;
      const mInt = Math.round(p * 0.02);
      const mat = p + (mInt * t);

      document.getElementById("fdPreviewMonthlyInt").innerText = "₹" + mInt.toLocaleString("en-IN");
      document.getElementById("fdPreviewTotalMaturity").innerText = "₹" + mat.toLocaleString("en-IN");
    }

    function openNewFdModal() {
      if (!requirePin(() => openModal("modalFd"))) return;
      openModal("modalFd");
      recalcFdPreview();
    }

    function submitNewFd(e) {
      e.preventDefault();
      const payload = {
        customerName: document.getElementById("fdCustName").value,
        phone: document.getElementById("fdPhone").value,
        startDate: document.getElementById("fdStartDate").value,
        principal: parseFloat(document.getElementById("fdPrincipal").value) || 0,
        tenureMonths: parseInt(document.getElementById("fdTenure").value, 10) || 12
      };

      callServer("addFdEntry", [payload], (res) => {
        if (res && (res.success || res.ok)) {
          showToast(res.message, "success");
          closeModal("modalFd");
          loadFdData();
          loadDashboardData();
      loadRegisteredClients();
        } else {
          showToast(res ? res.message : "Error saving Fixed Deposit", "danger");
        }
      });
    }

    function recordFdPayoutPrompt(row, fdId, monthlyInt) {
      if (!requirePin(() => executeFdPayout(row, fdId, monthlyInt))) return;
      executeFdPayout(row, fdId, monthlyInt);
    }

    function executeFdPayout(row, fdId, monthlyInt) {
      Swal.fire({
        title: "Record FD Interest Payout",
        text: `Record monthly interest payout for contract ${fdId}:`,
        input: "number",
        inputValue: monthlyInt,
        showCancelButton: true,
        confirmButtonText: "Confirm Payout"
      }).then(res => {
        if (!res.isConfirmed) return;
        const amt = parseFloat(res.value) || 0;
        callServer("recordFdInterestPayout", [{ rowNum: row, amount: amt }], r => {
          if (r && (r.success || r.ok)) {
            showToast("FD interest payout recorded.", "success");
            loadFdData();
            loadDashboardData();
      loadRegisteredClients();
          } else {
            showToast(r ? r.message : "Error recording payout", "danger");
          }
        });
      });
    }

    function exportFdToExcel() {
      const table = document.querySelector("#view-fd .data-table");
      const wb = XLSX.utils.table_to_book(table, { sheet: "FIXED_DEPOSITS" });
      XLSX.writeFile(wb, `SAVINGS_FIXED_DEPOSITS.xlsx`);
      showToast("FD registry exported to Excel.", "success");
    }

    // =========================================================================
    // 9. REPORTS & ALL INTEREST REPORT
    // =========================================================================
    function loadReportSummary() {
      callServer("getReportSummaryData", [], (res) => {
        if (!res || (!res.success && !res.ok)) return;
        renderReportMatrix(res);
      });
      loadAllInterestTable();
    }

    let currentReportMatrixData = null;

    function renderReportMatrix(data) {
      currentReportMatrixData = data;
      const thead = document.getElementById("reportHead") || document.getElementById("reportMatrixHead");
      const tbody = document.getElementById("reportMatrixBody");
      if (!thead || !tbody) return;

      function formatCell(row, val) {
        if (val === null || val === undefined || val === "") return "-";
        const n = Number(val) || 0;
        if (!row.isCurrency) {
          return n.toLocaleString("en-IN");
        }
        return "₹" + n.toLocaleString("en-IN");
      }

      thead.innerHTML = `<tr>${(data.headers || []).map(h => `<th>${h}</th>`).join("")}</tr>`;
      tbody.innerHTML = (data.rows || []).map(r => `
        <tr>
          <td class="font-bold">${escapeHtml(r.metric)}</td>
          <td class="text-right font-mono font-bold">${formatCell(r, r.ytd)}</td>
          ${(r.values || []).map(v => `<td class="text-right font-mono">${formatCell(r, v)}</td>`).join("")}
        </tr>
      `).join("");
    }

    function exportReportCsv() {
      if (!currentReportMatrixData || !currentReportMatrixData.rows) {
        showToast("No report data available to export.", "warning");
        return;
      }
      const headers = currentReportMatrixData.headers || ["Metric", "YTD"];
      let csv = headers.map(h => `"${h}"`).join(",") + "\n";
      currentReportMatrixData.rows.forEach(r => {
        const row = [r.metric, r.ytd, ...(r.values || [])];
        csv += row.map(v => `"${v !== null && v !== undefined ? v : ''}"`).join(",") + "\n";
      });
      const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
      saveAs(blob, "EXECUTIVE_MONTHLY_SUMMARY.csv");
      showToast("Executive summary CSV exported.", "success");
    }

    function exportReportXlsx() {
      if (!currentReportMatrixData || !currentReportMatrixData.rows) {
        showToast("No report data available to export.", "warning");
        return;
      }
      const headers = currentReportMatrixData.headers || ["Metric", "YTD"];
      const rows = currentReportMatrixData.rows.map(r => {
        const obj = {};
        headers.forEach((h, idx) => {
          if (idx === 0) obj[h] = r.metric;
          else if (idx === 1) obj[h] = r.ytd;
          else obj[h] = (r.values && r.values[idx - 2] !== undefined) ? r.values[idx - 2] : "";
        });
        return obj;
      });
      const ws = XLSX.utils.json_to_sheet(rows);
      const wb = XLSX.utils.book_new();
      XLSX.utils.book_append_sheet(wb, ws, "Monthly Summary");
      XLSX.writeFile(wb, "EXECUTIVE_MONTHLY_SUMMARY.xlsx");
      showToast("Executive summary XLSX exported.", "success");
    }

    let allAccruedInterestAccounts = [];

    function mapDirectoryToInterestAccounts(arr) {
      return arr.map(a => {
        const bal = a.netBalance !== undefined ? a.netBalance : ((a.deposited || 0) - (a.returned || 0));
        const interest = a.interest !== undefined ? a.interest : (bal > 0 ? Math.round(bal * 0.006666 * 12) : 0);
        return {
          row: a.row,
          accNo: a.accNo,
          name: a.name,
          phone: a.phone,
          agent: a.agent,
          status: a.status || "LIVE",
          startDate: a.startDate,
          totalDeposited: a.deposited || 0,
          returnedAmount: a.returned || 0,
          netBalance: bal,
          accruedInterest: interest,
          totalPayout: bal + interest,
          deposited: a.deposited || 0,
          returned: a.returned || 0,
          interest: interest
        };
      });
    }

    function loadAccruedInterest() {
      // Immediately show data from already-loaded directory while server responds
      if ((!allAccruedInterestAccounts || allAccruedInterestAccounts.length === 0) &&
          typeof allAccountsDirectory !== "undefined" && allAccountsDirectory && allAccountsDirectory.length > 0) {
        allAccruedInterestAccounts = mapDirectoryToInterestAccounts(allAccountsDirectory);
        filterInterestTable();
      }
      callServer("getAccruedInterestData", [], (res) => {
        if (res && (res.success || res.ok) && res.accounts && res.accounts.length > 0) {
          allAccruedInterestAccounts = res.accounts;
        } else if (typeof allAccountsDirectory !== "undefined" && allAccountsDirectory && allAccountsDirectory.length > 0) {
          allAccruedInterestAccounts = mapDirectoryToInterestAccounts(allAccountsDirectory);
        }

        // Calculate dynamic summary figures
        let totalPrin = 0, totalInt = 0, totalPay = 0, eligCount = 0;
        allAccruedInterestAccounts.forEach(a => {
          const bal = Number(a.netBalance || a.deposited || 0);
          const intVal = Number(a.accruedInterest || a.interest || 0);
          if (bal > 0) {
            totalPrin += bal;
            totalInt += intVal;
            totalPay += (bal + intVal);
            if (intVal > 0) eligCount++;
          }
        });

        // Update KPIs
        const elActivePrincipal = document.getElementById("intKpiPrincipal");
        if (elActivePrincipal) elActivePrincipal.innerText = "₹" + (res && res.totalNetBalance ? res.totalNetBalance : totalPrin).toLocaleString("en-IN");

        const elTotalInterest = document.getElementById("intKpiInterest");
        if (elTotalInterest) elTotalInterest.innerText = "₹" + (res && res.totalInterest ? res.totalInterest : totalInt).toLocaleString("en-IN");

        const elTotalPayout = document.getElementById("intKpiPayout") || document.getElementById("intKpiPayable");
        if (elTotalPayout) elTotalPayout.innerText = "₹" + (res && res.totalPayout ? res.totalPayout : totalPay).toLocaleString("en-IN");

        const elAccountsCount = document.getElementById("intKpiAccounts");
        if (elAccountsCount) elAccountsCount.innerText = (res && res.eligibleAccounts ? res.eligibleAccounts : eligCount).toLocaleString("en-IN");

        filterInterestTable();
      });
    }

    function filterInterestTable() {
      const q = (document.getElementById("interestSearchInput") ? document.getElementById("interestSearchInput").value : "").toLowerCase().trim();
      const statusFilter = document.getElementById("interestStatusFilter") ? document.getElementById("interestStatusFilter").value : "ALL";
      const agentFilter = document.getElementById("interestAgentFilter") ? document.getElementById("interestAgentFilter").value : "ALL";

      const tbody = document.getElementById("allInterestTableBody");
      if (!tbody) return;

      if (!allAccruedInterestAccounts || allAccruedInterestAccounts.length === 0) {
        tbody.innerHTML = `<tr><td colspan="12" class="text-center p-4 color-muted"><i class="fas fa-spinner fa-spin mr-8"></i> Loading interest data...</td></tr>`;
        const countLabel = document.getElementById("interestRowCountLabel");
        if (countLabel) countLabel.innerText = "Loading...";
        loadAccruedInterest();
        return;
      }

      const filtered = allAccruedInterestAccounts.filter(a => {
        const matchesQ = !q || (a.name && a.name.toLowerCase().includes(q)) || (a.accNo && a.accNo.toLowerCase().includes(q)) || (a.phone && String(a.phone).includes(q));
        const matchesStatus = (statusFilter === "ALL") || (a.status === statusFilter);
        const matchesAgent = (agentFilter === "ALL") || (a.agent === agentFilter);
        return matchesQ && matchesStatus && matchesAgent;
      });

      const countLabel = document.getElementById("interestRowCountLabel");
      if (countLabel) countLabel.innerText = "Showing " + filtered.length + " of " + allAccruedInterestAccounts.length + " accounts";

      if (filtered.length === 0) {
        tbody.innerHTML = `<tr><td colspan="12" class="text-center p-4 color-muted">No accounts match the selected filters.</td></tr>`;
        return;
      }

      tbody.innerHTML = filtered.map(a => `
        <tr>
          <td class="font-mono font-bold color-brand">${escapeHtml(a.accNo)}</td>
          <td><strong>${escapeHtml(a.name)}</strong></td>
          <td class="font-mono">${escapeHtml(a.phone || '-')}</td>
          <td>${formatAgentBadge(a.agent)}</td>
          <td class="text-center"><span class="badge ${a.status === 'LIVE' ? 'badge-live' : (a.status === 'HOLD' ? 'badge-hold' : 'badge-closed')}">${escapeHtml(a.status)}</span></td>
          <td class="font-mono">${escapeHtml(a.startDate || '-')}</td>
          <td class="text-right font-mono">₹${(a.totalDeposited || a.deposited || 0).toLocaleString("en-IN")}</td>
          <td class="text-right font-mono color-danger">₹${(a.returnedAmount || a.returned || 0).toLocaleString("en-IN")}</td>
          <td class="text-right font-mono font-bold">₹${(a.netBalance || 0).toLocaleString("en-IN")}</td>
          <td class="text-right font-mono font-bold color-warning">₹${(a.accruedInterest || a.interest || 0).toLocaleString("en-IN")}</td>
          <td class="text-right font-mono font-800 color-success">₹${(a.totalPayout || 0).toLocaleString("en-IN")}</td>
          <td class="text-center"><button class="btn btn-secondary btn-sm" onclick="openPassbookModal('${escapeHtml(a.accNo)}')"><i class="fas fa-book-open"></i> Passbook</button></td>
        </tr>
      `).join("");
    }

    function loadAllInterestTable() {
      loadAccruedInterest();
    }

    function exportAllInterestCsv() {
      const accounts = (typeof allAccruedInterestAccounts !== "undefined" && allAccruedInterestAccounts && allAccruedInterestAccounts.length > 0)
        ? allAccruedInterestAccounts
        : null;

      if (accounts) {
        downloadInterestCsv(accounts);
      } else {
        callServer("getAllInterestReportData", [], (res) => {
          if (!res || (!res.success && !res.ok) || !res.accounts) {
            showToast("No interest data to export.", "warning");
            return;
          }
          downloadInterestCsv(res.accounts);
        });
      }
    }

    function downloadInterestCsv(accounts) {
      let csv = "Account No,Customer Name,Agent,Status,Total Deposited,Returned Payout,Net Balance,Accrued Interest (0.6666%/mo),Total Payout\n";
      accounts.forEach(a => {
        const dep = a.totalDeposited !== undefined ? a.totalDeposited : (a.deposited || 0);
        const ret = a.returnedAmount !== undefined ? a.returnedAmount : (a.returned || 0);
        const bal = a.netBalance !== undefined ? a.netBalance : (dep - ret);
        const intr = a.accruedInterest !== undefined ? a.accruedInterest : (a.interest || 0);
        const pay = a.totalPayout !== undefined ? a.totalPayout : (bal + intr);
        csv += `"${a.accNo}","${a.name}","${a.agent || 'PP'}","${a.status || 'LIVE'}",${dep},${ret},${bal},${intr},${pay}\n`;
      });
      const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `SAVINGS_ALL_INTEREST_AUDIT.csv`;
      a.click();
      showToast("All Interest Report downloaded as CSV.", "success");
    }

    function exportInterestPdf() {
      const accounts = (typeof allAccruedInterestAccounts !== "undefined" && allAccruedInterestAccounts && allAccruedInterestAccounts.length > 0)
        ? allAccruedInterestAccounts
        : null;

      if (accounts) {
        generateAccruedInterestPdf(accounts);
      } else {
        callServer("getAccruedInterestData", [], (res) => {
          if (res && res.accounts && res.accounts.length > 0) {
            allAccruedInterestAccounts = res.accounts;
            generateAccruedInterestPdf(res.accounts);
          } else {
            showToast("No accrued interest accounts found to export.", "warning");
          }
        });
      }
    }

    function generateAccruedInterestPdf(accounts) {
      if (!accounts || accounts.length === 0) return;
      const { jsPDF } = window.jspdf;
      const doc = new jsPDF("landscape");

      let totalBal = 0;
      let totalInt = 0;
      let totalPay = 0;

      const tableData = accounts.map(a => {
        const dep = Number(a.totalDeposited !== undefined ? a.totalDeposited : (a.deposited || 0));
        const ret = Number(a.returnedAmount !== undefined ? a.returnedAmount : (a.returned || 0));
        const bal = Number(a.netBalance !== undefined ? a.netBalance : (dep - ret));
        const intr = Number(a.accruedInterest !== undefined ? a.accruedInterest : (a.interest || 0));
        const pay = Number(a.totalPayout !== undefined ? a.totalPayout : (bal + intr));

        totalBal += bal;
        totalInt += intr;
        totalPay += pay;

        return [
          a.accNo || "-",
          a.name || "-",
          a.agent || "PP",
          a.status || "LIVE",
          formatPdfCurrency(dep),
          formatPdfCurrency(ret),
          formatPdfCurrency(bal),
          formatPdfCurrency(intr),
          formatPdfCurrency(pay)
        ];
      });

      // Header Banner
      doc.setFontSize(14);
      doc.setTextColor(15, 23, 42);
      doc.text("SAVINGS • ALL ACCOUNTS ACCRUED INTEREST REPORT", 14, 15);

      doc.setFontSize(8.5);
      doc.setTextColor(100, 116, 139);
      const dateStr = new Date().toLocaleDateString("en-GB", { day: "2-digit", month: "short", year: "numeric" });
      doc.text(`Generated: ${dateStr} | Total Accounts: ${accounts.length} | Simple Interest Rate: 0.6666%/mo (~8.0% p.a.)`, 14, 21);

      // KPI summary line in PDF
      doc.setFontSize(8.5);
      doc.setTextColor(15, 23, 42);
      doc.text(`Total Portfolio Principal: ${formatPdfCurrency(totalBal)}   |   Total Accrued Interest: ${formatPdfCurrency(totalInt)}   |   Total Settlement Payable: ${formatPdfCurrency(totalPay)}`, 14, 26);

      doc.autoTable({
        startY: 30,
        head: [["Acc No", "Customer Name", "Agent", "Status", "Total Deposited", "Returned Payout", "Net Balance", "Accrued Interest", "Total Payout"]],
        body: tableData,
        theme: "grid",
        styles: { fontSize: 7, cellPadding: 2, font: "helvetica" },
        headStyles: { fillColor: [15, 23, 42], textColor: [255, 255, 255], fontStyle: "bold", halign: "center" },
        columnStyles: {
          0: { halign: "center", fontStyle: "bold", cellWidth: 18 },
          1: { cellWidth: 55 },
          2: { halign: "center", cellWidth: 14 },
          3: { halign: "center", cellWidth: 18 },
          4: { halign: "right" },
          5: { halign: "right" },
          6: { halign: "right", fontStyle: "bold" },
          7: { halign: "right", textColor: [217, 119, 6] },
          8: { halign: "right", fontStyle: "bold", textColor: [22, 163, 74] }
        },
        alternateRowStyles: { fillColor: [248, 250, 252] },
        didDrawPage: function(data) {
          const pageCount = doc.internal.getNumberOfPages();
          doc.setFontSize(7.5);
          doc.setTextColor(148, 163, 184);
          doc.text(`Page ${data.pageNumber} of ${pageCount}`, doc.internal.pageSize.width - 25, doc.internal.pageSize.height - 8);
          doc.text("SAVINGS Financial Management System • Confidential", 14, doc.internal.pageSize.height - 8);
        }
      });

      doc.save(`SAVINGS_ACCRUED_INTEREST_REPORT_${new Date().toISOString().slice(0, 10)}.pdf`);
      showToast("Accrued Interest PDF downloaded successfully.", "success");
    }

    // =========================================================================
    // 10. AUDIT TRAIL, AUTO-SCHEMA & BACKUP
    // =========================================================================
    function loadAuditLogs() {
      const act = document.getElementById("auditActionFilter")?.value || "ALL";
      const q = document.getElementById("auditSearchInput")?.value || "";
      callServer("getAuditLogs", [150, act, q], (res) => {
        if (!res || (!res.success && !res.ok)) return;
        const tbody = document.getElementById("auditTableBody");
        if (!tbody) return;

        const totalEl = document.getElementById("kpiAuditTotal");
        if (totalEl) totalEl.innerText = (res.logs || []).length.toString();
        const delEl = document.getElementById("kpiAuditDeletions");
        if (delEl) {
          const dels = (res.logs || []).filter(l => (l.action || "").includes("DELETE") || (l.details || "").toLowerCase().includes("delete")).length;
          delEl.innerText = dels.toString();
        }

        if (!res.logs || res.logs.length === 0) {
          tbody.innerHTML = `<tr><td colspan="10" class="text-center p-3 color-muted">No audit log records found.</td></tr>`;
          return;
        }

        tbody.innerHTML = res.logs.map(l => `
          <tr>
            <td class="font-mono font-bold color-brand">${escapeHtml(l.logId)}</td>
            <td class="font-xs font-mono">${escapeHtml(l.timestamp)}</td>
            <td><span class="badge ${l.action.includes('DELETE') ? 'badge-closed' : (l.action.includes('DEPOSIT') ? 'badge-live' : 'badge-hold')}">${escapeHtml(l.action)}</span></td>
            <td class="font-mono font-bold">${escapeHtml(l.accountRef)}</td>
            <td><strong>${escapeHtml(l.entity)}</strong></td>
            <td class="font-xs">${escapeHtml(l.dateAffected)}</td>
            <td class="font-mono font-xs">${escapeHtml(l.oldVal)}</td>
            <td class="font-mono font-xs font-bold">${escapeHtml(l.newVal)}</td>
            <td class="font-xs color-muted">${escapeHtml(l.operator)}</td>
            <td class="font-xs">${escapeHtml(l.details)}</td>
          </tr>
        `).join("");
      });
    }

    function triggerAutoSchemaCheck() {
      if (!requirePin(() => executeAutoSchemaCheck())) return;
      executeAutoSchemaCheck();
    }

    function executeAutoSchemaCheck() {
      showToast("Verifying and repairing Google Sheet schema...", "info");
      callServer("ensureDatabaseSchema", [], (res) => {
        if (res && (res.success || res.ok)) {
          Swal.fire({
            title: "Database Schema Verified!",
            text: res.message,
            icon: "success"
          });
          loadDashboardData();
      loadRegisteredClients();
        } else {
          showToast(res ? res.message : "Error verifying schema", "danger");
        }
      });
    }

    function downloadFullBackupJson() {
      callServer("getFullBackupData", [], (res) => {
        if (!res || (!res.success && !res.ok) || !res.backup) return;
        const json = JSON.stringify(res.backup, null, 2);
        const blob = new Blob([json], { type: "application/json" });
        const url = URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = url;
        a.download = `SAVINGS_DATABASE_BACKUP_${new Date().toISOString().split("T")[0]}.json`;
        a.click();
        showToast("Full database backup downloaded.", "success");
      });
    }

    function exportAuditToExcel() {
      const table = document.querySelector("#view-audit .data-table");
      const wb = XLSX.utils.table_to_book(table, { sheet: "AUDIT_LOGS" });
      XLSX.writeFile(wb, `SAVINGS_AUDIT_TRAIL.xlsx`);
      showToast("Audit trail exported to Excel.", "success");
    }

    // =========================================================================
    // 11. BATCH WRITE & STALE ACCOUNTS MODAL LOGIC
    // =========================================================================
    function openBatchCollectionModal() {
      if (!requirePin(() => executeOpenBatchModal())) return;
      executeOpenBatchModal();
    }

    function executeOpenBatchModal() {
      openModal("modalBatchCollection");
      renderBatchDateRows();
      populateBatchAccountDropdown();
    }

    function switchBatchTab(tab) {
      document.getElementById("btnTabBatchDate").className = tab === 'date' ? 'btn btn-sm btn-primary' : 'btn btn-sm btn-secondary';
      document.getElementById("btnTabBatchAccount").className = tab === 'account' ? 'btn btn-sm btn-primary' : 'btn btn-sm btn-secondary';
      const secDate = document.getElementById("batchTabDateSection");
      const secAcc = document.getElementById("batchTabAccountSection");
      if (secDate) {
        secDate.classList.remove("d-none");
        secDate.style.display = tab === 'date' ? 'block' : 'none';
      }
      if (secAcc) {
        secAcc.classList.remove("d-none");
        secAcc.style.display = tab === 'account' ? 'block' : 'none';
      }
    }

    function renderBatchDateRows() {
      const tbody = document.getElementById("batchDateTableBody");
      if (!tbody) return;

      const q = (document.getElementById("batchDateSearch")?.value || "").trim().toUpperCase();
      const liveClients = allAccountsDirectory.filter(c => {
        const st = (c.status || "").toUpperCase();
        if (!st.includes("LIVE") && st !== "ACTIVE") return false;
        if (q) {
          return (c.name || "").toUpperCase().includes(q) || (c.accNo || "").toUpperCase().includes(q) || (c.agent || "").toUpperCase().includes(q);
        }
        return true;
      });

      document.getElementById("batchDateCountLabel").innerText = `${liveClients.length} active accounts`;

      tbody.innerHTML = liveClients.map(c => `
        <tr>
          <td class="font-mono font-bold color-brand">${escapeHtml(c.accNo)}</td>
          <td><strong>${escapeHtml(c.name)}</strong></td>
          <td class="text-center">${formatAgentBadge(c.agent)}</td>
          <td class="text-right font-mono font-xs">₹${c.dailyTarget || 100}</td>
          <td class="text-right">
            <input type="number" step="any" class="form-control font-mono font-bold text-right p-compact batch-date-input" data-row="${c.row}" placeholder="0" oninput="recalcBatchDateSum()">
          </td>
        </tr>
      `).join("");

      recalcBatchDateSum();
    }

    function filterBatchDateRows(val) {
      renderBatchDateRows();
    }

    function recalcBatchDateSum() {
      let sum = 0;
      document.querySelectorAll(".batch-date-input").forEach(inp => {
        const val = parseFloat(inp.value) || 0;
        sum += val;
      });
      document.getElementById("batchDateSumLabel").innerText = `Batch Total: ₹${sum.toLocaleString("en-IN")}`;
    }

    function populateBatchAccountDropdown() {
      const sel = document.getElementById("batchAccountSelect");
      if (!sel) return;
      sel.innerHTML = `<option value="">Choose client...</option>` + allAccountsDirectory.map(c => 
        `<option value="${c.row}">${escapeHtml(c.name)} (${escapeHtml(c.accNo)}) - Bal: ₹${(c.netBalance || 0).toLocaleString("en-IN")}</option>`
      ).join("");
    }

    function addBatchAccountRow() {
      const tbody = document.getElementById("batchAccountTableBody");
      if (!tbody) return;
      const tr = document.createElement("tr");
      tr.innerHTML = `
        <td><input type="date" class="form-control p-compact batch-acc-date" value="${new Date().toISOString().split('T')[0]}"></td>
        <td>
          <select class="form-control p-compact batch-acc-type" title="Transaction Type" aria-label="Transaction Type">
            <option value="DEPOSIT">Deposit (+)</option>
            <option value="RETURN">Return (-)</option>
          </select>
        </td>
        <td><input type="number" step="any" class="form-control p-compact font-mono font-bold batch-acc-amt" placeholder="Amount"></td>
        <td class="text-center"><button class="btn btn-secondary btn-sm color-danger" onclick="this.closest('tr').remove()">&times;</button></td>
      `;
      tbody.appendChild(tr);
    }

    function submitActiveBatchEntries() {
      const isDateTab = (document.getElementById("batchTabDateSection").style.display !== "none");
      if (isDateTab) {
        const dt = document.getElementById("batchDateInput").value;
        const entries = [];
        document.querySelectorAll(".batch-date-input").forEach(inp => {
          const val = parseFloat(inp.value);
          const r = parseInt(inp.getAttribute("data-row"), 10);
          if (!isNaN(val) && val > 0 && r >= 3) {
            entries.push({ row: r, amount: val });
          }
        });

        if (entries.length === 0) {
          showToast("No collection amounts entered in batch.", "danger");
          return;
        }

        callServer("submitBulkDateEntries", [{ date: dt, entries: entries }], res => {
          if (res && (res.success || res.ok)) {
            showToast(res.message, "success");
            closeModal("modalBatchCollection");
            loadClientDirectory();
            loadDashboardData();
      loadRegisteredClients();
          } else {
            showToast(res ? res.message : "Error saving batch.", "danger");
          }
        });
      } else {
        const row = parseInt(document.getElementById("batchAccountSelect").value, 10);
        if (!row) {
          showToast("Please select an account for batch entries.", "danger");
          return;
        }

        const entries = [];
        document.querySelectorAll("#batchAccountTableBody tr").forEach(tr => {
          const dt = tr.querySelector(".batch-acc-date")?.value;
          const typ = tr.querySelector(".batch-acc-type")?.value || "DEPOSIT";
          const amt = parseFloat(tr.querySelector(".batch-acc-amt")?.value) || 0;
          if (dt && amt > 0) {
            entries.push({ date: dt, type: typ, amount: amt });
          }
        });

        if (entries.length === 0) {
          showToast("No entries added in account batch repeater.", "danger");
          return;
        }

        callServer("submitBulkAccountEntries", [{ row: row, entries: entries }], res => {
          if (res && (res.success || res.ok)) {
            showToast(res.message, "success");
            closeModal("modalBatchCollection");
            selectAccountForLedgerByRow(row);
            loadDashboardData();
      loadRegisteredClients();
          } else {
            showToast(res ? res.message : "Error saving batch.", "danger");
          }
        });
      }
    }

    function openStaleAccountsModal() {
      openModal("modalStaleAccounts");
      runStaleAccountsScan();
    }

    function runStaleAccountsScan() {
      const thresh = document.getElementById("staleThresholdSelect")?.value || 30;
      callServer("getStaleAccounts", [thresh], res => {
        if (!res || (!res.success && !res.ok)) return;
        const tbody = document.getElementById("staleTableBody") || document.getElementById("staleAccountsTableBody");
        if (!tbody) return;

        if (!res.accounts || res.accounts.length === 0) {
          tbody.innerHTML = `<tr><td colspan="7" class="text-center p-3 color-muted">No stale accounts found for ${thresh} days.</td></tr>`;
          return;
        }

        tbody.innerHTML = res.accounts.map(a => `
          <tr>
            <td class="text-center"><input type="checkbox" class="chk-stale" value="${a.row}"></td>
            <td class="font-mono font-bold color-brand">${escapeHtml(a.accNo)}</td>
            <td><strong>${escapeHtml(a.name)}</strong></td>
            <td>${formatAgentBadge(a.agent)}</td>
            <td class="text-right font-mono font-bold">₹${(a.netBalance || 0).toLocaleString("en-IN")}</td>
            <td>${escapeHtml(a.lastDepositDate)}</td>
            <td class="text-center font-bold color-danger">${a.daysInactive}d</td>
          </tr>
        `).join("");
      });
    }

    function toggleSelectAllStale(checked) {
      document.querySelectorAll(".chk-stale").forEach(chk => chk.checked = checked);
    }

    function bulkMarkStaleAccounts(status) {
      const selected = [];
      document.querySelectorAll(".chk-stale:checked").forEach(chk => selected.push(parseInt(chk.value, 10)));
      if (selected.length === 0) {
        showToast("No accounts selected.", "danger");
        return;
      }

      if (!requirePin(() => executeBulkMarkStale(selected, status))) return;
      executeBulkMarkStale(selected, status);
    }

    function executeBulkMarkStale(rows, status) {
      callServer("bulkUpdateAccountStatus", [{ rows: rows, newStatus: status }], res => {
        if (res && (res.success || res.ok)) {
          showToast(res.message, "success");
          runStaleAccountsScan();
          loadClientDirectory();
        } else {
          showToast(res ? res.message : "Error updating accounts", "danger");
        }
      });
    }

    // =========================================================================
    // 12. NEW CLIENT & SETTLEMENT MODALS
    // =========================================================================
    function openNewClientModal() {
      if (!requirePin(() => openModal("modalNewClient"))) return;
      openModal("modalNewClient");
    }

    function submitNewClient(e) {
      e.preventDefault();
      const payload = {
        name: document.getElementById("newClientName").value,
        phone: document.getElementById("newClientPhone").value,
        agent: document.getElementById("newClientAgent").value,
        status: document.getElementById("newClientStatus").value,
        startDate: document.getElementById("newClientStart").value,
        dailyTarget: parseFloat(document.getElementById("newClientTarget").value) || 100
      };

      callServer("addNewClient", [payload], res => {
        if (res && (res.success || res.ok)) {
          showToast(res.message, "success");
          closeModal("modalNewClient");
          document.getElementById("formNewClient").reset();
          loadClientDirectory();
          loadDashboardData();
      loadRegisteredClients();
        } else {
          showToast(res ? res.message : "Error creating client", "danger");
        }
      });
    }

    function openSettleAccountModal() {
      if (!activeLedgerAccount || !activeLedgerAccount.client) return;
      const client = activeLedgerAccount.client;

      document.getElementById("settleAccNo").innerText = client.accNo;
      document.getElementById("settleCustName").innerText = client.name;
      document.getElementById("settleNetBal").innerText = "₹" + (client.netBalance || 0).toLocaleString("en-IN");
      document.getElementById("settleAccruedInt").innerText = "₹" + (client.interest || 0).toLocaleString("en-IN");
      document.getElementById("settleAmount").value = client.netSettlement || 0;

      if (!requirePin(() => openModal("modalSettle"))) return;
      openModal("modalSettle");
    }

    function submitAccountSettlement(e) {
      e.preventDefault();
      if (!activeLedgerAccount || !activeLedgerAccount.client) return;
      const row = activeLedgerAccount.client.row;
      const amt = parseFloat(document.getElementById("settleAmount").value) || 0;
      const dt = document.getElementById("settleDate").value;

      callServer("settleAndCloseAccount", [{ rowNum: row, settlementAmount: amt, settleDate: dt }], res => {
        if (res && (res.success || res.ok)) {
          confetti({ particleCount: 100, spread: 70, origin: { y: 0.6 } });
          showToast(res.message, "success");
          closeModal("modalSettle");
          selectAccountForLedgerByRow(row);
          loadDashboardData();
      loadRegisteredClients();
          loadClientDirectory();
        } else {
          showToast(res ? res.message : "Error settling account", "danger");
        }
      });
    }

    function openApiDocsModal() {
      openModal("modalApiDocs");
    }

    function handleOmniSearch(q) {
      const dropdown = document.getElementById("omniSearchResults");
      const val = (q || "").trim();

      if (!val) {
        if (dropdown) {
          dropdown.innerHTML = "";
          dropdown.classList.remove("open");
        }
        return;
      }

      const query = val.toUpperCase();

      // Also filter active table in background if currently on directory or grid
      if (currentView === "accounts" && document.getElementById("dirSearchInput")) {
        document.getElementById("dirSearchInput").value = q;
        onDirectoryFilterChange();
      } else if (currentView === "daily" && document.getElementById("gridSearchInput")) {
        document.getElementById("gridSearchInput").value = q;
        applyGridFilters();
      }

      if (!dropdown) return;

      // Search accounts in allAccountsDirectory (or allAccruedInterestAccounts)
      const accountList = (typeof allAccountsDirectory !== "undefined" && allAccountsDirectory.length > 0) 
        ? allAccountsDirectory 
        : (typeof allAccruedInterestAccounts !== "undefined" ? allAccruedInterestAccounts : []);

      const clientList = (typeof allMasterClients !== "undefined") ? allMasterClients : [];
      let matchingAccounts = [];
      let matchingClients = [];

      // 1. Fuse.js Fuzzy Typo-Tolerant Matcher
      if (typeof Fuse !== "undefined" && accountList.length > 0) {
        try {
          const fuseAcc = new Fuse(accountList, {
            keys: [
              { name: "accNo", weight: 0.4 },
              { name: "name", weight: 0.35 },
              { name: "phone", weight: 0.15 },
              { name: "agent", weight: 0.1 }
            ],
            threshold: 0.35,
            ignoreLocation: true
          });
          matchingAccounts = fuseAcc.search(val).slice(0, 8).map(res => res.item);

          if (clientList.length > 0) {
            const fuseCli = new Fuse(clientList, {
              keys: [
                { name: "clientId", weight: 0.4 },
                { name: "name", weight: 0.35 },
                { name: "phone", weight: 0.15 },
                { name: "notes", weight: 0.1 }
              ],
              threshold: 0.35,
              ignoreLocation: true
            });
            matchingClients = fuseCli.search(val).slice(0, 5).map(res => res.item);
          }
        } catch (e) {
          console.warn("[Fuse Error]", e);
        }
      }

      // 2. Substring Fallback if Fuse returned no matches or is not loaded
      if (matchingAccounts.length === 0) {
        matchingAccounts = accountList.filter(a => {
          const acc = (a.accNo || "").toUpperCase();
          const name = (a.name || "").toUpperCase();
          const phone = (a.phone || "");
          const agent = (a.agent || "").toUpperCase();
          return acc.includes(query) || name.includes(query) || phone.includes(query) || agent === query;
        }).slice(0, 8);
      }

      if (matchingClients.length === 0) {
        matchingClients = clientList.filter(c => {
          const id = (c.clientId || "").toUpperCase();
          const name = (c.name || "").toUpperCase();
          const phone = (c.phone || "");
          const notes = (c.notes || "").toUpperCase();
          return id.includes(query) || name.includes(query) || phone.includes(query) || notes.includes(query);
        }).slice(0, 5);
      }

      if (matchingAccounts.length === 0 && matchingClients.length === 0) {
        dropdown.innerHTML = `<div class="p-3 text-center color-muted font-xs">No matching accounts or clients found for "<strong>${escapeHtml(val)}</strong>"</div>`;
        dropdown.classList.add("open");
        return;
      }

      let html = "";

      if (matchingAccounts.length > 0) {
        html += `<div class="omni-group-header"><span><i class="fas fa-wallet color-brand"></i> Accounts</span><span>${matchingAccounts.length} match</span></div>`;
        html += matchingAccounts.map(a => {
          // Check if this client has sibling accounts
          const siblings = accountList.filter(x => (x.name || "").toUpperCase() === (a.name || "").toUpperCase() && x.accNo !== a.accNo);
          const multiBadge = siblings.length > 0 
            ? `<span class="badge badge-subtle font-xs" title="Client has ${siblings.length + 1} total accounts">${siblings.length + 1} accts</span>` 
            : "";

          return `
            <div class="omni-dropdown-item" onclick="selectOmniAccount('${escapeHtml(a.accNo)}')">
              <div class="omni-item-main">
                <div class="omni-item-title">
                  <span class="font-mono color-brand font-bold">${escapeHtml(a.accNo)}</span>
                  <span>${escapeHtml(a.name)}</span>
                  ${multiBadge}
                </div>
                <div class="omni-item-sub">
                  <span>Agent: <strong>${escapeHtml(a.agent || 'PP')}</strong></span>
                  ${a.phone ? `<span>• Tel: ${escapeHtml(a.phone)}</span>` : ''}
                  <span class="badge ${a.status === 'ACTIVE' || a.status === 'LIVE' ? 'badge-live' : 'badge-closed'} font-xs">${escapeHtml(a.status || 'LIVE')}</span>
                </div>
              </div>
              <div class="omni-item-right">
                <div class="omni-item-bal">₹${(a.netBalance || 0).toLocaleString("en-IN")}</div>
                <span class="color-brand font-xs">View Passbook &rarr;</span>
              </div>
            </div>
          `;
        }).join("");
      }

      if (matchingClients.length > 0) {
        html += `<div class="omni-group-header"><span><i class="fas fa-user-friends color-brand"></i> Clients</span><span>${matchingClients.length} match</span></div>`;
        html += matchingClients.map(c => `
          <div class="omni-dropdown-item" onclick="selectOmniClient('${escapeHtml(c.clientId)}', '${escapeHtml(c.name)}')">
            <div class="omni-item-main">
              <div class="omni-item-title">
                <span class="font-mono color-brand font-bold">${escapeHtml(c.clientId)}</span>
                <span>${escapeHtml(c.name)}</span>
                <span class="badge badge-subtle font-xs">${c.totalAccounts || 1} acct</span>
              </div>
              <div class="omni-item-sub">
                <span>Agent: <strong>${escapeHtml(c.agent || 'PP')}</strong></span>
                ${c.notes ? `<span class="color-brand font-mono">${escapeHtml(c.notes.replace('Accounts: ', ''))}</span>` : ''}
              </div>
            </div>
            <div class="omni-item-right">
              <div class="omni-item-bal">₹${(c.totalBalance || 0).toLocaleString("en-IN")}</div>
              <span class="color-brand font-xs">Client Page &rarr;</span>
            </div>
          </div>
        `).join("");
      }

      dropdown.innerHTML = html;
      dropdown.classList.add("open");
    }

    function selectOmniAccount(accNo) {
      const dropdown = document.getElementById("omniSearchResults");
      if (dropdown) dropdown.classList.remove("open");
      const omni = document.getElementById("globalOmniSearch");
      if (omni) omni.value = "";
      openPassbookModal(accNo);
    }

    function selectOmniClient(clientId, clientName) {
      const dropdown = document.getElementById("omniSearchResults");
      if (dropdown) dropdown.classList.remove("open");
      const omni = document.getElementById("globalOmniSearch");
      if (omni) omni.value = "";
      switchView("clients");
      const searchInput = document.getElementById("masterClientSearch");
      if (searchInput) {
        searchInput.value = clientName || clientId;
        filterMasterClientsTable();
      }
    }

    function applyGridFilters() {
      if (!gridCache) return;
      const q = (document.getElementById("gridSearchInput")?.value || "").trim().toUpperCase();
      const ag = document.getElementById("gridAgentSelect")?.value || "ALL";

      const filteredRows = (gridCache.rows || []).filter(r => {
        if (ag !== "ALL" && (r.agent || "").toUpperCase() !== ag) return false;
        if (q) {
          return (r.name || "").toUpperCase().includes(q) || (r.accNo || "").toUpperCase().includes(q);
        }
        return true;
      });

      renderMatrixTable({
        currentMonth: gridCache.currentMonth,
        columns: gridCache.columns,
        rows: filteredRows
      });
    }

    // =========================================================================
    // 13. LOCAL PREVIEW & MOCK DATA HANDLER
    // =========================================================================
    const MOCK_CLIENTS_DATA = [{"clientId": "CL-0001", "name": "AAGNNYA JAISWAL", "phone": "9833320541", "agent": "PP", "status": "ACTIVE", "totalAccounts": 2, "totalBalance": 43900.0, "registeredDate": "01/09/2025", "notes": "Accounts: SA-1, SA-3"}, {"clientId": "CL-0002", "name": "AALIYA M.S. KHAN", "phone": "9920949096", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 58200.0, "registeredDate": "03/09/2025", "notes": "Accounts: SA-5"}, {"clientId": "CL-0003", "name": "AARADHYA TRIPATHI", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 15400.0, "registeredDate": "01/09/2026", "notes": "Accounts: SA-8"}, {"clientId": "CL-0004", "name": "AARUSH MISHRA", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 40000.0, "registeredDate": "01/05/2026", "notes": "Accounts: SA-11"}, {"clientId": "CL-0005", "name": "AASMA BEGAM SHAH", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 3000.0, "registeredDate": "01/06/2026", "notes": "Accounts: SA-16"}, {"clientId": "CL-0006", "name": "ABBU JAFAR", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 1000.0, "registeredDate": "01/06/2026", "notes": "Accounts: SA-19"}, {"clientId": "CL-0007", "name": "ABDUL GANI", "phone": "9867831240", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 44500.0, "registeredDate": "30/07/2025", "notes": "Accounts: SA-6"}, {"clientId": "CL-0008", "name": "ABDUL NAEEM", "phone": "8879824785", "agent": "PP", "status": "ACTIVE", "totalAccounts": 2, "totalBalance": 76800.0, "registeredDate": "05/06/2024", "notes": "Accounts: SA-2, SA-23"}, {"clientId": "CL-0009", "name": "ABDUL SHAH", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 72900.0, "registeredDate": "23/05/2024", "notes": "Accounts: SA-7"}, {"clientId": "CL-0010", "name": "ABDUL SHAH (GANI)", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 34400.0, "registeredDate": "01/06/2025", "notes": "Accounts: SA-13"}, {"clientId": "CL-0011", "name": "ABDULLA SHAIKH", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 0.0, "registeredDate": "02/06/2026", "notes": "Accounts: SA-10"}, {"clientId": "CL-0012", "name": "ABHAY SHUKLA", "phone": "9702615914", "agent": "PP", "status": "ACTIVE", "totalAccounts": 4, "totalBalance": 723000.0, "registeredDate": "03/03/2025", "notes": "Accounts: SA-14, SA-18, SA-27, SA-244"}, {"clientId": "CL-0013", "name": "AFRIN .Y. PRINTER", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 4100.0, "registeredDate": "26/07/2026", "notes": "Accounts: SA-29"}, {"clientId": "CL-0014", "name": "AJAM BHAI", "phone": "8070939343", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 36400.0, "registeredDate": "20/10/2025", "notes": "Accounts: SA-34"}, {"clientId": "CL-0015", "name": "AJAY GOAD", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 350.0, "registeredDate": "03/06/2026", "notes": "Accounts: SA-36"}, {"clientId": "CL-0016", "name": "AJAY LOTTERY", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 12600.0, "registeredDate": "22/05/2024", "notes": "Accounts: SA-15"}, {"clientId": "CL-0017", "name": "AJEET PANDEY", "phone": "8850802254", "agent": "PP", "status": "ACTIVE", "totalAccounts": 2, "totalBalance": 38100.0, "registeredDate": "01/05/2025", "notes": "Accounts: SA-21, SA-394"}, {"clientId": "CL-0018", "name": "AKASH KADAM", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 26300.0, "registeredDate": "01/11/2025", "notes": "Accounts: SA-39"}, {"clientId": "CL-0019", "name": "AKASH MORE", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 183000.0, "registeredDate": "11/07/2025", "notes": "Accounts: SA-25"}, {"clientId": "CL-0020", "name": "AKASH TIWARI", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 12400.0, "registeredDate": "05/03/2024", "notes": "Accounts: SA-270"}, {"clientId": "CL-0021", "name": "AKBAR SHAIKH", "phone": "9146628427", "agent": "PP", "status": "ACTIVE", "totalAccounts": 2, "totalBalance": 426000.0, "registeredDate": "18/07/2024", "notes": "Accounts: SA-22, SA-42"}, {"clientId": "CL-0022", "name": "AKHTAR KURLA", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 2500.0, "registeredDate": "01/01/2025", "notes": "Accounts: SA-26"}, {"clientId": "CL-0023", "name": "AKRAM ELETRICITY", "phone": "9892550437", "agent": "PP", "status": "ACTIVE", "totalAccounts": 4, "totalBalance": 101400.0, "registeredDate": "03/03/2025", "notes": "Accounts: SA-31, SA-32, SA-45, SA-207"}, {"clientId": "CL-0024", "name": "AKSHAY BALLAL", "phone": "8097849928", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 2800.0, "registeredDate": "04/01/2026", "notes": "Accounts: SA-38"}, {"clientId": "CL-0025", "name": "ALAUDEEN J.J", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 14000.0, "registeredDate": "01/04/2026", "notes": "Accounts: SA-576"}, {"clientId": "CL-0026", "name": "ALFAJ KHAN (POP)", "phone": "9004288602", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 392500.0, "registeredDate": "27/09/2025", "notes": "Accounts: SA-51"}, {"clientId": "CL-0027", "name": "ALI RAHBAR", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 2500.0, "registeredDate": "01/01/2025", "notes": "Accounts: SA-33"}, {"clientId": "CL-0028", "name": "ALIYA  KHAN", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 69700.0, "registeredDate": "01/04/2026", "notes": "Accounts: SA-49"}, {"clientId": "CL-0029", "name": "ALTAMAS   KHAN", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 0.0, "registeredDate": "NOT STARTE", "notes": "Accounts: SA-43"}, {"clientId": "CL-0030", "name": "ALTAMAS KHAN", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 166300.0, "registeredDate": "01/03/2026", "notes": "Accounts: SA-52"}, {"clientId": "CL-0031", "name": "ALTAMASH", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 76100.0, "registeredDate": "04/03/2024", "notes": "Accounts: SA-44"}, {"clientId": "CL-0032", "name": "ALTAMASH CAKE SHOP", "phone": "9619948720", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 11800.0, "registeredDate": "01/07/2025", "notes": "Accounts: SA-56"}, {"clientId": "CL-0033", "name": "ALTAMASH KHAN T-ONE PARK", "phone": "8779912220", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 127200.0, "registeredDate": "01/08/2025", "notes": "Accounts: SA-60"}, {"clientId": "CL-0034", "name": "AMIT DUBEY", "phone": "9987031636", "agent": "PP", "status": "ACTIVE", "totalAccounts": 2, "totalBalance": 134400.0, "registeredDate": "15/01/2025", "notes": "Accounts: SA-57, SA-58"}, {"clientId": "CL-0035", "name": "AMIT SHUKLA", "phone": "9594780447", "agent": "PP", "status": "ACTIVE", "totalAccounts": 3, "totalBalance": 140400.0, "registeredDate": "13/08/2024", "notes": "Accounts: SA-48, SA-61, SA-62"}, {"clientId": "CL-0036", "name": "AMIT SONI", "phone": "9820256765", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 42700.0, "registeredDate": "16/09/2025", "notes": "Accounts: SA-71"}, {"clientId": "CL-0037", "name": "AMOL GUPTA", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 3000.0, "registeredDate": "26/02/2024", "notes": "Accounts: SA-203"}, {"clientId": "CL-0038", "name": "ANAM MA RESHAMA", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 0.0, "registeredDate": "NOT STARTE", "notes": "Accounts: SA-66"}, {"clientId": "CL-0039", "name": "ANAND CHAURASIYA", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 0.0, "registeredDate": "NOT STARTE", "notes": "Accounts: SA-69"}, {"clientId": "CL-0040", "name": "ANIL GOPAL", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 0.0, "registeredDate": "NOT STARTE", "notes": "Accounts: SA-65"}, {"clientId": "CL-0041", "name": "ANIL JAISWAL", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 96000.0, "registeredDate": "01/02/2024", "notes": "Accounts: SA-68"}, {"clientId": "CL-0042", "name": "ANIL PASWAN", "phone": "9773612807", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 41100.0, "registeredDate": "01/10/2025", "notes": "Accounts: SA-73"}, {"clientId": "CL-0043", "name": "ANIRUDH", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 5500.0, "registeredDate": "31/10/2026", "notes": "Accounts: SA-76"}, {"clientId": "CL-0044", "name": "ANJALI PANDEY", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 27800.0, "registeredDate": "03/07/2026", "notes": "Accounts: SA-77"}, {"clientId": "CL-0045", "name": "ANJANNA LONDE", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 0.0, "registeredDate": "NOT STARTE", "notes": "Accounts: SA-80"}, {"clientId": "CL-0046", "name": "ANNA N", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 3000.0, "registeredDate": "01/04/2024", "notes": "Accounts: SA-304"}, {"clientId": "CL-0047", "name": "ANNA S", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": -72975.0, "registeredDate": "23/01/2024", "notes": "Accounts: SA-4"}, {"clientId": "CL-0048", "name": "ANNA S 2", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 9800.0, "registeredDate": "01/04/2024", "notes": "Accounts: SA-309"}, {"clientId": "CL-0049", "name": "ANNAY SHUKLA", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 22900.0, "registeredDate": "07/03/2026", "notes": "Accounts: SA-84"}, {"clientId": "CL-0050", "name": "ANUJ YADAV", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 2, "totalBalance": 143600.0, "registeredDate": "13/05/2024", "notes": "Accounts: SA-40, SA-87"}, {"clientId": "CL-0051", "name": "ANURAG KESARWANI", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 3, "totalBalance": 151000.0, "registeredDate": "22/05/2024", "notes": "Accounts: SA-46, SA-74, SA-82"}, {"clientId": "CL-0052", "name": "ANWAR KHAN", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 32400.0, "registeredDate": "01/08/2026", "notes": "Accounts: SA-91"}, {"clientId": "CL-0053", "name": "ARIF AC", "phone": "7900112123", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 200.0, "registeredDate": "18/02/2024", "notes": "Accounts: SA-178"}, {"clientId": "CL-0054", "name": "ARSHAD MANIYAR", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 18600.0, "registeredDate": "15/04/2025", "notes": "Accounts: SA-53"}, {"clientId": "CL-0055", "name": "ARSHAD SHAIKH", "phone": "9892025521", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 79400.0, "registeredDate": "18/09/2025", "notes": "Accounts: SA-104"}, {"clientId": "CL-0056", "name": "ARTI MATZ", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 13900.0, "registeredDate": "07/07/2026", "notes": "Accounts: SA-99"}, {"clientId": "CL-0057", "name": "ARUN PRIME", "phone": "8080008030", "agent": "PP", "status": "ACTIVE", "totalAccounts": 3, "totalBalance": 460000.0, "registeredDate": "09/05/2024", "notes": "Accounts: SA-54, SA-89, SA-102"}, {"clientId": "CL-0058", "name": "ARUN TIWARI", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 2, "totalBalance": 2900.0, "registeredDate": "14/07/2024", "notes": "Accounts: SA-72, SA-124"}, {"clientId": "CL-0059", "name": "ARVIND BHANUSHALI", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 40800.0, "registeredDate": "11/07/2024", "notes": "Accounts: SA-75"}, {"clientId": "CL-0060", "name": "ASGAR ALI SHAIKH", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 0.0, "registeredDate": "01/06/2026", "notes": "Accounts: SA-107"}, {"clientId": "CL-0061", "name": "ASHA DEVI", "phone": "8238377346", "agent": "PP", "status": "ACTIVE", "totalAccounts": 3, "totalBalance": 469500.0, "registeredDate": "01/02/2025", "notes": "Accounts: SA-83, SA-96, SA-112"}, {"clientId": "CL-0062", "name": "ASHISH CHAURASIYA", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 2, "totalBalance": 0.0, "registeredDate": "NOT STARTE", "notes": "Accounts: SA-117, SA-215"}, {"clientId": "CL-0063", "name": "ASHISH PAN", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 1200.0, "registeredDate": "24/04/2024", "notes": "Accounts: SA-337"}, {"clientId": "CL-0064", "name": "ASHOK CHAVAN", "phone": "8655471302", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 2100.0, "registeredDate": "01/12/2025", "notes": "Accounts: SA-101"}, {"clientId": "CL-0065", "name": "ASHOK DHOTARE", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 2000.0, "registeredDate": "01/06/2026", "notes": "Accounts: SA-120"}, {"clientId": "CL-0066", "name": "ASHOK MAHARAJ", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 19210.0, "registeredDate": "01/06/2024", "notes": "Accounts: SA-79"}, {"clientId": "CL-0067", "name": "ASHOK RAVI", "phone": "9702908213", "agent": "PP", "status": "ACTIVE", "totalAccounts": 2, "totalBalance": 77100.0, "registeredDate": "13/11/2024", "notes": "Accounts: SA-63, SA-97"}, {"clientId": "CL-0068", "name": "ASHRAF ALI", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 58200.0, "registeredDate": "03/02/2026", "notes": "Accounts: SA-126"}, {"clientId": "CL-0069", "name": "ASIFJAHAN KHAN T-ONE PARK", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 3, "totalBalance": 222000.0, "registeredDate": "11/01/2025", "notes": "Accounts: SA-70, SA-111, SA-127"}, {"clientId": "CL-0070", "name": "ASIFJAHAN KHAN TONE PARK", "phone": "9920949096", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 112500.0, "registeredDate": "01/08/2025", "notes": "Accounts: SA-105"}, {"clientId": "CL-0071", "name": "ASLAM BATATA", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": -400.0, "registeredDate": "02/02/2024", "notes": "Accounts: SA-98"}, {"clientId": "CL-0072", "name": "ASLAM MEMOM", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 7400.0, "registeredDate": "25/06/2025", "notes": "Accounts: SA-116"}, {"clientId": "CL-0073", "name": "ATIQUR REHMAN", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 0.0, "registeredDate": "05/08/2024", "notes": "Accounts: SA-547"}, {"clientId": "CL-0074", "name": "AVDESH FRUIT", "phone": "9326126764", "agent": "PP", "status": "ACTIVE", "totalAccounts": 2, "totalBalance": 65400.0, "registeredDate": "01/05/2025", "notes": "Accounts: SA-86, SA-265"}, {"clientId": "CL-0075", "name": "AVDESH SHUKLA", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 16000.0, "registeredDate": "15/05/2025", "notes": "Accounts: SA-106"}, {"clientId": "CL-0076", "name": "AWADHESH FRUIT", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 16900.0, "registeredDate": "01/06/2026", "notes": "Accounts: SA-132"}, {"clientId": "CL-0077", "name": "AYANSH TIWARI", "phone": "9969425207", "agent": "PP", "status": "ACTIVE", "totalAccounts": 2, "totalBalance": 96500.0, "registeredDate": "01/07/2025", "notes": "Accounts: SA-90, SA-136"}, {"clientId": "CL-0078", "name": "AYAT MA PARVEEN", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 1700.0, "registeredDate": "01/06/2026", "notes": "Accounts: SA-139"}, {"clientId": "CL-0079", "name": "AYYUB BHAI", "phone": "9892786150", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 17100.0, "registeredDate": "29/05/2024", "notes": "Accounts: SA-92"}, {"clientId": "CL-0080", "name": "AZIJUNISHA", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 3400.0, "registeredDate": "01/06/2026", "notes": "Accounts: SA-145"}, {"clientId": "CL-0081", "name": "AZIZ BHAI", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 7000.0, "registeredDate": "13/07/2024", "notes": "Accounts: SA-100"}, {"clientId": "CL-0082", "name": "AZIZ MEMON", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 5700.0, "registeredDate": "07/07/2025", "notes": "Accounts: SA-147"}, {"clientId": "CL-0083", "name": "BABITA VISHVKARMA", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 0.0, "registeredDate": "NOT STARTE", "notes": "Accounts: SA-153"}, {"clientId": "CL-0084", "name": "BABLU PASWAN", "phone": "9892664075", "agent": "PP", "status": "ACTIVE", "totalAccounts": 3, "totalBalance": 128000.0, "registeredDate": "01/01/2025", "notes": "Accounts: SA-93, SA-108, SA-164"}, {"clientId": "CL-0085", "name": "BABLU SHARAMA", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 57400.0, "registeredDate": "01/06/2024", "notes": "Accounts: SA-419"}, {"clientId": "CL-0086", "name": "BABLU SHARMA", "phone": "7303184216", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 18400.0, "registeredDate": "01/06/2025", "notes": "Accounts: SA-109"}, {"clientId": "CL-0087", "name": "BABLU YADAV", "phone": "9930072548", "agent": "PP", "status": "ACTIVE", "totalAccounts": 3, "totalBalance": 146600.0, "registeredDate": "10/11/2025", "notes": "Accounts: SA-113, SA-125, SA-155"}, {"clientId": "CL-0088", "name": "BABU (PARESH)", "phone": "9773612807", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 198000.0, "registeredDate": "01/10/2025", "notes": "Accounts: SA-173"}, {"clientId": "CL-0089", "name": "BADRUKDHUJA", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 14300.0, "registeredDate": "10/01/2026", "notes": "Accounts: SA-121"}, {"clientId": "CL-0090", "name": "BALAJI HOTEL", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 0.0, "registeredDate": "NOT STARTE", "notes": "Accounts: SA-158"}, {"clientId": "CL-0091", "name": "BAMBIDEVI JAIWAL", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 50.0, "registeredDate": "29/06/2026", "notes": "Accounts: SA-160"}, {"clientId": "CL-0092", "name": "BAPU BAGVE", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 4700.0, "registeredDate": "13/02/2024", "notes": "Accounts: SA-165"}, {"clientId": "CL-0093", "name": "BAPU MANE", "phone": "9987798326", "agent": "PP", "status": "ACTIVE", "totalAccounts": 3, "totalBalance": 459500.0, "registeredDate": "08/05/2024", "notes": "Accounts: SA-94, SA-151, SA-166"}, {"clientId": "CL-0094", "name": "BARKAT ALI", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 126000.0, "registeredDate": "21/02/2024", "notes": "Accounts: SA-184"}, {"clientId": "CL-0095", "name": "BHAVARLAL", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 11700.0, "registeredDate": "06/06/2024", "notes": "Accounts: SA-118"}, {"clientId": "CL-0096", "name": "BHAVESH SINGH", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 400.0, "registeredDate": "30/01/2024", "notes": "Accounts: SA-55"}, {"clientId": "CL-0097", "name": "BHAVESH VP", "phone": "8779432266", "agent": "PP", "status": "ACTIVE", "totalAccounts": 3, "totalBalance": 77500.0, "registeredDate": "03/10/2024", "notes": "Accounts: SA-128, SA-133, SA-170"}, {"clientId": "CL-0098", "name": "BHAVISHKA (GKP)", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 33000.0, "registeredDate": "21/02/2025", "notes": "Accounts: SA-653"}, {"clientId": "CL-0099", "name": "BIJAY JAISWAL", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": -8749.0, "registeredDate": "27/05/2024", "notes": "Accounts: SA-114"}, {"clientId": "CL-0100", "name": "BIPIN VERMA", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 3700.0, "registeredDate": "04/09/2024", "notes": "Accounts: SA-129"}, {"clientId": "CL-0101", "name": "BIRENDRA SHUKLA", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 6400.0, "registeredDate": "01/08/2024", "notes": "Accounts: SA-529"}, {"clientId": "CL-0102", "name": "BIRENDRA SINGH", "phone": "8779109542", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 12000.0, "registeredDate": "04/08/2025", "notes": "Accounts: SA-157"}, {"clientId": "CL-0103", "name": "CHANDRABHAN SINGH", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 6800.0, "registeredDate": "12/02/2024", "notes": "Accounts: SA-152"}, {"clientId": "CL-0104", "name": "CHATAR SINGH", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 100.0, "registeredDate": "14/02/2024", "notes": "Accounts: SA-174"}, {"clientId": "CL-0105", "name": "CHETAN VADOLIA", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 15300.0, "registeredDate": "01/06/2026", "notes": "Accounts: SA-176"}, {"clientId": "CL-0106", "name": "CHHATAR SINGH", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 100.0, "registeredDate": "27/08/2024", "notes": "Accounts: SA-134"}, {"clientId": "CL-0107", "name": "CHIRAG", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 400.0, "registeredDate": "18/04/2024", "notes": "Accounts: SA-333"}, {"clientId": "CL-0108", "name": "CHIRAG BHAI", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 160000.0, "registeredDate": "01/01/2026", "notes": "Accounts: SA-179"}, {"clientId": "CL-0109", "name": "DARSHIT DAIRY", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 4, "totalBalance": 169500.0, "registeredDate": "01/08/2024", "notes": "Accounts: SA-122, SA-135, SA-140, SA-185"}, {"clientId": "CL-0110", "name": "DAULAT SHAIKH", "phone": "8169363735", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 4500.0, "registeredDate": "02/03/2024", "notes": "Accounts: SA-247"}, {"clientId": "CL-0111", "name": "DEEPABEN SHIVKRIPA", "phone": "8850665370", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 215500.0, "registeredDate": "04/03/2026", "notes": "Accounts: SA-187"}, {"clientId": "CL-0112", "name": "DEEPAK KADAM", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 4000.0, "registeredDate": "01/06/2026", "notes": "Accounts: SA-191"}, {"clientId": "CL-0113", "name": "DEEPAK LAD", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 2800.0, "registeredDate": "04/10/2026", "notes": "Accounts: SA-197"}, {"clientId": "CL-0114", "name": "DEEPAK PANDEY", "phone": "9119959729", "agent": "PP", "status": "ACTIVE", "totalAccounts": 3, "totalBalance": 66700.0, "registeredDate": "05/10/2024", "notes": "Accounts: SA-148, SA-154, SA-201"}, {"clientId": "CL-0115", "name": "DEEPAK SAKHARE", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 6500.0, "registeredDate": "28/05/2026", "notes": "Accounts: SA-204"}, {"clientId": "CL-0116", "name": "DEV SINGH", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 21800.0, "registeredDate": "24/01/2024", "notes": "Accounts: SA-24"}, {"clientId": "CL-0117", "name": "DEV SINGH BULLET", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 55800.0, "registeredDate": "22/01/2025", "notes": "Accounts: SA-161"}, {"clientId": "CL-0118", "name": "DEVIKA SINGH", "phone": "8291647687", "agent": "PP", "status": "ACTIVE", "totalAccounts": 2, "totalBalance": 434800.0, "registeredDate": "18/11/2025", "notes": "Accounts: SA-175, SA-208"}, {"clientId": "CL-0119", "name": "DEVILAL", "phone": "9967306728", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 75200.0, "registeredDate": "24/05/2024", "notes": "Accounts: SA-211"}, {"clientId": "CL-0120", "name": "DEVYAAN SINGH", "phone": "8779432266", "agent": "PP", "status": "ACTIVE", "totalAccounts": 3, "totalBalance": 72400.0, "registeredDate": "01/08/2024", "notes": "Accounts: SA-141, SA-167, SA-216"}, {"clientId": "CL-0121", "name": "DEWANG NAGDA", "phone": "9967911770", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 600.0, "registeredDate": "22/02/2024", "notes": "Accounts: SA-196"}, {"clientId": "CL-0122", "name": "DHARMENDRA  BHAI", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 33400.0, "registeredDate": "07/01/2026", "notes": "Accounts: SA-219"}, {"clientId": "CL-0123", "name": "DHEERAJ CHAVAN", "phone": "9022502646", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 300.0, "registeredDate": "25/12/2025", "notes": "Accounts: SA-190"}, {"clientId": "CL-0124", "name": "DILBAHADUR", "phone": "9076310471", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 48410.0, "registeredDate": "14/07/2025", "notes": "Accounts: SA-222"}, {"clientId": "CL-0125", "name": "DILIP DHAME", "phone": "9892190631", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 7800.0, "registeredDate": "25/12/2025", "notes": "Accounts: SA-200"}, {"clientId": "CL-0126", "name": "DINESH (MAROL)", "phone": "9930221050", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 213000.0, "registeredDate": "01/09/2025", "notes": "Accounts: SA-243"}, {"clientId": "CL-0127", "name": "DIPA BEN BHANUSHALI", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 491600.0, "registeredDate": "02/12/2024", "notes": "Accounts: SA-171"}, {"clientId": "CL-0128", "name": "DIVYA JAIN", "phone": "9137728258", "agent": "PP", "status": "ACTIVE", "totalAccounts": 3, "totalBalance": 194400.0, "registeredDate": "01/01/2025", "notes": "Accounts: SA-177, SA-210, SA-225"}, {"clientId": "CL-0129", "name": "DIVYA TEA", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 2, "totalBalance": 6100.0, "registeredDate": "NOT STARTE", "notes": "Accounts: SA-162, SA-186"}, {"clientId": "CL-0130", "name": "DIVYA UMESH TEA", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 29600.0, "registeredDate": "01/11/2024", "notes": "Accounts: SA-188"}, {"clientId": "CL-0131", "name": "DR SOHIL", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 0.0, "registeredDate": "01/09/2026", "notes": "Accounts: SA-229"}, {"clientId": "CL-0132", "name": "DR.ASHISH DAMA", "phone": "9987077898", "agent": "PP", "status": "ACTIVE", "totalAccounts": 2, "totalBalance": 178700.0, "registeredDate": "01/01/2025", "notes": "Accounts: SA-180, SA-235"}, {"clientId": "CL-0133", "name": "DR.DAMA", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 103000.0, "registeredDate": "02/03/2024", "notes": "Accounts: SA-251"}, {"clientId": "CL-0134", "name": "DR.SOHAIL", "phone": "9021547266", "agent": "PP", "status": "ACTIVE", "totalAccounts": 2, "totalBalance": 160800.0, "registeredDate": "01/06/2024", "notes": "Accounts: SA-137, SA-192"}, {"clientId": "CL-0135", "name": "EBADAT ALI QURESHI", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 400.0, "registeredDate": "01/06/2026", "notes": "Accounts: SA-239"}, {"clientId": "CL-0136", "name": "EKRAMUNISHA", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 2100.0, "registeredDate": "03/06/2026", "notes": "Accounts: SA-245"}, {"clientId": "CL-0137", "name": "FARIDA KHATUN", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 970.0, "registeredDate": "03/06/2026", "notes": "Accounts: SA-248"}, {"clientId": "CL-0138", "name": "FATIMA SHAH", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 500.0, "registeredDate": "01/06/2026", "notes": "Accounts: SA-252"}, {"clientId": "CL-0139", "name": "FEYAJ AHAMAD SHAH", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 0.0, "registeredDate": "01/06/2026", "notes": "Accounts: SA-256"}, {"clientId": "CL-0140", "name": "GANESH G SINGH", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 1100.0, "registeredDate": "16/09/2025", "notes": "Accounts: SA-198"}, {"clientId": "CL-0141", "name": "GANESH KANNOJIA", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 1200.0, "registeredDate": "20/02/2025", "notes": "Accounts: SA-181"}, {"clientId": "CL-0142", "name": "GANESH SINGH", "phone": "8452864280", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 24600.0, "registeredDate": "09/12/2025", "notes": "Accounts: SA-276"}, {"clientId": "CL-0143", "name": "GANPAT ADSUL", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 1300.0, "registeredDate": "01/04/2024", "notes": "Accounts: SA-311"}, {"clientId": "CL-0144", "name": "GHARJOT SINGH", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 2, "totalBalance": 347500.0, "registeredDate": "01/12/2024", "notes": "Accounts: SA-130, SA-314"}, {"clientId": "CL-0145", "name": "GULAB YADAV", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 2, "totalBalance": 77200.0, "registeredDate": "03/03/2025", "notes": "Accounts: SA-193, SA-226"}, {"clientId": "CL-0146", "name": "GULAB YADAV 1", "phone": "9322039586", "agent": "PP", "status": "ACTIVE", "totalAccounts": 2, "totalBalance": 196800.0, "registeredDate": "15/01/2025", "notes": "Accounts: SA-220, SA-259"}, {"clientId": "CL-0147", "name": "GULABVATI CHAURASIYA", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 350.0, "registeredDate": "01/06/2026", "notes": "Accounts: SA-262"}, {"clientId": "CL-0148", "name": "GULAM AHAMAD", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 850.0, "registeredDate": "01/06/2026", "notes": "Accounts: SA-266"}, {"clientId": "CL-0149", "name": "GULAM SHAH", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 200.0, "registeredDate": "27/03/2024", "notes": "Accounts: SA-296"}, {"clientId": "CL-0150", "name": "HAFIS SHAIKH", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 0.0, "registeredDate": "NOT STARTE", "notes": "Accounts: SA-271"}, {"clientId": "CL-0151", "name": "HALIMA B", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 0.0, "registeredDate": "NOT STARTE", "notes": "Accounts: SA-274"}, {"clientId": "CL-0152", "name": "HARESH BHANU", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 0.0, "registeredDate": "NOT STARTE", "notes": "Accounts: SA-142"}, {"clientId": "CL-0153", "name": "HARIPRATAP", "phone": "9967645228", "agent": "PP", "status": "ACTIVE", "totalAccounts": 2, "totalBalance": 108900.0, "registeredDate": "09/08/2025", "notes": "Accounts: SA-230, SA-564"}, {"clientId": "CL-0154", "name": "HARISH BHANUSHALI", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 0.0, "registeredDate": "21/09/2024", "notes": "Accounts: SA-149"}, {"clientId": "CL-0155", "name": "HARISH JOSHI", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 3, "totalBalance": 25100.0, "registeredDate": "31/01/2024", "notes": "Accounts: SA-67, SA-199, SA-205"}, {"clientId": "CL-0156", "name": "HARISHCHANDRA", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 53000.0, "registeredDate": "21/02/2024", "notes": "Accounts: SA-189"}, {"clientId": "CL-0157", "name": "HARIYA TEA", "phone": "7738486852", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 11600.0, "registeredDate": "06/03/2024", "notes": "Accounts: SA-277"}, {"clientId": "CL-0158", "name": "HARNISH MODI", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": -2000.0, "registeredDate": "12/02/2024", "notes": "Accounts: SA-156"}, {"clientId": "CL-0159", "name": "HASIN JAHAN SHAH", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 500.0, "registeredDate": "01/06/2026", "notes": "Accounts: SA-278"}, {"clientId": "CL-0160", "name": "HASIN KHATUN", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 100.0, "registeredDate": "01/06/2026", "notes": "Accounts: SA-279"}, {"clientId": "CL-0161", "name": "HASINA BANU KHAN", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 0.0, "registeredDate": "NOT STARTE", "notes": "Accounts: SA-283"}, {"clientId": "CL-0162", "name": "HIRA YADAV", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": -1100.0, "registeredDate": "01/03/2024", "notes": "Accounts: SA-231"}, {"clientId": "CL-0163", "name": "HIRALAL IC-2", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 34200.0, "registeredDate": "30/01/2024", "notes": "Accounts: SA-59"}, {"clientId": "CL-0164", "name": "HITESH BHANUSHALI", "phone": "7666661235", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 11200.0, "registeredDate": "24/05/2024", "notes": "Accounts: SA-209"}, {"clientId": "CL-0165", "name": "IBRAHIM SAYYED", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 3600.0, "registeredDate": "26/07/2026", "notes": "Accounts: SA-288"}, {"clientId": "CL-0166", "name": "IMRAHIM.SAYYED", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 3100.0, "registeredDate": "01/08/2026", "notes": "Accounts: SA-291"}, {"clientId": "CL-0167", "name": "IMRAN KHAN", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 400.0, "registeredDate": "08/06/2024", "notes": "Accounts: SA-212"}, {"clientId": "CL-0168", "name": "INDU RAO", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 0.0, "registeredDate": "NOT STARTE", "notes": "Accounts: SA-293"}, {"clientId": "CL-0169", "name": "IRSHAD SHAIKH", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 400.0, "registeredDate": "22/05/2024", "notes": "Accounts: SA-399"}, {"clientId": "CL-0170", "name": "J.K ENTERPRISES", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 24900.0, "registeredDate": "23/02/2026", "notes": "Accounts: SA-297"}, {"clientId": "CL-0171", "name": "JAIBUNISHA SHAIKH", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 1000.0, "registeredDate": "07/06/2026", "notes": "Accounts: SA-301"}, {"clientId": "CL-0172", "name": "JAINUDDIN SHAIKH", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 21500.0, "registeredDate": "16/09/2024", "notes": "Accounts: SA-182"}, {"clientId": "CL-0173", "name": "JALALUDDIN POP", "phone": "8655302518", "agent": "PP", "status": "ACTIVE", "totalAccounts": 2, "totalBalance": 524800.0, "registeredDate": "22/01/2025", "notes": "Accounts: SA-217, SA-305"}, {"clientId": "CL-0174", "name": "JAMEEL KHAN", "phone": "9594525752", "agent": "PP", "status": "ACTIVE", "totalAccounts": 3, "totalBalance": 438000.0, "registeredDate": "08/06/2024", "notes": "Accounts: SA-168, SA-206, SA-310"}, {"clientId": "CL-0175", "name": "JASMIN KHAN", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 0.0, "registeredDate": "NOT STARTE", "notes": "Accounts: SA-312"}, {"clientId": "CL-0176", "name": "JAYA RAMUGADE", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 100.0, "registeredDate": "05/01/2025", "notes": "Accounts: SA-227"}, {"clientId": "CL-0177", "name": "JAYANTILAL", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 0.0, "registeredDate": "NOT STARTE", "notes": "Accounts: SA-232"}, {"clientId": "CL-0178", "name": "JAYANTILAL BHANUSHALI", "phone": "9892664075", "agent": "PP", "status": "ACTIVE", "totalAccounts": 2, "totalBalance": 129000.0, "registeredDate": "11/09/2024", "notes": "Accounts: SA-194, SA-213"}, {"clientId": "CL-0179", "name": "JAYWANT MALI", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": -400.0, "registeredDate": "11/06/2024", "notes": "Accounts: SA-240"}, {"clientId": "CL-0180", "name": "JHED SHESH AJSERUNISHA", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 0.0, "registeredDate": "01/06/2026", "notes": "Accounts: SA-315"}, {"clientId": "CL-0181", "name": "JITU BHAI", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 15250.0, "registeredDate": "10/02/2024", "notes": "Accounts: SA-169"}, {"clientId": "CL-0182", "name": "JITU BHAI 1", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 24600.0, "registeredDate": "01/07/2026", "notes": "Accounts: SA-317"}, {"clientId": "CL-0183", "name": "JITU BHAI 2", "phone": "9892664075", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 21200.0, "registeredDate": "01/12/2025", "notes": "Accounts: SA-183"}, {"clientId": "CL-0184", "name": "JITU BHAI 3", "phone": "9892664075", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 36000.0, "registeredDate": "01/11/2025", "notes": "Accounts: SA-320"}, {"clientId": "CL-0185", "name": "JITU BHANUSHALI", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 4000.0, "registeredDate": "24/01/2024", "notes": "Accounts: SA-28"}, {"clientId": "CL-0186", "name": "JITU BHEL", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 9200.0, "registeredDate": "29/04/2024", "notes": "Accounts: SA-343"}, {"clientId": "CL-0187", "name": "JUBER QURESHI", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 0.0, "registeredDate": "NOT STARTE", "notes": "Accounts: SA-324"}, {"clientId": "CL-0188", "name": "JULFIKAR ALI", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 800.0, "registeredDate": "28/10/2026", "notes": "Accounts: SA-326"}, {"clientId": "CL-0189", "name": "K.M SNEHA DUBEY", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 2, "totalBalance": 0.0, "registeredDate": "NOT STARTE", "notes": "Accounts: SA-236, SA-560"}, {"clientId": "CL-0190", "name": "KAISAR JAHAN", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 1940.0, "registeredDate": "01/06/2026", "notes": "Accounts: SA-329"}, {"clientId": "CL-0191", "name": "KALAM.F SHAIKH", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 11600.0, "registeredDate": "28/06/2026", "notes": "Accounts: SA-228"}, {"clientId": "CL-0192", "name": "KAMLESH BHANUSHALI", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 6200.0, "registeredDate": "01/10/2026", "notes": "Accounts: SA-334"}, {"clientId": "CL-0193", "name": "KANCHAN TIWARI", "phone": "9119959729", "agent": "PP", "status": "ACTIVE", "totalAccounts": 3, "totalBalance": 155400.0, "registeredDate": "01/02/2026", "notes": "Accounts: SA-233, SA-241, SA-338"}, {"clientId": "CL-0194", "name": "KANHAIYA BHANUSHALI", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 37900.0, "registeredDate": "01/07/2025", "notes": "Accounts: SA-223"}, {"clientId": "CL-0195", "name": "KANNAN (VASANT)", "phone": "9920510079", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 5000.0, "registeredDate": "01/09/2025", "notes": "Accounts: SA-260"}, {"clientId": "CL-0196", "name": "KAVITA DEVI", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 0.0, "registeredDate": "NOT STARTE", "notes": "Accounts: SA-344"}, {"clientId": "CL-0197", "name": "KAVYA PANDEY", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 6100.0, "registeredDate": "17/09/2026", "notes": "Accounts: SA-347"}, {"clientId": "CL-0198", "name": "KHUSAL GYM", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 137400.0, "registeredDate": "01/02/2024", "notes": "Accounts: SA-242"}, {"clientId": "CL-0199", "name": "KHUSBHOO SHAIKH", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 1000.0, "registeredDate": "07/06/2026", "notes": "Accounts: SA-354"}, {"clientId": "CL-0200", "name": "KIRAN DUBEY", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 2, "totalBalance": 0.0, "registeredDate": "NOT STARTE", "notes": "Accounts: SA-246, SA-557"}, {"clientId": "CL-0201", "name": "KIRAN M DUBEY", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 173600.0, "registeredDate": "24/06/2025", "notes": "Accounts: SA-369"}, {"clientId": "CL-0202", "name": "KIRAN SAWANT", "phone": "8108580007", "agent": "PP", "status": "ACTIVE", "totalAccounts": 2, "totalBalance": 91400.0, "registeredDate": "01/02/2024", "notes": "Accounts: SA-214, SA-358"}, {"clientId": "CL-0203", "name": "KM SNEHA DUBEY", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 173100.0, "registeredDate": "24/06/2025", "notes": "Accounts: SA-377"}, {"clientId": "CL-0204", "name": "KOMAL H BHANU", "phone": "8980981852", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 14300.0, "registeredDate": "10/11/2025", "notes": "Accounts: SA-361"}, {"clientId": "CL-0205", "name": "KRISHIKA GUPTA", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 48600.0, "registeredDate": "01/06/2026", "notes": "Accounts: SA-363"}, {"clientId": "CL-0206", "name": "KUNAL BHANUSHALI", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 327000.0, "registeredDate": "29/01/2026", "notes": "Accounts: SA-367"}, {"clientId": "CL-0207", "name": "KUNAL BHANUSHALI (2}", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 324000.0, "registeredDate": "25/02/2026", "notes": "Accounts: SA-370"}, {"clientId": "CL-0208", "name": "LALIT JAIN", "phone": "9152185298", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 12700.0, "registeredDate": "20/07/2025", "notes": "Accounts: SA-284"}, {"clientId": "CL-0209", "name": "LALJI PASAWAN", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 0.0, "registeredDate": "NOT STARTE", "notes": "Accounts: SA-263"}, {"clientId": "CL-0210", "name": "LALJI PASWAN", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 70600.0, "registeredDate": "01/08/2024", "notes": "Accounts: SA-218"}, {"clientId": "CL-0211", "name": "LAXMI SINGH", "phone": "9920223355", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 32000.0, "registeredDate": "17/05/2025", "notes": "Accounts: SA-249"}, {"clientId": "CL-0212", "name": "LAXMILAL", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 4600.0, "registeredDate": "11/07/2024", "notes": "Accounts: SA-267"}, {"clientId": "CL-0213", "name": "LEELADHAR GRAND PRIDE", "phone": "9867839585", "agent": "PP", "status": "ACTIVE", "totalAccounts": 2, "totalBalance": 295300.0, "registeredDate": "01/06/2025", "notes": "Accounts: SA-253, SA-372"}, {"clientId": "CL-0214", "name": "LEELADHAR SHETTY'GRAND PRIDE", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 191000.0, "registeredDate": "08/05/2024", "notes": "Accounts: SA-143"}, {"clientId": "CL-0215", "name": "LOKESH JAIN", "phone": "9833702018", "agent": "PP", "status": "ACTIVE", "totalAccounts": 2, "totalBalance": 290500.0, "registeredDate": "01/01/2025", "notes": "Accounts: SA-257, SA-378"}, {"clientId": "CL-0216", "name": "LUTFAR SHAIKH", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 2, "totalBalance": 11100.0, "registeredDate": "13/07/2026", "notes": "Accounts: SA-382, SA-387"}, {"clientId": "CL-0217", "name": "MADHURI PANDEY", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 25500.0, "registeredDate": "27/03/2024", "notes": "Accounts: SA-302"}, {"clientId": "CL-0218", "name": "MAHADEV ALAT", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 1700.0, "registeredDate": "13/04/2026", "notes": "Accounts: SA-389"}, {"clientId": "CL-0219", "name": "MAHEK SHAIKH", "phone": "8070400386", "agent": "PP", "status": "ACTIVE", "totalAccounts": 5, "totalBalance": 649000.0, "registeredDate": "26/08/2024", "notes": "Accounts: SA-237, SA-268, SA-298, SA-299"}, {"clientId": "CL-0220", "name": "MAHESH VISHWAKARMA", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 0.0, "registeredDate": "NOT STARTE", "notes": "Accounts: SA-395"}, {"clientId": "CL-0221", "name": "MAINUDDIN KHAN", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 0.0, "registeredDate": "NOT STARTE", "notes": "Accounts: SA-272"}, {"clientId": "CL-0222", "name": "MANISH KAPDA", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 27400.0, "registeredDate": "01/11/2025", "notes": "Accounts: SA-280"}, {"clientId": "CL-0223", "name": "MANISH SONI", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 529000.0, "registeredDate": "12/03/2024", "notes": "Accounts: SA-285"}, {"clientId": "CL-0224", "name": "MANISHA KSHIRSAGAR", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 0.0, "registeredDate": "NOT STARTE", "notes": "Accounts: SA-397"}, {"clientId": "CL-0225", "name": "MANJI GOWDA", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 2200.0, "registeredDate": "02/02/2024", "notes": "Accounts: SA-103"}, {"clientId": "CL-0226", "name": "MANJU .A. JAIWAL", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 0.0, "registeredDate": "NOT STARTE", "notes": "Accounts: SA-400"}, {"clientId": "CL-0227", "name": "MANOHAR PAVAL", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 1300.0, "registeredDate": "25/06/2024", "notes": "Accounts: SA-281"}, {"clientId": "CL-0228", "name": "MANOHAR SOLANKI", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": -500.0, "registeredDate": "01/03/2024", "notes": "Accounts: SA-238"}, {"clientId": "CL-0229", "name": "MANOJ BHAGAT", "phone": "9004225608", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 1400.0, "registeredDate": "01/02/2025", "notes": "Accounts: SA-286"}, {"clientId": "CL-0230", "name": "MANSI JADHAV", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 0.0, "registeredDate": "NOT STARTE", "notes": "Accounts: SA-403"}, {"clientId": "CL-0231", "name": "MANSI YADAV", "phone": "7738952529", "agent": "PP", "status": "ACTIVE", "totalAccounts": 2, "totalBalance": 278000.0, "registeredDate": "04/12/2024", "notes": "Accounts: SA-306, SA-406"}, {"clientId": "CL-0232", "name": "MANUWAR  SHAIKH", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 3300.0, "registeredDate": "10/02/2026", "notes": "Accounts: SA-408"}, {"clientId": "CL-0233", "name": "MARUTI DHOTARE", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 3100.0, "registeredDate": "01/05/2026", "notes": "Accounts: SA-411"}, {"clientId": "CL-0234", "name": "MARUTI MORE", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 35000.0, "registeredDate": "01/02/2025", "notes": "Accounts: SA-294"}, {"clientId": "CL-0235", "name": "MAYANK ONE N ONE", "phone": "9773789653", "agent": "PP", "status": "ACTIVE", "totalAccounts": 3, "totalBalance": 415400.0, "registeredDate": "05/08/2024", "notes": "Accounts: SA-250, SA-313, SA-412"}, {"clientId": "CL-0236", "name": "MAYUR BORKAR", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 167000.0, "registeredDate": "01/11/2024", "notes": "Accounts: SA-254"}, {"clientId": "CL-0237", "name": "MEHNUDIN KHAN", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 0.0, "registeredDate": "NOT STARTE", "notes": "Accounts: SA-414"}, {"clientId": "CL-0238", "name": "MITHLESH DEVI", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 0.0, "registeredDate": "01/04/2026", "notes": "Accounts: SA-159"}, {"clientId": "CL-0239", "name": "MOD GUFRAN SHAIKH", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 0.0, "registeredDate": "NOT STARTE", "notes": "Accounts: SA-416"}, {"clientId": "CL-0240", "name": "MOH RAFIK AHAMAD", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 0.0, "registeredDate": "NOT STARTE", "notes": "Accounts: SA-418"}, {"clientId": "CL-0241", "name": "MOHAN BHANUSHALI", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 2, "totalBalance": 45700.0, "registeredDate": "12/02/2024", "notes": "Accounts: SA-234, SA-420"}, {"clientId": "CL-0242", "name": "MOHD ANIS SIDD", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 11700.0, "registeredDate": "01/08/2025", "notes": "Accounts: SA-287"}, {"clientId": "CL-0243", "name": "MOHD HALIM", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 13310.0, "registeredDate": "11/09/2024", "notes": "Accounts: SA-307"}, {"clientId": "CL-0244", "name": "MOHD IMRAN", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 4, "totalBalance": 156400.0, "registeredDate": "03/09/2024", "notes": "Accounts: SA-295, SA-316, SA-424, SA-474"}, {"clientId": "CL-0245", "name": "MOHD IMRAN SIDD", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 10600.0, "registeredDate": "01/08/2025", "notes": "Accounts: SA-427"}, {"clientId": "CL-0246", "name": "MOHD ISMAIL", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 2, "totalBalance": 94000.0, "registeredDate": "06/04/2025", "notes": "Accounts: SA-321, SA-432"}, {"clientId": "CL-0247", "name": "MOHD JUNED", "phone": "9082028928", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 41682.0, "registeredDate": "13/08/2025", "notes": "Accounts: SA-435"}, {"clientId": "CL-0248", "name": "MOHD KYAMUDDIN", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 12200.0, "registeredDate": "01/06/2026", "notes": "Accounts: SA-437"}, {"clientId": "CL-0249", "name": "MOHD RIHAN", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 43200.0, "registeredDate": "26/11/2024", "notes": "Accounts: SA-303"}, {"clientId": "CL-0250", "name": "MOHD ZAHID", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 4100.0, "registeredDate": "10/01/2026", "notes": "Accounts: SA-439"}, {"clientId": "CL-0251", "name": "MOHD ZAID", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 7500.0, "registeredDate": "14/11/2024", "notes": "Accounts: SA-308"}, {"clientId": "CL-0252", "name": "MOHD.JUNED SHAH", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 48000.0, "registeredDate": "28/07/2026", "notes": "Accounts: SA-443"}, {"clientId": "CL-0253", "name": "MOHMAD FIROJ", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 0.0, "registeredDate": "NOT STARTE", "notes": "Accounts: SA-449"}, {"clientId": "CL-0254", "name": "MUKESH PANI", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 37200.0, "registeredDate": "01/06/2024", "notes": "Accounts: SA-426"}, {"clientId": "CL-0255", "name": "MUKHATAR", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 0.0, "registeredDate": "NOT STARTE", "notes": "Accounts: SA-322"}, {"clientId": "CL-0256", "name": "MUKHTAR", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 40600.0, "registeredDate": "02/08/2024", "notes": "Accounts: SA-300"}, {"clientId": "CL-0257", "name": "NAFIS .R.KHAN", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 59300.0, "registeredDate": "16/06/2026", "notes": "Accounts: SA-452"}, {"clientId": "CL-0258", "name": "NAGENDRA YADAV", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 2, "totalBalance": 78900.0, "registeredDate": "29/02/2024", "notes": "Accounts: SA-224, SA-327"}, {"clientId": "CL-0259", "name": "NAGENDRA YADAV 1", "phone": "9869141508", "agent": "PP", "status": "ACTIVE", "totalAccounts": 2, "totalBalance": 122100.0, "registeredDate": "15/01/2025", "notes": "Accounts: SA-325, SA-457"}, {"clientId": "CL-0260", "name": "NAGESH DURGA", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 73500.0, "registeredDate": "01/03/2026", "notes": "Accounts: SA-461"}, {"clientId": "CL-0261", "name": "NAGESH POOJARY", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 57300.0, "registeredDate": "16/04/2024", "notes": "Accounts: SA-328"}, {"clientId": "CL-0262", "name": "NAGESH POOJARY 2", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 2600.0, "registeredDate": "16/04/2024", "notes": "Accounts: SA-330"}, {"clientId": "CL-0263", "name": "NAGESH POOJARY DURGA", "phone": "9594318139", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 87500.0, "registeredDate": "24/02/2025", "notes": "Accounts: SA-345"}, {"clientId": "CL-0264", "name": "NAGESH POOJARY SHASHI", "phone": "9594318139", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 68600.0, "registeredDate": "20/02/2025", "notes": "Accounts: SA-348"}, {"clientId": "CL-0265", "name": "NAGESH SHUKLA", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 2, "totalBalance": 150715.0, "registeredDate": "NOT STARTE", "notes": "Accounts: SA-442, SA-490"}, {"clientId": "CL-0266", "name": "NAINA SHRIVASTAV", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 14500.0, "registeredDate": "01/05/2025", "notes": "Accounts: SA-318"}, {"clientId": "CL-0267", "name": "NAINA SRIVASTVA", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 8800.0, "registeredDate": "20/06/2024", "notes": "Accounts: SA-339"}, {"clientId": "CL-0268", "name": "NAJBU NISHA", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 0.0, "registeredDate": "NOT STARTE", "notes": "Accounts: SA-463"}, {"clientId": "CL-0269", "name": "NAJMA .B BARBAR", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 0.0, "registeredDate": "NOT STARTE", "notes": "Accounts: SA-466"}, {"clientId": "CL-0270", "name": "NANDALAL JAISWAL", "phone": "9892348344", "agent": "PP", "status": "ACTIVE", "totalAccounts": 4, "totalBalance": 596015.0, "registeredDate": "10/05/2024", "notes": "Accounts: SA-255, SA-335, SA-470, SA-472"}, {"clientId": "CL-0271", "name": "NANJI GLASS", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 2, "totalBalance": 396000.0, "registeredDate": "01/01/2025", "notes": "Accounts: SA-340, SA-349"}, {"clientId": "CL-0272", "name": "NARENDRA GUPTA", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 2, "totalBalance": 6300.0, "registeredDate": "NOT STARTE", "notes": "Accounts: SA-341, SA-355"}, {"clientId": "CL-0273", "name": "NARENDRA SINGH", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 2, "totalBalance": 52000.0, "registeredDate": "NOT STARTE", "notes": "Accounts: SA-350, SA-359"}, {"clientId": "CL-0274", "name": "NATIONAL MEDICAL", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 21000.0, "registeredDate": "20/03/2026", "notes": "Accounts: SA-473"}, {"clientId": "CL-0275", "name": "NATIONAL MEDICAL 2", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 21000.0, "registeredDate": "20/03/2026", "notes": "Accounts: SA-475"}, {"clientId": "CL-0276", "name": "NEWASALI PLY", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 55000.0, "registeredDate": "01/06/2024", "notes": "Accounts: SA-264"}, {"clientId": "CL-0277", "name": "NIDHI DAIRY", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 69700.0, "registeredDate": "06/11/2025", "notes": "Accounts: SA-477"}, {"clientId": "CL-0278", "name": "NIKITA SHAH", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 7600.0, "registeredDate": "17/09/2026", "notes": "Accounts: SA-479"}, {"clientId": "CL-0279", "name": "NILESH GUPTA", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 26200.0, "registeredDate": "12/05/2024", "notes": "Accounts: SA-269"}, {"clientId": "CL-0280", "name": "NILESH PARMAR", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 19600.0, "registeredDate": "12/05/2024", "notes": "Accounts: SA-379"}, {"clientId": "CL-0281", "name": "NIRAJ TEA", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 37200.0, "registeredDate": "03/06/2024", "notes": "Accounts: SA-453"}, {"clientId": "CL-0282", "name": "NIRMAL MURMU", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 11100.0, "registeredDate": "13/07/2026", "notes": "Accounts: SA-483"}, {"clientId": "CL-0283", "name": "NISHA S SINGH", "phone": "9322839456", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 274500.0, "registeredDate": "07/05/2025", "notes": "Accounts: SA-484"}, {"clientId": "CL-0284", "name": "NOORU JAHAN SHAIKH", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 1020.0, "registeredDate": "02/06/2026", "notes": "Accounts: SA-486"}, {"clientId": "CL-0285", "name": "NUSRAT SHAH", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 0.0, "registeredDate": "NOT STARTE", "notes": "Accounts: SA-489"}, {"clientId": "CL-0286", "name": "PADAM SINGH", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 39500.0, "registeredDate": "01/02/2024", "notes": "Accounts: SA-78"}, {"clientId": "CL-0287", "name": "PADAMCHARAN SAHU", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 0.0, "registeredDate": "NOT STARTE", "notes": "Accounts: SA-491"}, {"clientId": "CL-0288", "name": "PANKAJ JAISWAL", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 0.0, "registeredDate": "NOT STARTE", "notes": "Accounts: SA-494"}, {"clientId": "CL-0289", "name": "PANKAJ VERMA", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": -2700.0, "registeredDate": "01/07/2024", "notes": "Accounts: SA-502"}, {"clientId": "CL-0290", "name": "PARAS BHANUSHALI", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 141000.0, "registeredDate": "01/12/2024", "notes": "Accounts: SA-273"}, {"clientId": "CL-0291", "name": "PAYAL MORE", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 2500.0, "registeredDate": "03/07/2024", "notes": "Accounts: SA-371"}, {"clientId": "CL-0292", "name": "PHOOLCHAND PAN", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 3, "totalBalance": 456500.0, "registeredDate": "15/03/2024", "notes": "Accounts: SA-289, SA-373, SA-498"}, {"clientId": "CL-0293", "name": "PINKEY DEVI", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 19200.0, "registeredDate": "22/06/2026", "notes": "Accounts: SA-501"}, {"clientId": "CL-0294", "name": "POOLKUMARI PASWAN", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 0.0, "registeredDate": "NOT STARTE", "notes": "Accounts: SA-503"}, {"clientId": "CL-0295", "name": "POOLSUN SHAH", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 0.0, "registeredDate": "NOT STARTE", "notes": "Accounts: SA-506"}, {"clientId": "CL-0296", "name": "PRACHI THORAT", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 0.0, "registeredDate": "NOT STARTE", "notes": "Accounts: SA-508"}, {"clientId": "CL-0297", "name": "PRADEEP GUPTA", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 96000.0, "registeredDate": "22/01/2025", "notes": "Accounts: SA-336"}, {"clientId": "CL-0298", "name": "PRADIP DUBEY", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 2, "totalBalance": 57600.0, "registeredDate": "03/02/2024", "notes": "Accounts: SA-119, SA-364"}, {"clientId": "CL-0299", "name": "PRADIP SINGH", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 200.0, "registeredDate": "02/02/2024", "notes": "Accounts: SA-110"}, {"clientId": "CL-0300", "name": "PRAKASH CHAVAN", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 15800.0, "registeredDate": "01/07/2024", "notes": "Accounts: SA-505"}, {"clientId": "CL-0301", "name": "PRAKASH PANDEY", "phone": "9702631472", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 29500.0, "registeredDate": "21/10/2025", "notes": "Accounts: SA-351"}, {"clientId": "CL-0302", "name": "PRAKASH SALUNKHE", "phone": "9833995798", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 20200.0, "registeredDate": "15/06/2024", "notes": "Accounts: SA-383"}, {"clientId": "CL-0303", "name": "PRAKSH PANDEY", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 17900.0, "registeredDate": "01/07/2026", "notes": "Accounts: SA-512"}, {"clientId": "CL-0304", "name": "PRAMOD SAROJ", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 0.0, "registeredDate": "NOT STARTE", "notes": "Accounts: SA-516"}, {"clientId": "CL-0305", "name": "PRATAP DABELI", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 0.0, "registeredDate": "08/02/2024", "notes": "Accounts: SA-131"}, {"clientId": "CL-0306", "name": "PRATIMA PANDEY", "phone": "9892899141", "agent": "PP", "status": "ACTIVE", "totalAccounts": 3, "totalBalance": 292000.0, "registeredDate": "23/01/2024", "notes": "Accounts: SA-9, SA-368, SA-517"}, {"clientId": "CL-0307", "name": "PRAVEEN GUPTA", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 2, "totalBalance": 30000.0, "registeredDate": "NOT STARTE", "notes": "Accounts: SA-292, SA-352"}, {"clientId": "CL-0308", "name": "PRAVIN GALPHADE", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 26000.0, "registeredDate": "11/06/2024", "notes": "Accounts: SA-396"}, {"clientId": "CL-0309", "name": "PRAVIN GUPTA", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 362000.0, "registeredDate": "01/04/2024", "notes": "Accounts: SA-319"}, {"clientId": "CL-0310", "name": "PREETI RAJU KAMBLE", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 0.0, "registeredDate": "NOT STARTE", "notes": "Accounts: SA-520"}, {"clientId": "CL-0311", "name": "PREMA GAUDA", "phone": "8879800750", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 2000.0, "registeredDate": "02/10/2024", "notes": "Accounts: SA-398"}, {"clientId": "CL-0312", "name": "PREMRISHI SINGH", "phone": "9323002244", "agent": "PP", "status": "ACTIVE", "totalAccounts": 3, "totalBalance": 430500.0, "registeredDate": "20/06/2024", "notes": "Accounts: SA-290, SA-390, SA-521"}, {"clientId": "CL-0313", "name": "PRINT HUB", "phone": "9892901211", "agent": "PP", "status": "ACTIVE", "totalAccounts": 2, "totalBalance": 228000.0, "registeredDate": "04/08/2025", "notes": "Accounts: SA-380, SA-522"}, {"clientId": "CL-0314", "name": "PRITEE RAJGOR", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 25900.0, "registeredDate": "23/02/2026", "notes": "Accounts: SA-525"}, {"clientId": "CL-0315", "name": "PRIYA SINGH", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": -2200.0, "registeredDate": "01/02/2024", "notes": "Accounts: SA-81"}, {"clientId": "CL-0316", "name": "PRIYANKA KEVAT", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 0.0, "registeredDate": "NOT STARTE", "notes": "Accounts: SA-526"}, {"clientId": "CL-0317", "name": "PRIYANKA TIWARI", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 600.0, "registeredDate": "15/06/2026", "notes": "Accounts: SA-528"}, {"clientId": "CL-0318", "name": "PUNIT JAIN", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 2200.0, "registeredDate": "20/09/2026", "notes": "Accounts: SA-530"}, {"clientId": "CL-0319", "name": "PUSHPA MAM", "phone": "9892899141", "agent": "PP", "status": "ACTIVE", "totalAccounts": 2, "totalBalance": 34500.0, "registeredDate": "16/06/2025", "notes": "Accounts: SA-360, SA-532"}, {"clientId": "CL-0320", "name": "PUTLA CHAUGULE", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 900.0, "registeredDate": "02/06/2026", "notes": "Accounts: SA-533"}, {"clientId": "CL-0321", "name": "RABIYA APPA", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 24500.0, "registeredDate": "17/02/2025", "notes": "Accounts: SA-362"}, {"clientId": "CL-0322", "name": "RAGHUBAR T. GUPTA", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 184000.0, "registeredDate": "01/05/2026", "notes": "Accounts: SA-536"}, {"clientId": "CL-0323", "name": "RAHIM BHAI", "phone": "9820535446", "agent": "PP", "status": "ACTIVE", "totalAccounts": 2, "totalBalance": 140000.0, "registeredDate": "01/09/2024", "notes": "Accounts: SA-374, SA-537"}, {"clientId": "CL-0324", "name": "RAHISUN NISHA", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 0.0, "registeredDate": "NOT STARTE", "notes": "Accounts: SA-540"}, {"clientId": "CL-0325", "name": "RAHUL DUBEY", "phone": "9169403606", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 1000.0, "registeredDate": "05/02/2025", "notes": "Accounts: SA-409"}, {"clientId": "CL-0326", "name": "RAHUL JAIN", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 127000.0, "registeredDate": "27/06/2026", "notes": "Accounts: SA-543"}, {"clientId": "CL-0327", "name": "RAJENDRA BIKE", "phone": "9892697965", "agent": "PP", "status": "ACTIVE", "totalAccounts": 2, "totalBalance": 133800.0, "registeredDate": "01/01/2025", "notes": "Accounts: SA-365, SA-544"}, {"clientId": "CL-0328", "name": "RAJENDRA JAISWAL", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 0.0, "registeredDate": "NOT STARTE", "notes": "Accounts: SA-548"}, {"clientId": "CL-0329", "name": "RAJENDRA JOSHI", "phone": "9322005017", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 198000.0, "registeredDate": "01/10/2025", "notes": "Accounts: SA-567"}, {"clientId": "CL-0330", "name": "RAJESH GUPTA", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 600.0, "registeredDate": "21/02/2024", "notes": "Accounts: SA-195"}, {"clientId": "CL-0331", "name": "RAJESH KAPDA", "phone": "9172820133", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 13500.0, "registeredDate": "01/11/2025", "notes": "Accounts: SA-392"}, {"clientId": "CL-0332", "name": "RAJESH MADYE", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 12000.0, "registeredDate": "18/06/2025", "notes": "Accounts: SA-388"}, {"clientId": "CL-0333", "name": "RAJESH TIWARI", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 13200.0, "registeredDate": "22/06/2026", "notes": "Accounts: SA-550"}, {"clientId": "CL-0334", "name": "RAJJAK BHAI", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 27200.0, "registeredDate": "10/01/2026", "notes": "Accounts: SA-553"}, {"clientId": "CL-0335", "name": "RAJKUMAR JAISWAL", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 0.0, "registeredDate": "23/01/2024", "notes": "Accounts: SA-12"}, {"clientId": "CL-0336", "name": "RAJKUMAR JAISWAL-2", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 0.0, "registeredDate": "01/04/2024", "notes": "Accounts: SA-323"}, {"clientId": "CL-0337", "name": "RAJKUMARI KANOJIYA", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 0.0, "registeredDate": "NOT STARTE", "notes": "Accounts: SA-558"}, {"clientId": "CL-0338", "name": "RAKESH KUMAR MEHTA", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 0.0, "registeredDate": "NOT STARTE", "notes": "Accounts: SA-561"}, {"clientId": "CL-0339", "name": "RAKESH SHIVSWAR", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 0.0, "registeredDate": "NOT STARTE", "notes": "Accounts: SA-563"}, {"clientId": "CL-0340", "name": "RAKESH TIWARI", "phone": "9119959729", "agent": "PP", "status": "ACTIVE", "totalAccounts": 3, "totalBalance": 348000.0, "registeredDate": "05/10/2024", "notes": "Accounts: SA-375, SA-410, SA-565"}, {"clientId": "CL-0341", "name": "RAMASUDDHAM MAHUKAR", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 0.0, "registeredDate": "NOT STARTE", "notes": "Accounts: SA-568"}, {"clientId": "CL-0342", "name": "RAMBABU", "phone": "9752774668", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 42600.0, "registeredDate": "03/09/2025", "notes": "Accounts: SA-569"}, {"clientId": "CL-0343", "name": "RAMESH SINGH", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": -300.0, "registeredDate": "10/02/2024", "notes": "Accounts: SA-138"}, {"clientId": "CL-0344", "name": "RANI AGRAHARI", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 87900.0, "registeredDate": "16/01/2026", "notes": "Accounts: SA-570"}, {"clientId": "CL-0345", "name": "RANJANA SHELAR", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 400.0, "registeredDate": "01/06/2026", "notes": "Accounts: SA-571"}, {"clientId": "CL-0346", "name": "RATAN TATTOO", "phone": "9821179035", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 12300.0, "registeredDate": "01/12/2024", "notes": "Accounts: SA-573"}, {"clientId": "CL-0347", "name": "RAVEENA JALORA", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 9300.0, "registeredDate": "01/10/2026", "notes": "Accounts: SA-574"}, {"clientId": "CL-0348", "name": "RAVI GAIKWAD", "phone": "9769847341", "agent": "PP", "status": "ACTIVE", "totalAccounts": 3, "totalBalance": 207400.0, "registeredDate": "01/02/2024", "notes": "Accounts: SA-85, SA-417, SA-577"}, {"clientId": "CL-0349", "name": "RESHMA SABBIR SHAIKH", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 0.0, "registeredDate": "NOT STARTE", "notes": "Accounts: SA-579"}, {"clientId": "CL-0350", "name": "RISHIKESH [ VEER MEDICAL ]", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 2500.0, "registeredDate": "28/04/2026", "notes": "Accounts: SA-582"}, {"clientId": "CL-0351", "name": "RITESH HAZARI", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 19700.0, "registeredDate": "18/04/2026", "notes": "Accounts: SA-580"}, {"clientId": "CL-0352", "name": "ROMI SINGH", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 2, "totalBalance": 278000.0, "registeredDate": "15/06/2026", "notes": "Accounts: SA-583, SA-584"}, {"clientId": "CL-0353", "name": "ROSHAN MANIHAR", "phone": "9819100222", "agent": "PP", "status": "ACTIVE", "totalAccounts": 4, "totalBalance": 722700.0, "registeredDate": "16/02/2025", "notes": "Accounts: SA-421, SA-422, SA-428, SA-585"}, {"clientId": "CL-0354", "name": "ROSHAN MORE", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 2200.0, "registeredDate": "03/07/2024", "notes": "Accounts: SA-425"}, {"clientId": "CL-0355", "name": "RUBI BANU SHAIKH", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 4330.0, "registeredDate": "01/06/2026", "notes": "Accounts: SA-586"}, {"clientId": "CL-0356", "name": "RUDRA A.SHUKLA", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 30500.0, "registeredDate": "10/09/2026", "notes": "Accounts: SA-587"}, {"clientId": "CL-0357", "name": "SABA SHAIKH", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 0.0, "registeredDate": "NOT STARTE", "notes": "Accounts: SA-588"}, {"clientId": "CL-0358", "name": "SABANA", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 24300.0, "registeredDate": "08/01/2026", "notes": "Accounts: SA-590"}, {"clientId": "CL-0359", "name": "SABHA MEHBOOB", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 0.0, "registeredDate": "NOT STARTE", "notes": "Accounts: SA-591"}, {"clientId": "CL-0360", "name": "SABNAM FIROJ", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 0.0, "registeredDate": "NOT STARTE", "notes": "Accounts: SA-592"}, {"clientId": "CL-0361", "name": "SABNAM KHAN", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 2, "totalBalance": 44200.0, "registeredDate": "14/03/2026", "notes": "Accounts: SA-436, SA-593"}, {"clientId": "CL-0362", "name": "SABRIN BANU ANSARI", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 0.0, "registeredDate": "NOT STARTE", "notes": "Accounts: SA-594"}, {"clientId": "CL-0363", "name": "SACHIN KAMBLE", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 0.0, "registeredDate": "28/01/2026", "notes": "Accounts: SA-438"}, {"clientId": "CL-0364", "name": "SADIK SHAIKH", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 7100.0, "registeredDate": "18/09/2024", "notes": "Accounts: SA-433"}, {"clientId": "CL-0365", "name": "SAHIL ANSARI", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 2200.0, "registeredDate": "10/01/2026", "notes": "Accounts: SA-595"}, {"clientId": "CL-0366", "name": "SAHIL CHOUDHARY", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 267200.0, "registeredDate": "01/05/2024", "notes": "Accounts: SA-342"}, {"clientId": "CL-0367", "name": "SAHIN J NAIK", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 26500.0, "registeredDate": "04/01/2026", "notes": "Accounts: SA-596"}, {"clientId": "CL-0368", "name": "SAISH MAHAJAN", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 48000.0, "registeredDate": "26/02/2025", "notes": "Accounts: SA-346"}, {"clientId": "CL-0369", "name": "SAJEEDA KHATUN", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 0.0, "registeredDate": "01/06/2026", "notes": "Accounts: SA-597"}, {"clientId": "CL-0370", "name": "SAKIL KHAN", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 2, "totalBalance": 21400.0, "registeredDate": "10/02/2024", "notes": "Accounts: SA-144, SA-598"}, {"clientId": "CL-0371", "name": "SAKSHI SINGH", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 2, "totalBalance": 188000.0, "registeredDate": "29/01/2024", "notes": "Accounts: SA-37, SA-376"}, {"clientId": "CL-0372", "name": "SALAHUDDIN", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 2, "totalBalance": 800.0, "registeredDate": "30/01/2024", "notes": "Accounts: SA-64, SA-444"}, {"clientId": "CL-0373", "name": "SALAHUDDIN KELA", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 3, "totalBalance": 150260.0, "registeredDate": "26/03/2024", "notes": "Accounts: SA-331, SA-413, SA-445"}, {"clientId": "CL-0374", "name": "SAMA BANU ALI SHAH", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 0.0, "registeredDate": "NOT STARTE", "notes": "Accounts: SA-599"}, {"clientId": "CL-0375", "name": "SAMAD.A.HUSSAIN", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 2800.0, "registeredDate": "07/06/2026", "notes": "Accounts: SA-600"}, {"clientId": "CL-0376", "name": "SAMEER (RAVI)", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 8800.0, "registeredDate": "02/10/2024", "notes": "Accounts: SA-454"}, {"clientId": "CL-0377", "name": "SAMEER BHANUSHALI", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 11000.0, "registeredDate": "21/10/2026", "notes": "Accounts: SA-601"}, {"clientId": "CL-0378", "name": "SAMIRA MUMTAJ", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 2000.0, "registeredDate": "19/06/2026", "notes": "Accounts: SA-602"}, {"clientId": "CL-0379", "name": "SAMPAT ADSUL", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 0.0, "registeredDate": "12/02/2024", "notes": "Accounts: SA-163"}, {"clientId": "CL-0380", "name": "SAMREEN SHAIKH", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 2300.0, "registeredDate": "09/08/2025", "notes": "Accounts: SA-450"}, {"clientId": "CL-0381", "name": "SANDIP CHANDIKAR", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 9000.0, "registeredDate": "11/06/2024", "notes": "Accounts: SA-458"}, {"clientId": "CL-0382", "name": "SANDIP JAISWAL", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 37200.0, "registeredDate": "24/12/2025", "notes": "Accounts: SA-603"}, {"clientId": "CL-0383", "name": "SANJAY  THAKOR", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 53900.0, "registeredDate": "18/01/2026", "notes": "Accounts: SA-604"}, {"clientId": "CL-0384", "name": "SANJAY SALOON", "phone": "9167303621", "agent": "PP", "status": "ACTIVE", "totalAccounts": 3, "totalBalance": 45400.0, "registeredDate": "01/03/2024", "notes": "Accounts: SA-332, SA-464, SA-605"}, {"clientId": "CL-0385", "name": "SANKET DHANWAT", "phone": "9702711720", "agent": "PP", "status": "ACTIVE", "totalAccounts": 2, "totalBalance": 32600.0, "registeredDate": "15/10/2025", "notes": "Accounts: SA-465, SA-606"}, {"clientId": "CL-0386", "name": "SANTOSH SINGH", "phone": "8779432266", "agent": "PP", "status": "ACTIVE", "totalAccounts": 2, "totalBalance": 75900.0, "registeredDate": "01/09/2024", "notes": "Accounts: SA-401, SA-607"}, {"clientId": "CL-0387", "name": "SANTOSH TIWARI", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 0.0, "registeredDate": "29/01/2024", "notes": "Accounts: SA-41"}, {"clientId": "CL-0388", "name": "SANTOSH TIWARI (2)", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 5200.0, "registeredDate": "28/02/2024", "notes": "Accounts: SA-221"}, {"clientId": "CL-0389", "name": "SAPNA R JOSHI", "phone": "9027681811", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 198000.0, "registeredDate": "01/09/2025", "notes": "Accounts: SA-612"}, {"clientId": "CL-0390", "name": "SARUKH KAPDA", "phone": "9222222995", "agent": "PP", "status": "ACTIVE", "totalAccounts": 2, "totalBalance": 37500.0, "registeredDate": "14/06/2024", "notes": "Accounts: SA-366, SA-608"}, {"clientId": "CL-0391", "name": "SARUKH SALOON", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 7000.0, "registeredDate": "04/02/2025", "notes": "Accounts: SA-407"}, {"clientId": "CL-0392", "name": "SARVESH GUPTA", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 30700.0, "registeredDate": "11/02/2024", "notes": "Accounts: SA-150"}, {"clientId": "CL-0393", "name": "SASHI MAHARANA", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 620.0, "registeredDate": "04/06/2026", "notes": "Accounts: SA-609"}, {"clientId": "CL-0394", "name": "SATHAYM MISRA", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 30600.0, "registeredDate": "01/06/2026", "notes": "Accounts: SA-610"}, {"clientId": "CL-0395", "name": "SATISH RAJBHAR", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 0.0, "registeredDate": "NOT STARTE", "notes": "Accounts: SA-611"}, {"clientId": "CL-0396", "name": "SATYAM MISHRA", "phone": "9324345396", "agent": "PP", "status": "ACTIVE", "totalAccounts": 2, "totalBalance": 156400.0, "registeredDate": "10/05/2024", "notes": "Accounts: SA-356, SA-429"}, {"clientId": "CL-0397", "name": "SAVITA BHANDARE", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 0.0, "registeredDate": "NOT STARTE", "notes": "Accounts: SA-613"}, {"clientId": "CL-0398", "name": "SAYEDA .M.I .SAYYED", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 2300.0, "registeredDate": "09/05/2026", "notes": "Accounts: SA-589"}, {"clientId": "CL-0399", "name": "SAYEDA.M.I.SAYYED", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 17600.0, "registeredDate": "09/05/2026", "notes": "Accounts: SA-614"}, {"clientId": "CL-0400", "name": "SAYYED WAJID", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 1200.0, "registeredDate": "15/11/2025", "notes": "Accounts: SA-476"}, {"clientId": "CL-0401", "name": "SEEMA YADAV", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 9000.0, "registeredDate": "01/10/2026", "notes": "Accounts: SA-615"}, {"clientId": "CL-0402", "name": "SEETA SINGH", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 2, "totalBalance": 42600.0, "registeredDate": "01/02/2024", "notes": "Accounts: SA-88, SA-616"}, {"clientId": "CL-0403", "name": "SEHRA BANU SHAH", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 0.0, "registeredDate": "NOT STARTE", "notes": "Accounts: SA-617"}, {"clientId": "CL-0404", "name": "SEHRANA KHATUN", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 0.0, "registeredDate": "NOT STARTE", "notes": "Accounts: SA-618"}, {"clientId": "CL-0405", "name": "SHABBIR KHAN RETI", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 3, "totalBalance": 448500.0, "registeredDate": "12/05/2024", "notes": "Accounts: SA-353, SA-467, SA-619"}, {"clientId": "CL-0406", "name": "SHADIYA NISHA", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 0.0, "registeredDate": "NOT STARTE", "notes": "Accounts: SA-620"}, {"clientId": "CL-0407", "name": "SHAHBAZ CHAIR", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 127500.0, "registeredDate": "01/06/2024", "notes": "Accounts: SA-381"}, {"clientId": "CL-0408", "name": "SHAHNAJ MULA", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 0.0, "registeredDate": "NOT STARTE", "notes": "Accounts: SA-621"}, {"clientId": "CL-0409", "name": "SHAIBAAZ J SHAIKH", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 7300.0, "registeredDate": "06/02/2025", "notes": "Accounts: SA-384"}, {"clientId": "CL-0410", "name": "SHAKEELA SHAH", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 48000.0, "registeredDate": "28/07/2026", "notes": "Accounts: SA-622"}, {"clientId": "CL-0411", "name": "SHAKSHI SINGH", "phone": "9820484373", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 28000.0, "registeredDate": "01/10/2025", "notes": "Accounts: SA-480"}, {"clientId": "CL-0412", "name": "SHAKUNTALA", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 0.0, "registeredDate": "13/02/2024", "notes": "Accounts: SA-172"}, {"clientId": "CL-0413", "name": "SHAMSUDDIN SHAIKH", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 0.0, "registeredDate": "19/05/2024", "notes": "Accounts: SA-393"}, {"clientId": "CL-0414", "name": "SHANKAR (WIND)", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 96000.0, "registeredDate": "22/09/2025", "notes": "Accounts: SA-623"}, {"clientId": "CL-0415", "name": "SHANKAR BHANDARE", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 0.0, "registeredDate": "NOT STARTE", "notes": "Accounts: SA-624"}, {"clientId": "CL-0416", "name": "SHANSHOVATI KAMBLE", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 0.0, "registeredDate": "NOT STARTE", "notes": "Accounts: SA-625"}, {"clientId": "CL-0417", "name": "SHANTILAL BHANUSHALI", "phone": "9004800312", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 11600.0, "registeredDate": "06/07/2024", "notes": "Accounts: SA-481"}, {"clientId": "CL-0418", "name": "SHARAD SHUKLA", "phone": "9892686565", "agent": "PP", "status": "ACTIVE", "totalAccounts": 3, "totalBalance": 157500.0, "registeredDate": "04/02/2025", "notes": "Accounts: SA-482, SA-541, SA-626"}, {"clientId": "CL-0419", "name": "SHASHIKANT SHETTY", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 2, "totalBalance": 31850.0, "registeredDate": "02/04/2025", "notes": "Accounts: SA-423, SA-627"}, {"clientId": "CL-0420", "name": "SHASHIKANT SHETTY 2", "phone": "9867839585", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 51800.0, "registeredDate": "16/08/2025", "notes": "Accounts: SA-487"}, {"clientId": "CL-0421", "name": "SHIVAM KHARWAR", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 5100.0, "registeredDate": "06/03/2024", "notes": "Accounts: SA-282"}, {"clientId": "CL-0422", "name": "SHIVDHANI VERMA", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 5200.0, "registeredDate": "01/08/2025", "notes": "Accounts: SA-430"}, {"clientId": "CL-0423", "name": "SHIVKRUPA", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 0.0, "registeredDate": "23/01/2024", "notes": "Accounts: SA-17"}, {"clientId": "CL-0424", "name": "SHIVRAJ SOLANKI", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 63700.0, "registeredDate": "01/11/2024", "notes": "Accounts: SA-459"}, {"clientId": "CL-0425", "name": "SHIVSHANKAR GUPTA", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 482000.0, "registeredDate": "18/07/2024", "notes": "Accounts: SA-451"}, {"clientId": "CL-0426", "name": "SHIVSHANKAR MISHRA", "phone": "9920898291", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 600.0, "registeredDate": "22/09/2024", "notes": "Accounts: SA-495"}, {"clientId": "CL-0427", "name": "SHOBHANATH YADAV", "phone": "9969377255", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 138000.0, "registeredDate": "30/03/2025", "notes": "Accounts: SA-440"}, {"clientId": "CL-0428", "name": "SHOIBH CHAUDHARY KHERANI", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 2, "totalBalance": 139500.0, "registeredDate": "01/05/2025", "notes": "Accounts: SA-402, SA-460"}, {"clientId": "CL-0429", "name": "SHRI PRAKASH PANDEY", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 76500.0, "registeredDate": "01/06/2026", "notes": "Accounts: SA-628"}, {"clientId": "CL-0430", "name": "SHRIPRAKASH PANDEY", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 190500.0, "registeredDate": "15/04/2024", "notes": "Accounts: SA-385"}, {"clientId": "CL-0431", "name": "SHUBHAM PATIL", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 183000.0, "registeredDate": "11/07/2025", "notes": "Accounts: SA-478"}, {"clientId": "CL-0432", "name": "SHUKLA BAKERY", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 7950.0, "registeredDate": "02/03/2024", "notes": "Accounts: SA-258"}, {"clientId": "CL-0433", "name": "SIDDHARTH SONKAMBLE", "phone": "9768442775", "agent": "PP", "status": "ACTIVE", "totalAccounts": 2, "totalBalance": 62500.0, "registeredDate": "26/01/2025", "notes": "Accounts: SA-455, SA-629"}, {"clientId": "CL-0434", "name": "SIDHANATH TIWARI", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 7400.0, "registeredDate": "01/04/2026", "notes": "Accounts: SA-630"}, {"clientId": "CL-0435", "name": "SIMA GUPTA", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 0.0, "registeredDate": "NOT STARTE", "notes": "Accounts: SA-631"}, {"clientId": "CL-0436", "name": "SIMRAN ANSARI", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 0.0, "registeredDate": "NOT STARTE", "notes": "Accounts: SA-632"}, {"clientId": "CL-0437", "name": "SITARUN NISHA", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 800.0, "registeredDate": "04/06/2026", "notes": "Accounts: SA-633"}, {"clientId": "CL-0438", "name": "SOHEB  KHAIRANI", "phone": "9706755259", "agent": "PP", "status": "ACTIVE", "totalAccounts": 3, "totalBalance": 287500.0, "registeredDate": "01/04/2026", "notes": "Accounts: SA-496, SA-499, SA-504"}, {"clientId": "CL-0439", "name": "SOHEB CHAUDHARY", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 11000.0, "registeredDate": "20/04/2025", "notes": "Accounts: SA-507"}, {"clientId": "CL-0440", "name": "SOHEB KHAIRANI", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 31000.0, "registeredDate": "01/10/2026", "notes": "Accounts: SA-634"}, {"clientId": "CL-0441", "name": "SOMNATH SINDHE", "phone": "9967348148", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 11300.0, "registeredDate": "10/03/2025", "notes": "Accounts: SA-492"}, {"clientId": "CL-0442", "name": "SONAM CHAUGULE", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 0.0, "registeredDate": "NOT STARTE", "notes": "Accounts: SA-635"}, {"clientId": "CL-0443", "name": "SONI SINGH", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 30600.0, "registeredDate": "26/01/2024", "notes": "Accounts: SA-35"}, {"clientId": "CL-0444", "name": "SONIYA PARLOUR", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 11100.0, "registeredDate": "01/06/2024", "notes": "Accounts: SA-513"}, {"clientId": "CL-0445", "name": "SOYEB CHOUDHARY", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 56250.0, "registeredDate": "23/01/2024", "notes": "Accounts: SA-20"}, {"clientId": "CL-0446", "name": "SRIPRAKASH PANDEY", "phone": "9969377255", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 198000.0, "registeredDate": "01/05/2025", "notes": "Accounts: SA-462"}, {"clientId": "CL-0447", "name": "SUBAN MEHBOOB", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 0.0, "registeredDate": "NOT STARTE", "notes": "Accounts: SA-636"}, {"clientId": "CL-0448", "name": "SUBHASH PRAJAPATI", "phone": "9594780447", "agent": "PP", "status": "ACTIVE", "totalAccounts": 2, "totalBalance": 60900.0, "registeredDate": "08/03/2025", "notes": "Accounts: SA-500, SA-637"}, {"clientId": "CL-0449", "name": "SUBHASH RETI", "phone": "9869958652", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 2000.0, "registeredDate": "01/06/2024", "notes": "Accounts: SA-518"}, {"clientId": "CL-0450", "name": "SUDAM SAHIL", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 31000.0, "registeredDate": "11/06/2024", "notes": "Accounts: SA-415"}, {"clientId": "CL-0451", "name": "SUDEER SHETTY", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 15500.0, "registeredDate": "18/01/2026", "notes": "Accounts: SA-468"}, {"clientId": "CL-0452", "name": "SUJAL SINGH", "phone": "9820484373", "agent": "PP", "status": "ACTIVE", "totalAccounts": 3, "totalBalance": 216000.0, "registeredDate": "29/01/2024", "notes": "Accounts: SA-47, SA-441, SA-509"}, {"clientId": "CL-0453", "name": "SULEMAN GYM", "phone": "9930570014", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 2000.0, "registeredDate": "09/01/2025", "notes": "Accounts: SA-523"}, {"clientId": "CL-0454", "name": "SUMIT KESARWANI", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 3, "totalBalance": 45600.0, "registeredDate": "07/05/2024", "notes": "Accounts: SA-357, SA-404, SA-405"}, {"clientId": "CL-0455", "name": "SUNIL DRYFRUIT", "phone": "8169485934", "agent": "PP", "status": "ACTIVE", "totalAccounts": 3, "totalBalance": 78700.0, "registeredDate": "12/05/2024", "notes": "Accounts: SA-386, SA-446, SA-638"}, {"clientId": "CL-0456", "name": "SUNIL MAHAVIR", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 70000.0, "registeredDate": "01/02/2024", "notes": "Accounts: SA-95"}, {"clientId": "CL-0457", "name": "SUNIL MAURYA MAHAVEER", "phone": "7977542392", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 73800.0, "registeredDate": "01/03/2025", "notes": "Accounts: SA-639"}, {"clientId": "CL-0458", "name": "SUNIL SHETTY", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 10000.0, "registeredDate": "08/08/2024", "notes": "Accounts: SA-531"}, {"clientId": "CL-0459", "name": "SUNITA GAIKWAD", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 0.0, "registeredDate": "NOT STARTE", "notes": "Accounts: SA-640"}, {"clientId": "CL-0460", "name": "SUNITA JAISWAL", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 1500.0, "registeredDate": "15/11/2025", "notes": "Accounts: SA-519"}, {"clientId": "CL-0461", "name": "SUNNY WAGH", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 25900.0, "registeredDate": "01/02/2026", "notes": "Accounts: SA-641"}, {"clientId": "CL-0462", "name": "SURAJ SHARAMA", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 6250.0, "registeredDate": "02/03/2024", "notes": "Accounts: SA-261"}, {"clientId": "CL-0463", "name": "SURAJ WAGH", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 17500.0, "registeredDate": "12/03/2026", "notes": "Accounts: SA-642"}, {"clientId": "CL-0464", "name": "SURENDRA  WAGH", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 32000.0, "registeredDate": "01/02/2026", "notes": "Accounts: SA-643"}, {"clientId": "CL-0465", "name": "SURENDRA C.A", "phone": "9867388754", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 177200.0, "registeredDate": "24/05/2024", "notes": "Accounts: SA-647"}, {"clientId": "CL-0466", "name": "SURENDRA GUPTA", "phone": "9833902335", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 13010.0, "registeredDate": "05/06/2024", "notes": "Accounts: SA-534"}, {"clientId": "CL-0467", "name": "SURESH SHINDE", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 11700.0, "registeredDate": "17/02/2026", "notes": "Accounts: SA-644"}, {"clientId": "CL-0468", "name": "SUSHMA R YADAV", "phone": "9594580418", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 42600.0, "registeredDate": "02/04/2025", "notes": "Accounts: SA-485"}, {"clientId": "CL-0469", "name": "SUYEB B KHAN", "phone": "9082028928", "agent": "PP", "status": "ACTIVE", "totalAccounts": 2, "totalBalance": 81600.0, "registeredDate": "23/05/2025", "notes": "Accounts: SA-447, SA-645"}, {"clientId": "CL-0470", "name": "SWAPNIL JOGDAND", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 2100.0, "registeredDate": "20/09/2024", "notes": "Accounts: SA-538"}, {"clientId": "CL-0471", "name": "SWARNI PATIL", "phone": "9920804543", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 183000.0, "registeredDate": "11/07/2025", "notes": "Accounts: SA-510"}, {"clientId": "CL-0472", "name": "SWATI BARGE", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 10800.0, "registeredDate": "01/06/2026", "notes": "Accounts: SA-646"}, {"clientId": "CL-0473", "name": "TABASSUM J KHAN T-ONE PARK", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 41800.0, "registeredDate": "11/01/2025", "notes": "Accounts: SA-434"}, {"clientId": "CL-0474", "name": "TABBASUM KHAN TONE PARK", "phone": "9920949096", "agent": "PP", "status": "ACTIVE", "totalAccounts": 2, "totalBalance": 88000.0, "registeredDate": "01/08/2025", "notes": "Accounts: SA-527, SA-648"}, {"clientId": "CL-0475", "name": "TAHI TAMATAR", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 5900.0, "registeredDate": "03/08/2026", "notes": "Accounts: SA-649"}, {"clientId": "CL-0476", "name": "TAHIR CHIRAGNAGAR", "phone": "9833972668", "agent": "PP", "status": "ACTIVE", "totalAccounts": 2, "totalBalance": 70200.0, "registeredDate": "21/03/2025", "notes": "Accounts: SA-469, SA-493"}, {"clientId": "CL-0477", "name": "TAHIR GHATKOPAR", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 46800.0, "registeredDate": "21/03/2025", "notes": "Accounts: SA-471"}, {"clientId": "CL-0478", "name": "TAHIR STATION", "phone": "9833972668", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 18000.0, "registeredDate": "15/09/2025", "notes": "Accounts: SA-497"}, {"clientId": "CL-0479", "name": "TAHIR TAMATAR", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 6100.0, "registeredDate": "01/09/2026", "notes": "Accounts: SA-650"}, {"clientId": "CL-0480", "name": "TARANUM NISHA", "phone": "", "agent": "CC", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 0.0, "registeredDate": "NOT STARTE", "notes": "Accounts: SA-651"}, {"clientId": "CL-0481", "name": "TASBIYA  KHAN", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 100.0, "registeredDate": "01/03/2026", "notes": "Accounts: SA-539"}, {"clientId": "CL-0482", "name": "TAUSIF", "phone": "9892946345", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 1300.0, "registeredDate": "24/01/2024", "notes": "Accounts: SA-30"}, {"clientId": "CL-0483", "name": "THAKUR V.P", "phone": "9920434303", "agent": "PP", "status": "ACTIVE", "totalAccounts": 2, "totalBalance": 52800.0, "registeredDate": "01/04/2025", "notes": "Accounts: SA-542, SA-652"}, {"clientId": "CL-0484", "name": "THAKUR VP", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 34300.0, "registeredDate": "05/03/2024", "notes": "Accounts: SA-275"}, {"clientId": "CL-0485", "name": "TOSIF MUTTON", "phone": "9892946345", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 1600.0, "registeredDate": "10/02/2024", "notes": "Accounts: SA-146"}, {"clientId": "CL-0486", "name": "TUFAIL AHMED", "phone": "9702971884", "agent": "PP", "status": "ACTIVE", "totalAccounts": 3, "totalBalance": 441500.0, "registeredDate": "03/06/2024", "notes": "Accounts: SA-448, SA-535, SA-654"}, {"clientId": "CL-0487", "name": "TULSIRAM SARODE", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 900.0, "registeredDate": "22/09/2025", "notes": "Accounts: SA-514"}, {"clientId": "CL-0488", "name": "UDAYRAJ YADAV", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 6100.0, "registeredDate": "05/07/2025", "notes": "Accounts: SA-545"}, {"clientId": "CL-0489", "name": "UMESH TEA", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 2, "totalBalance": 62900.0, "registeredDate": "07/02/2024", "notes": "Accounts: SA-123, SA-551"}, {"clientId": "CL-0490", "name": "VAIKUNTA NAYAK", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 10600.0, "registeredDate": "04/08/2025", "notes": "Accounts: SA-549"}, {"clientId": "CL-0491", "name": "VAISHALI BHANUSHALI", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 9100.0, "registeredDate": "13/07/2025", "notes": "Accounts: SA-655"}, {"clientId": "CL-0492", "name": "VANDANA .R.GUPTA", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 17000.0, "registeredDate": "15/05/2026", "notes": "Accounts: SA-656"}, {"clientId": "CL-0493", "name": "VANDANA TAMTKAR", "phone": "8454087161", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 5600.0, "registeredDate": "01/06/2024", "notes": "Accounts: SA-554"}, {"clientId": "CL-0494", "name": "VASANT HOTEL", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 2, "totalBalance": 12400.0, "registeredDate": "03/06/2024", "notes": "Accounts: SA-559, SA-562"}, {"clientId": "CL-0495", "name": "VEER MEDICAL", "phone": "9773789653", "agent": "PP", "status": "ACTIVE", "totalAccounts": 2, "totalBalance": 258500.0, "registeredDate": "01/02/2025", "notes": "Accounts: SA-555, SA-556"}, {"clientId": "CL-0496", "name": "VIDYA PATEL", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 9200.0, "registeredDate": "01/08/2026", "notes": "Accounts: SA-657"}, {"clientId": "CL-0497", "name": "VIJAY (POWAI)", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 400.0, "registeredDate": "22/02/2025", "notes": "Accounts: SA-566"}, {"clientId": "CL-0498", "name": "VIJAY JAISWAL", "phone": "9823674284", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 87500.0, "registeredDate": "03/09/2025", "notes": "Accounts: SA-546"}, {"clientId": "CL-0499", "name": "VIKKY YADAV", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 25400.0, "registeredDate": "01/08/2024", "notes": "Accounts: SA-431"}, {"clientId": "CL-0500", "name": "VIKRAM VADAPAV", "phone": "9920707449", "agent": "PP", "status": "ACTIVE", "totalAccounts": 2, "totalBalance": 145200.0, "registeredDate": "01/07/2025", "notes": "Accounts: SA-524, SA-658"}, {"clientId": "CL-0501", "name": "VIKRAM VP", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 63700.0, "registeredDate": "01/07/2024", "notes": "Accounts: SA-456"}, {"clientId": "CL-0502", "name": "VINAY TIWARI", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 574500.0, "registeredDate": "02/02/2024", "notes": "Accounts: SA-115"}, {"clientId": "CL-0503", "name": "VINOD PASWAN", "phone": "9892664075", "agent": "PP", "status": "ACTIVE", "totalAccounts": 3, "totalBalance": 140400.0, "registeredDate": "14/10/2024", "notes": "Accounts: SA-488, SA-572, SA-659"}, {"clientId": "CL-0504", "name": "VINOD SONI", "phone": "9867238932", "agent": "PP", "status": "ACTIVE", "totalAccounts": 2, "totalBalance": 64000.0, "registeredDate": "01/01/2025", "notes": "Accounts: SA-511, SA-660"}, {"clientId": "CL-0505", "name": "VINOD TAMATAR", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 61500.0, "registeredDate": "11/03/2026", "notes": "Accounts: SA-661"}, {"clientId": "CL-0506", "name": "VIRENDRA JADHAV", "phone": "9321443062", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 4500.0, "registeredDate": "29/01/2024", "notes": "Accounts: SA-50"}, {"clientId": "CL-0507", "name": "VISHAL GUPTA", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 0.0, "registeredDate": "25/02/2024", "notes": "Accounts: SA-202"}, {"clientId": "CL-0508", "name": "VISHAL PANDIT", "phone": "7506589864", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 13000.0, "registeredDate": "04/01/2026", "notes": "Accounts: SA-552"}, {"clientId": "CL-0509", "name": "VIVEK VERMA", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 3000.0, "registeredDate": "20/09/2024", "notes": "Accounts: SA-575"}, {"clientId": "CL-0510", "name": "ZAFAR SHAIKH", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 1300.0, "registeredDate": "05/01/2025", "notes": "Accounts: SA-578"}, {"clientId": "CL-0511", "name": "ZAHID ALI PLY", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 19300.0, "registeredDate": "01/01/2025", "notes": "Accounts: SA-515"}, {"clientId": "CL-0512", "name": "ZAKIR RETI", "phone": "", "agent": "PP", "status": "ACTIVE", "totalAccounts": 1, "totalBalance": 3100.0, "registeredDate": "01/01/2025", "notes": "Accounts: SA-581"}];
    const MOCK_ACCOUNTS_DATA = [{"row": 3, "accNo": "SA-1", "name": "AAGNNYA JAISWAL", "phone": "9833320541", "agent": "PP", "status": "CLOSED", "startDate": "01/09/2025", "deposited": 30000.0, "returned": 0.0, "netBalance": 30000.0, "dailyTarget": 100.0, "interest": 903.24}, {"row": 4, "accNo": "SA-2", "name": "ABDUL NAEEM", "phone": "8879824785", "agent": "PP", "status": "CLOSED", "startDate": "05/06/2024", "deposited": 33200.0, "returned": 0.0, "netBalance": 33200.0, "dailyTarget": 103.0, "interest": 1398.53}, {"row": 5, "accNo": "SA-3", "name": "AAGNNYA JAISWAL", "phone": "9833320541", "agent": "PP", "status": "LIVE", "startDate": "01/07/2026", "deposited": 13900.0, "returned": 0.0, "netBalance": 13900.0, "dailyTarget": 100.0, "interest": 205.31}, {"row": 6, "accNo": "SA-4", "name": "ANNA S", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "23/01/2024", "deposited": -72975.0, "returned": 0.0, "netBalance": -72975.0, "dailyTarget": 200.0, "interest": 0.0}, {"row": 7, "accNo": "SA-5", "name": "AALIYA M.S. KHAN", "phone": "9920949096", "agent": "PP", "status": "CLOSED", "startDate": "03/09/2025", "deposited": 58200.0, "returned": 0.0, "netBalance": 58200.0, "dailyTarget": 305.0, "interest": 1275.87}, {"row": 8, "accNo": "SA-6", "name": "ABDUL GANI", "phone": "9867831240", "agent": "PP", "status": "CLOSED", "startDate": "30/07/2025", "deposited": 44500.0, "returned": 0.0, "netBalance": 44500.0, "dailyTarget": 219.0, "interest": 981.24}, {"row": 9, "accNo": "SA-7", "name": "ABDUL SHAH", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "23/05/2024", "deposited": 72900.0, "returned": 0.0, "netBalance": 72900.0, "dailyTarget": 195.0, "interest": 2679.73}, {"row": 10, "accNo": "SA-8", "name": "AARADHYA TRIPATHI", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "01/09/2026", "deposited": 15400.0, "returned": 0.0, "netBalance": 15400.0, "dailyTarget": 200.0, "interest": 121.32}, {"row": 11, "accNo": "SA-9", "name": "PRATIMA PANDEY", "phone": "9892899141", "agent": "PP", "status": "CLOSED", "startDate": "23/01/2024", "deposited": -4000.0, "returned": 0.0, "netBalance": -4000.0, "dailyTarget": 500.0, "interest": 0.0}, {"row": 12, "accNo": "SA-10", "name": "ABDULLA SHAIKH", "phone": "", "agent": "CC", "status": "HOLD", "startDate": "02/06/2026", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 13, "accNo": "SA-11", "name": "AARUSH MISHRA", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "01/05/2026", "deposited": 40000.0, "returned": 0.0, "netBalance": 40000.0, "dailyTarget": 200.0, "interest": 858.58}, {"row": 14, "accNo": "SA-12", "name": "RAJKUMAR JAISWAL", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "23/01/2024", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 3438.0, "interest": 0.0}, {"row": 15, "accNo": "SA-13", "name": "ABDUL SHAH (GANI)", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "01/06/2025", "deposited": 34400.0, "returned": 0.0, "netBalance": 34400.0, "dailyTarget": 200.0, "interest": 589.27}, {"row": 16, "accNo": "SA-14", "name": "ABHAY SHUKLA", "phone": "9702615914", "agent": "PP", "status": "CLOSED", "startDate": "03/03/2025", "deposited": 17500.0, "returned": 0.0, "netBalance": 17500.0, "dailyTarget": 729.0, "interest": 10.0}, {"row": 17, "accNo": "SA-15", "name": "AJAY LOTTERY", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "22/05/2024", "deposited": 12600.0, "returned": 0.0, "netBalance": 12600.0, "dailyTarget": 200.0, "interest": 131.99}, {"row": 18, "accNo": "SA-16", "name": "AASMA BEGAM SHAH", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "01/06/2026", "deposited": 3000.0, "returned": 0.0, "netBalance": 3000.0, "dailyTarget": 158.0, "interest": 0.0}, {"row": 19, "accNo": "SA-17", "name": "SHIVKRUPA", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "23/01/2024", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 1442.0, "interest": 0.0}, {"row": 20, "accNo": "SA-18", "name": "ABHAY SHUKLA", "phone": "9702615914", "agent": "PP", "status": "CLOSED", "startDate": "01/01/2025", "deposited": 365000.0, "returned": 0.0, "netBalance": 365000.0, "dailyTarget": 1000.0, "interest": 13318.67}, {"row": 21, "accNo": "SA-19", "name": "ABBU JAFAR", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "01/06/2026", "deposited": 1000.0, "returned": 0.0, "netBalance": 1000.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 22, "accNo": "SA-20", "name": "SOYEB CHOUDHARY", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "23/01/2024", "deposited": 56250.0, "returned": 0.0, "netBalance": 56250.0, "dailyTarget": 1073.0, "interest": 1573.18}, {"row": 23, "accNo": "SA-21", "name": "AJEET PANDEY", "phone": "8850802254", "agent": "PP", "status": "CLOSED", "startDate": "01/05/2025", "deposited": 14400.0, "returned": 0.0, "netBalance": 14400.0, "dailyTarget": 100.0, "interest": 204.65}, {"row": 24, "accNo": "SA-22", "name": "AKBAR SHAIKH", "phone": "9146628427", "agent": "PP", "status": "CLOSED", "startDate": "18/07/2024", "deposited": 189500.0, "returned": 0.0, "netBalance": 189500.0, "dailyTarget": 537.0, "interest": 7255.94}, {"row": 25, "accNo": "SA-23", "name": "ABDUL NAEEM", "phone": "8879824785", "agent": "PP", "status": "LIVE", "startDate": "01/07/2025", "deposited": 43600.0, "returned": 0.0, "netBalance": 43600.0, "dailyTarget": 116.0, "interest": 2611.07}, {"row": 26, "accNo": "SA-24", "name": "DEV SINGH", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "24/01/2024", "deposited": 21800.0, "returned": 0.0, "netBalance": 21800.0, "dailyTarget": 200.0, "interest": 329.3}, {"row": 27, "accNo": "SA-25", "name": "AKASH MORE", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "11/07/2025", "deposited": 183000.0, "returned": 0.0, "netBalance": 183000.0, "dailyTarget": 500.0, "interest": 7535.91}, {"row": 28, "accNo": "SA-26", "name": "AKHTAR KURLA", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "01/01/2025", "deposited": 2500.0, "returned": 0.0, "netBalance": 2500.0, "dailyTarget": 500.0, "interest": 0.0}, {"row": 29, "accNo": "SA-27", "name": "ABHAY SHUKLA", "phone": "9702615914", "agent": "PP", "status": "LIVE", "startDate": "01/01/2026", "deposited": 304000.0, "returned": 0.0, "netBalance": 304000.0, "dailyTarget": 1000.0, "interest": 9065.76}, {"row": 30, "accNo": "SA-28", "name": "JITU BHANUSHALI", "phone": "", "agent": "PP", "status": "HOLD", "startDate": "24/01/2024", "deposited": 4000.0, "returned": 0.0, "netBalance": 4000.0, "dailyTarget": 1333.0, "interest": 0.0}, {"row": 31, "accNo": "SA-29", "name": "AFRIN .Y. PRINTER", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "26/07/2026", "deposited": 4100.0, "returned": 0.0, "netBalance": 4100.0, "dailyTarget": 100.0, "interest": 28.66}, {"row": 32, "accNo": "SA-30", "name": "TAUSIF", "phone": "9892946345", "agent": "PP", "status": "HOLD", "startDate": "24/01/2024", "deposited": 1300.0, "returned": 0.0, "netBalance": 1300.0, "dailyTarget": 650.0, "interest": 0.0}, {"row": 33, "accNo": "SA-31", "name": "AKRAM ELETRICITY", "phone": "9892550437", "agent": "PP", "status": "CLOSED", "startDate": "03/03/2025", "deposited": 24600.0, "returned": 0.0, "netBalance": 24600.0, "dailyTarget": 100.0, "interest": 627.27}, {"row": 34, "accNo": "SA-32", "name": "AKRAM ELETRICITY", "phone": "9892550437", "agent": "PP", "status": "CLOSED", "startDate": "21/10/2025", "deposited": 28400.0, "returned": 0.0, "netBalance": 28400.0, "dailyTarget": 100.0, "interest": 791.92}, {"row": 35, "accNo": "SA-33", "name": "ALI RAHBAR", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "01/01/2025", "deposited": 2500.0, "returned": 0.0, "netBalance": 2500.0, "dailyTarget": 500.0, "interest": 0.0}, {"row": 36, "accNo": "SA-34", "name": "AJAM BHAI", "phone": "8070939343", "agent": "PP", "status": "LIVE", "startDate": "20/10/2025", "deposited": 36400.0, "returned": 0.0, "netBalance": 36400.0, "dailyTarget": 101.0, "interest": 1447.86}, {"row": 37, "accNo": "SA-35", "name": "SONI SINGH", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "26/01/2024", "deposited": 30600.0, "returned": 0.0, "netBalance": 30600.0, "dailyTarget": 205.0, "interest": 635.94}, {"row": 38, "accNo": "SA-36", "name": "AJAY GOAD", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "03/06/2026", "deposited": 350.0, "returned": 0.0, "netBalance": 350.0, "dailyTarget": 88.0, "interest": 0.0}, {"row": 39, "accNo": "SA-37", "name": "SAKSHI SINGH", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "29/01/2024", "deposited": 73000.0, "returned": 0.0, "netBalance": 73000.0, "dailyTarget": 215.0, "interest": 2587.74}, {"row": 40, "accNo": "SA-38", "name": "AKSHAY BALLAL", "phone": "8097849928", "agent": "PP", "status": "HOLD", "startDate": "04/01/2026", "deposited": 2800.0, "returned": 0.0, "netBalance": 2800.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 41, "accNo": "SA-39", "name": "AKASH KADAM", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "01/11/2025", "deposited": 26300.0, "returned": 0.0, "netBalance": 26300.0, "dailyTarget": 100.0, "interest": 677.93}, {"row": 42, "accNo": "SA-40", "name": "ANUJ YADAV", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "13/05/2024", "deposited": 76200.0, "returned": 0.0, "netBalance": 76200.0, "dailyTarget": 201.0, "interest": 2946.37}, {"row": 43, "accNo": "SA-41", "name": "SANTOSH TIWARI", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "29/01/2024", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 144.0, "interest": 0.0}, {"row": 44, "accNo": "SA-42", "name": "AKBAR SHAIKH", "phone": "9146628427", "agent": "PP", "status": "CLOSED", "startDate": "01/08/2025", "deposited": 236500.0, "returned": 0.0, "netBalance": 236500.0, "dailyTarget": 500.0, "interest": 12175.45}, {"row": 45, "accNo": "SA-43", "name": "ALTAMAS   KHAN", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "NOT STARTE", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 46, "accNo": "SA-44", "name": "ALTAMASH", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "04/03/2024", "deposited": 76100.0, "returned": 0.0, "netBalance": 76100.0, "dailyTarget": 176.0, "interest": 4611.54}, {"row": 47, "accNo": "SA-45", "name": "AKRAM ELETRICITY", "phone": "9892550437", "agent": "PP", "status": "LIVE", "startDate": "01/08/2026", "deposited": 10800.0, "returned": 0.0, "netBalance": 10800.0, "dailyTarget": 100.0, "interest": 122.65}, {"row": 48, "accNo": "SA-46", "name": "ANURAG KESARWANI", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "22/05/2024", "deposited": 141000.0, "returned": 0.0, "netBalance": 141000.0, "dailyTarget": 502.0, "interest": 5536.11}, {"row": 49, "accNo": "SA-47", "name": "SUJAL SINGH", "phone": "9820484373", "agent": "PP", "status": "CLOSED", "startDate": "29/01/2024", "deposited": 73000.0, "returned": 0.0, "netBalance": 73000.0, "dailyTarget": 215.0, "interest": 2587.74}, {"row": 50, "accNo": "SA-48", "name": "AMIT SHUKLA", "phone": "9594780447", "agent": "PP", "status": "CLOSED", "startDate": "13/08/2024", "deposited": 36600.0, "returned": 0.0, "netBalance": 36600.0, "dailyTarget": 107.0, "interest": 1486.52}, {"row": 51, "accNo": "SA-49", "name": "ALIYA  KHAN", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "01/04/2026", "deposited": 69700.0, "returned": 0.0, "netBalance": 69700.0, "dailyTarget": 300.0, "interest": 1710.5}, {"row": 52, "accNo": "SA-50", "name": "VIRENDRA JADHAV", "phone": "9321443062", "agent": "PP", "status": "HOLD", "startDate": "29/01/2024", "deposited": 4500.0, "returned": 0.0, "netBalance": 4500.0, "dailyTarget": 563.0, "interest": 36.66}, {"row": 53, "accNo": "SA-51", "name": "ALFAJ KHAN (POP)", "phone": "9004288602", "agent": "PP", "status": "CLOSED", "startDate": "27/09/2025", "deposited": 392500.0, "returned": 0.0, "netBalance": 392500.0, "dailyTarget": 1000.0, "interest": 18721.46}, {"row": 54, "accNo": "SA-52", "name": "ALTAMAS KHAN", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "01/03/2026", "deposited": 166300.0, "returned": 0.0, "netBalance": 166300.0, "dailyTarget": 642.0, "interest": 4661.53}, {"row": 55, "accNo": "SA-53", "name": "ARSHAD MANIYAR", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "15/04/2025", "deposited": 18600.0, "returned": 0.0, "netBalance": 18600.0, "dailyTarget": 172.0, "interest": 166.65}, {"row": 56, "accNo": "SA-54", "name": "ARUN PRIME", "phone": "8080008030", "agent": "PP", "status": "CLOSED", "startDate": "09/05/2024", "deposited": 177500.0, "returned": 0.0, "netBalance": 177500.0, "dailyTarget": 503.0, "interest": 6359.36}, {"row": 57, "accNo": "SA-55", "name": "BHAVESH SINGH", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "30/01/2024", "deposited": 400.0, "returned": 0.0, "netBalance": 400.0, "dailyTarget": 200.0, "interest": 242.64}, {"row": 58, "accNo": "SA-56", "name": "ALTAMASH CAKE SHOP", "phone": "9619948720", "agent": "PP", "status": "CLOSED", "startDate": "01/07/2025", "deposited": 11800.0, "returned": 0.0, "netBalance": 11800.0, "dailyTarget": 100.0, "interest": 99.99}, {"row": 59, "accNo": "SA-57", "name": "AMIT DUBEY", "phone": "9987031636", "agent": "PP", "status": "CLOSED", "startDate": "15/01/2025", "deposited": 73400.0, "returned": 0.0, "netBalance": 73400.0, "dailyTarget": 201.0, "interest": 2931.71}, {"row": 60, "accNo": "SA-58", "name": "AMIT DUBEY", "phone": "9987031636", "agent": "PP", "status": "LIVE", "startDate": "16/01/2026", "deposited": 61000.0, "returned": 0.0, "netBalance": 61000.0, "dailyTarget": 200.0, "interest": 2018.46}, {"row": 61, "accNo": "SA-59", "name": "HIRALAL IC-2", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "30/01/2024", "deposited": 34200.0, "returned": 0.0, "netBalance": 34200.0, "dailyTarget": 100.0, "interest": 1285.2}, {"row": 62, "accNo": "SA-60", "name": "ALTAMASH KHAN T-ONE PARK", "phone": "8779912220", "agent": "PP", "status": "CLOSED", "startDate": "01/08/2025", "deposited": 127200.0, "returned": 0.0, "netBalance": 127200.0, "dailyTarget": 600.0, "interest": 2571.74}, {"row": 63, "accNo": "SA-61", "name": "AMIT SHUKLA", "phone": "9594780447", "agent": "PP", "status": "CLOSED", "startDate": "14/08/2025", "deposited": 17100.0, "returned": 0.0, "netBalance": 17100.0, "dailyTarget": 100.0, "interest": 262.64}, {"row": 64, "accNo": "SA-62", "name": "AMIT SHUKLA", "phone": "9594780447", "agent": "PP", "status": "LIVE", "startDate": "01/02/2026", "deposited": 86700.0, "returned": 0.0, "netBalance": 86700.0, "dailyTarget": 300.0, "interest": 2707.73}, {"row": 65, "accNo": "SA-63", "name": "ASHOK RAVI", "phone": "9702908213", "agent": "PP", "status": "CLOSED", "startDate": "13/11/2024", "deposited": 59400.0, "returned": 0.0, "netBalance": 59400.0, "dailyTarget": 308.0, "interest": 1113.89}, {"row": 66, "accNo": "SA-64", "name": "SALAHUDDIN", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "30/01/2024", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 179.0, "interest": 0.0}, {"row": 67, "accNo": "SA-65", "name": "ANIL GOPAL", "phone": "", "agent": "PP", "status": "HOLD", "startDate": "NOT STARTE", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 68, "accNo": "SA-66", "name": "ANAM MA RESHAMA", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "NOT STARTE", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 69, "accNo": "SA-67", "name": "HARISH JOSHI", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "31/01/2024", "deposited": -5500.0, "returned": 0.0, "netBalance": -5500.0, "dailyTarget": 508.0, "interest": 0.0}, {"row": 70, "accNo": "SA-68", "name": "ANIL JAISWAL", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "01/02/2024", "deposited": 96000.0, "returned": 0.0, "netBalance": 96000.0, "dailyTarget": 305.0, "interest": 3651.63}, {"row": 71, "accNo": "SA-69", "name": "ANAND CHAURASIYA", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "NOT STARTE", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 72, "accNo": "SA-70", "name": "ASIFJAHAN KHAN T-ONE PARK", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "11/01/2025", "deposited": 101000.0, "returned": 0.0, "netBalance": 101000.0, "dailyTarget": 500.0, "interest": 1906.48}, {"row": 73, "accNo": "SA-71", "name": "AMIT SONI", "phone": "9820256765", "agent": "PP", "status": "CLOSED", "startDate": "16/09/2025", "deposited": 42700.0, "returned": 0.0, "netBalance": 42700.0, "dailyTarget": 100.0, "interest": 1985.13}, {"row": 74, "accNo": "SA-72", "name": "ARUN TIWARI", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "14/07/2024", "deposited": 3200.0, "returned": 0.0, "netBalance": 3200.0, "dailyTarget": 100.0, "interest": 11.33}, {"row": 75, "accNo": "SA-73", "name": "ANIL PASWAN", "phone": "9773612807", "agent": "PP", "status": "LIVE", "startDate": "01/10/2025", "deposited": 41100.0, "returned": 0.0, "netBalance": 41100.0, "dailyTarget": 100.0, "interest": 1839.15}, {"row": 76, "accNo": "SA-74", "name": "ANURAG KESARWANI", "phone": "", "agent": "PP", "status": "HOLD", "startDate": "NOT STARTE", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 77, "accNo": "SA-75", "name": "ARVIND BHANUSHALI", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "11/07/2024", "deposited": 40800.0, "returned": 0.0, "netBalance": 40800.0, "dailyTarget": 200.0, "interest": 773.26}, {"row": 78, "accNo": "SA-76", "name": "ANIRUDH", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "31/10/2026", "deposited": 5500.0, "returned": 0.0, "netBalance": 5500.0, "dailyTarget": 100.0, "interest": 3.33}, {"row": 79, "accNo": "SA-77", "name": "ANJALI PANDEY", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "03/07/2026", "deposited": 27800.0, "returned": 0.0, "netBalance": 27800.0, "dailyTarget": 203.0, "interest": 410.63}, {"row": 80, "accNo": "SA-78", "name": "PADAM SINGH", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "01/02/2024", "deposited": 39500.0, "returned": 0.0, "netBalance": 39500.0, "dailyTarget": 100.0, "interest": 1841.15}, {"row": 81, "accNo": "SA-79", "name": "ASHOK MAHARAJ", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "01/06/2024", "deposited": 19210.0, "returned": 0.0, "netBalance": 19210.0, "dailyTarget": 100.0, "interest": 527.48}, {"row": 82, "accNo": "SA-80", "name": "ANJANNA LONDE", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "NOT STARTE", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 83, "accNo": "SA-81", "name": "PRIYA SINGH", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "01/02/2024", "deposited": -2200.0, "returned": 0.0, "netBalance": -2200.0, "dailyTarget": 198.0, "interest": 0.0}, {"row": 84, "accNo": "SA-82", "name": "ANURAG KESARWANI", "phone": "", "agent": "PP", "status": "HOLD", "startDate": "03/05/2025", "deposited": 10000.0, "returned": 0.0, "netBalance": 10000.0, "dailyTarget": 500.0, "interest": 0.0}, {"row": 85, "accNo": "SA-83", "name": "ASHA DEVI", "phone": "8238377346", "agent": "PP", "status": "CLOSED", "startDate": "01/02/2025", "deposited": 322000.0, "returned": 0.0, "netBalance": 322000.0, "dailyTarget": 719.0, "interest": 13008.7}, {"row": 86, "accNo": "SA-84", "name": "ANNAY SHUKLA", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "07/03/2026", "deposited": 22900.0, "returned": 0.0, "netBalance": 22900.0, "dailyTarget": 105.0, "interest": 563.94}, {"row": 87, "accNo": "SA-85", "name": "RAVI GAIKWAD", "phone": "9769847341", "agent": "PP", "status": "CLOSED", "startDate": "01/02/2024", "deposited": 72000.0, "returned": 0.0, "netBalance": 72000.0, "dailyTarget": 200.0, "interest": 2659.73}, {"row": 88, "accNo": "SA-86", "name": "AVDESH FRUIT", "phone": "9326126764", "agent": "PP", "status": "CLOSED", "startDate": "01/05/2025", "deposited": 34300.0, "returned": 0.0, "netBalance": 34300.0, "dailyTarget": 100.0, "interest": 1241.88}, {"row": 89, "accNo": "SA-87", "name": "ANUJ YADAV", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "01/06/2025", "deposited": 67400.0, "returned": 0.0, "netBalance": 67400.0, "dailyTarget": 140.0, "interest": 4272.91}, {"row": 90, "accNo": "SA-88", "name": "SEETA SINGH", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "01/02/2024", "deposited": 39500.0, "returned": 0.0, "netBalance": 39500.0, "dailyTarget": 100.0, "interest": 1841.15}, {"row": 91, "accNo": "SA-89", "name": "ARUN PRIME", "phone": "8080008030", "agent": "PP", "status": "CLOSED", "startDate": "01/05/2025", "deposited": 182500.0, "returned": 0.0, "netBalance": 182500.0, "dailyTarget": 500.0, "interest": 6725.99}, {"row": 92, "accNo": "SA-90", "name": "AYANSH TIWARI", "phone": "9969425207", "agent": "PP", "status": "CLOSED", "startDate": "01/07/2025", "deposited": 73400.0, "returned": 0.0, "netBalance": 73400.0, "dailyTarget": 201.0, "interest": 2698.4}, {"row": 93, "accNo": "SA-91", "name": "ANWAR KHAN", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "01/08/2026", "deposited": 32400.0, "returned": 0.0, "netBalance": 32400.0, "dailyTarget": 300.0, "interest": 367.96}, {"row": 94, "accNo": "SA-92", "name": "AYYUB BHAI", "phone": "9892786150", "agent": "PP", "status": "HOLD", "startDate": "29/05/2024", "deposited": 17100.0, "returned": 0.0, "netBalance": 17100.0, "dailyTarget": 300.0, "interest": 71.99}, {"row": 95, "accNo": "SA-93", "name": "BABLU PASWAN", "phone": "9892664075", "agent": "PP", "status": "CLOSED", "startDate": "01/01/2025", "deposited": 44800.0, "returned": 0.0, "netBalance": 44800.0, "dailyTarget": 200.0, "interest": 1117.22}, {"row": 96, "accNo": "SA-94", "name": "BAPU MANE", "phone": "9987798326", "agent": "PP", "status": "CLOSED", "startDate": "08/05/2024", "deposited": 192500.0, "returned": 0.0, "netBalance": 192500.0, "dailyTarget": 500.0, "interest": 7662.57}, {"row": 97, "accNo": "SA-95", "name": "SUNIL MAHAVIR", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "01/02/2024", "deposited": 70000.0, "returned": 0.0, "netBalance": 70000.0, "dailyTarget": 211.0, "interest": 2777.06}, {"row": 98, "accNo": "SA-96", "name": "ASHA DEVI", "phone": "8238377346", "agent": "PP", "status": "CLOSED", "startDate": "01/02/2026", "deposited": 63000.0, "returned": 0.0, "netBalance": 63000.0, "dailyTarget": 500.0, "interest": 986.57}, {"row": 99, "accNo": "SA-97", "name": "ASHOK RAVI", "phone": "9702908213", "agent": "PP", "status": "CLOSED", "startDate": "01/06/2025", "deposited": 17700.0, "returned": 0.0, "netBalance": 17700.0, "dailyTarget": 300.0, "interest": 59.99}, {"row": 100, "accNo": "SA-98", "name": "ASLAM BATATA", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "02/02/2024", "deposited": -400.0, "returned": 0.0, "netBalance": -400.0, "dailyTarget": 200.0, "interest": 0.0}, {"row": 101, "accNo": "SA-99", "name": "ARTI MATZ", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "07/07/2026", "deposited": 13900.0, "returned": 0.0, "netBalance": 13900.0, "dailyTarget": 105.0, "interest": 205.31}, {"row": 102, "accNo": "SA-100", "name": "AZIZ BHAI", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "13/07/2024", "deposited": 7000.0, "returned": 0.0, "netBalance": 7000.0, "dailyTarget": 200.0, "interest": 16.0}, {"row": 103, "accNo": "SA-101", "name": "ASHOK CHAVAN", "phone": "8655471302", "agent": "PP", "status": "HOLD", "startDate": "01/12/2025", "deposited": 2100.0, "returned": 0.0, "netBalance": 2100.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 104, "accNo": "SA-102", "name": "ARUN PRIME", "phone": "8080008030", "agent": "PP", "status": "LIVE", "startDate": "01/05/2026", "deposited": 100000.0, "returned": 0.0, "netBalance": 100000.0, "dailyTarget": 500.0, "interest": 2146.45}, {"row": 105, "accNo": "SA-103", "name": "MANJI GOWDA", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "02/02/2024", "deposited": 2200.0, "returned": 0.0, "netBalance": 2200.0, "dailyTarget": 105.0, "interest": 13.33}, {"row": 106, "accNo": "SA-104", "name": "ARSHAD SHAIKH", "phone": "9892025521", "agent": "PP", "status": "CLOSED", "startDate": "18/09/2025", "deposited": 79400.0, "returned": 0.0, "netBalance": 79400.0, "dailyTarget": 191.0, "interest": 2811.05}, {"row": 107, "accNo": "SA-105", "name": "ASIFJAHAN KHAN TONE PARK", "phone": "9920949096", "agent": "PP", "status": "CLOSED", "startDate": "01/08/2025", "deposited": 112500.0, "returned": 0.0, "netBalance": 112500.0, "dailyTarget": 500.0, "interest": 2849.72}, {"row": 108, "accNo": "SA-106", "name": "AVDESH SHUKLA", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "15/05/2025", "deposited": 16000.0, "returned": 0.0, "netBalance": 16000.0, "dailyTarget": 119.0, "interest": 257.31}, {"row": 109, "accNo": "SA-107", "name": "ASGAR ALI SHAIKH", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "01/06/2026", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 50.0, "interest": 0.0}, {"row": 110, "accNo": "SA-108", "name": "BABLU PASWAN", "phone": "9892664075", "agent": "PP", "status": "CLOSED", "startDate": "NOT STARTE", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 111, "accNo": "SA-109", "name": "BABLU SHARMA", "phone": "7303184216", "agent": "PP", "status": "CLOSED", "startDate": "01/06/2025", "deposited": 18400.0, "returned": 0.0, "netBalance": 18400.0, "dailyTarget": 200.0, "interest": 121.32}, {"row": 112, "accNo": "SA-110", "name": "PRADIP SINGH", "phone": "", "agent": "PP", "status": "HOLD", "startDate": "02/02/2024", "deposited": 200.0, "returned": 0.0, "netBalance": 200.0, "dailyTarget": 200.0, "interest": 0.0}, {"row": 113, "accNo": "SA-111", "name": "ASIFJAHAN KHAN T-ONE PARK", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "NOT STARTE", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 114, "accNo": "SA-112", "name": "ASHA DEVI", "phone": "8238377346", "agent": "PP", "status": "LIVE", "startDate": "01/06/2026", "deposited": 84500.0, "returned": 0.0, "netBalance": 84500.0, "dailyTarget": 500.0, "interest": 1526.51}, {"row": 115, "accNo": "SA-113", "name": "BABLU YADAV", "phone": "9930072548", "agent": "PP", "status": "CLOSED", "startDate": "10/11/2025", "deposited": 47700.0, "returned": 0.0, "netBalance": 47700.0, "dailyTarget": 209.0, "interest": 1124.55}, {"row": 116, "accNo": "SA-114", "name": "BIJAY JAISWAL", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "27/05/2024", "deposited": -8749.0, "returned": 0.0, "netBalance": -8749.0, "dailyTarget": 676.0, "interest": 0.0}, {"row": 117, "accNo": "SA-115", "name": "VINAY TIWARI", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "02/02/2024", "deposited": 574500.0, "returned": 0.0, "netBalance": 574500.0, "dailyTarget": 1837.0, "interest": 25460.79}, {"row": 118, "accNo": "SA-116", "name": "ASLAM MEMOM", "phone": "", "agent": "PP", "status": "HOLD", "startDate": "25/06/2025", "deposited": 7400.0, "returned": 0.0, "netBalance": 7400.0, "dailyTarget": 200.0, "interest": 8.0}, {"row": 119, "accNo": "SA-117", "name": "ASHISH CHAURASIYA", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "NOT STARTE", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 120, "accNo": "SA-118", "name": "BHAVARLAL", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "06/06/2024", "deposited": 11700.0, "returned": 0.0, "netBalance": 11700.0, "dailyTarget": 102.0, "interest": 201.98}, {"row": 121, "accNo": "SA-119", "name": "PRADIP DUBEY", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "03/02/2024", "deposited": 4400.0, "returned": 0.0, "netBalance": 4400.0, "dailyTarget": 200.0, "interest": 1409.19}, {"row": 122, "accNo": "SA-120", "name": "ASHOK DHOTARE", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "01/06/2026", "deposited": 2000.0, "returned": 0.0, "netBalance": 2000.0, "dailyTarget": 200.0, "interest": 0.0}, {"row": 123, "accNo": "SA-121", "name": "BADRUKDHUJA", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "10/01/2026", "deposited": 14300.0, "returned": 0.0, "netBalance": 14300.0, "dailyTarget": 100.0, "interest": 267.97}, {"row": 124, "accNo": "SA-122", "name": "DARSHIT DAIRY", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "01/08/2024", "deposited": 78800.0, "returned": 0.0, "netBalance": 78800.0, "dailyTarget": 199.0, "interest": 3146.35}, {"row": 125, "accNo": "SA-123", "name": "UMESH TEA", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "07/02/2024", "deposited": 60100.0, "returned": 0.0, "netBalance": 60100.0, "dailyTarget": 186.0, "interest": 1812.49}, {"row": 126, "accNo": "SA-124", "name": "ARUN TIWARI", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "08/02/2024", "deposited": -300.0, "returned": 0.0, "netBalance": -300.0, "dailyTarget": 101.0, "interest": 0.0}, {"row": 127, "accNo": "SA-125", "name": "BABLU YADAV", "phone": "9930072548", "agent": "PP", "status": "CLOSED", "startDate": "19/05/2025", "deposited": 85000.0, "returned": 0.0, "netBalance": 85000.0, "dailyTarget": 500.0, "interest": 1739.83}, {"row": 128, "accNo": "SA-126", "name": "ASHRAF ALI", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "03/02/2026", "deposited": 58200.0, "returned": 0.0, "netBalance": 58200.0, "dailyTarget": 205.0, "interest": 1829.15}, {"row": 129, "accNo": "SA-127", "name": "ASIFJAHAN KHAN T-ONE PARK", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "01/03/2026", "deposited": 121000.0, "returned": 0.0, "netBalance": 121000.0, "dailyTarget": 500.0, "interest": 3186.35}, {"row": 130, "accNo": "SA-128", "name": "BHAVESH VP", "phone": "8779432266", "agent": "PP", "status": "CLOSED", "startDate": "03/10/2024", "deposited": 36300.0, "returned": 0.0, "netBalance": 36300.0, "dailyTarget": 100.0, "interest": 1323.2}, {"row": 131, "accNo": "SA-129", "name": "BIPIN VERMA", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "04/09/2024", "deposited": 3700.0, "returned": 0.0, "netBalance": 3700.0, "dailyTarget": 308.0, "interest": 0.0}, {"row": 132, "accNo": "SA-130", "name": "GHARJOT SINGH", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "01/12/2024", "deposited": 41000.0, "returned": 0.0, "netBalance": 41000.0, "dailyTarget": 1500.0, "interest": 1419.86}, {"row": 133, "accNo": "SA-131", "name": "PRATAP DABELI", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "08/02/2024", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 105.0, "interest": 0.0}, {"row": 134, "accNo": "SA-132", "name": "AWADHESH FRUIT", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "01/06/2026", "deposited": 16900.0, "returned": 0.0, "netBalance": 16900.0, "dailyTarget": 100.0, "interest": 305.3}, {"row": 135, "accNo": "SA-133", "name": "BHAVESH VP", "phone": "8779432266", "agent": "PP", "status": "CLOSED", "startDate": "01/10/2025", "deposited": 30400.0, "returned": 0.0, "netBalance": 30400.0, "dailyTarget": 103.0, "interest": 911.91}, {"row": 136, "accNo": "SA-134", "name": "CHHATAR SINGH", "phone": "", "agent": "PP", "status": "HOLD", "startDate": "27/08/2024", "deposited": 100.0, "returned": 0.0, "netBalance": 100.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 137, "accNo": "SA-135", "name": "DARSHIT DAIRY", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "01/12/2025", "deposited": 30700.0, "returned": 0.0, "netBalance": 30700.0, "dailyTarget": 192.0, "interest": 494.62}, {"row": 138, "accNo": "SA-136", "name": "AYANSH TIWARI", "phone": "9969425207", "agent": "PP", "status": "LIVE", "startDate": "01/07/2026", "deposited": 23100.0, "returned": 0.0, "netBalance": 23100.0, "dailyTarget": 166.0, "interest": 389.96}, {"row": 139, "accNo": "SA-137", "name": "DR.SOHAIL", "phone": "9021547266", "agent": "PP", "status": "CLOSED", "startDate": "01/06/2024", "deposited": 72600.0, "returned": 0.0, "netBalance": 72600.0, "dailyTarget": 202.0, "interest": 2665.07}, {"row": 140, "accNo": "SA-138", "name": "RAMESH SINGH", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "10/02/2024", "deposited": -300.0, "returned": 0.0, "netBalance": -300.0, "dailyTarget": 103.0, "interest": 0.0}, {"row": 141, "accNo": "SA-139", "name": "AYAT MA PARVEEN", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "01/06/2026", "deposited": 1700.0, "returned": 0.0, "netBalance": 1700.0, "dailyTarget": 170.0, "interest": 0.0}, {"row": 142, "accNo": "SA-140", "name": "DARSHIT DAIRY", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "01/09/2025", "deposited": 14600.0, "returned": 0.0, "netBalance": 14600.0, "dailyTarget": 200.0, "interest": 118.65}, {"row": 143, "accNo": "SA-141", "name": "DEVYAAN SINGH", "phone": "8779432266", "agent": "PP", "status": "CLOSED", "startDate": "01/08/2024", "deposited": 39600.0, "returned": 0.0, "netBalance": 39600.0, "dailyTarget": 100.0, "interest": 1582.51}, {"row": 144, "accNo": "SA-142", "name": "HARESH BHANU", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "NOT STARTE", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 145, "accNo": "SA-143", "name": "LEELADHAR SHETTY'GRAND PRIDE", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "08/05/2024", "deposited": 191000.0, "returned": 0.0, "netBalance": 191000.0, "dailyTarget": 503.0, "interest": 7579.24}, {"row": 146, "accNo": "SA-144", "name": "SAKIL KHAN", "phone": "", "agent": "PP", "status": "HOLD", "startDate": "10/02/2024", "deposited": 800.0, "returned": 0.0, "netBalance": 800.0, "dailyTarget": 267.0, "interest": 0.0}, {"row": 147, "accNo": "SA-145", "name": "AZIJUNISHA", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "01/06/2026", "deposited": 3400.0, "returned": 0.0, "netBalance": 3400.0, "dailyTarget": 113.0, "interest": 0.0}, {"row": 148, "accNo": "SA-146", "name": "TOSIF MUTTON", "phone": "9892946345", "agent": "PP", "status": "HOLD", "startDate": "10/02/2024", "deposited": 1600.0, "returned": 0.0, "netBalance": 1600.0, "dailyTarget": 267.0, "interest": 0.0}, {"row": 149, "accNo": "SA-147", "name": "AZIZ MEMON", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "07/07/2025", "deposited": 5700.0, "returned": 0.0, "netBalance": 5700.0, "dailyTarget": 102.0, "interest": 17.33}, {"row": 150, "accNo": "SA-148", "name": "DEEPAK PANDEY", "phone": "9119959729", "agent": "PP", "status": "CLOSED", "startDate": "05/10/2024", "deposited": 36300.0, "returned": 0.0, "netBalance": 36300.0, "dailyTarget": 100.0, "interest": 1324.53}, {"row": 151, "accNo": "SA-149", "name": "HARISH BHANUSHALI", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "21/09/2024", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 231.0, "interest": 0.0}, {"row": 152, "accNo": "SA-150", "name": "SARVESH GUPTA", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "11/02/2024", "deposited": 30700.0, "returned": 0.0, "netBalance": 30700.0, "dailyTarget": 102.0, "interest": 1573.18}, {"row": 153, "accNo": "SA-151", "name": "BAPU MANE", "phone": "9987798326", "agent": "PP", "status": "CLOSED", "startDate": "01/06/2025", "deposited": 182500.0, "returned": 0.0, "netBalance": 182500.0, "dailyTarget": 500.0, "interest": 6702.66}, {"row": 154, "accNo": "SA-152", "name": "CHANDRABHAN SINGH", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "12/02/2024", "deposited": 6800.0, "returned": 0.0, "netBalance": 6800.0, "dailyTarget": 106.0, "interest": 44.66}, {"row": 155, "accNo": "SA-153", "name": "BABITA VISHVKARMA", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "NOT STARTE", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 156, "accNo": "SA-154", "name": "DEEPAK PANDEY", "phone": "9119959729", "agent": "PP", "status": "CLOSED", "startDate": "01/10/2025", "deposited": 30400.0, "returned": 0.0, "netBalance": 30400.0, "dailyTarget": 100.0, "interest": 911.91}, {"row": 157, "accNo": "SA-155", "name": "BABLU YADAV", "phone": "9930072548", "agent": "PP", "status": "LIVE", "startDate": "01/07/2026", "deposited": 13900.0, "returned": 0.0, "netBalance": 13900.0, "dailyTarget": 100.0, "interest": 205.31}, {"row": 158, "accNo": "SA-156", "name": "HARNISH MODI", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "12/02/2024", "deposited": -2000.0, "returned": 0.0, "netBalance": -2000.0, "dailyTarget": 1750.0, "interest": 0.0}, {"row": 159, "accNo": "SA-157", "name": "BIRENDRA SINGH", "phone": "8779109542", "agent": "PP", "status": "CLOSED", "startDate": "04/08/2025", "deposited": 12000.0, "returned": 0.0, "netBalance": 12000.0, "dailyTarget": 200.0, "interest": 40.0}, {"row": 160, "accNo": "SA-158", "name": "BALAJI HOTEL", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "NOT STARTE", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 161, "accNo": "SA-159", "name": "MITHLESH DEVI", "phone": "", "agent": "CC", "status": "HOLD", "startDate": "01/04/2026", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 41.0, "interest": 0.0}, {"row": 162, "accNo": "SA-160", "name": "BAMBIDEVI JAIWAL", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "29/06/2026", "deposited": 50.0, "returned": 0.0, "netBalance": 50.0, "dailyTarget": 50.0, "interest": 0.0}, {"row": 163, "accNo": "SA-161", "name": "DEV SINGH BULLET", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "22/01/2025", "deposited": 55800.0, "returned": 0.0, "netBalance": 55800.0, "dailyTarget": 200.0, "interest": 1521.18}, {"row": 164, "accNo": "SA-162", "name": "DIVYA TEA", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "NOT STARTE", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 165, "accNo": "SA-163", "name": "SAMPAT ADSUL", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "12/02/2024", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 166, "accNo": "SA-164", "name": "BABLU PASWAN", "phone": "9892664075", "agent": "PP", "status": "LIVE", "startDate": "27/09/2025", "deposited": 83200.0, "returned": 0.0, "netBalance": 83200.0, "dailyTarget": 200.0, "interest": 3764.96}, {"row": 167, "accNo": "SA-165", "name": "BAPU BAGVE", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "13/02/2024", "deposited": 4700.0, "returned": 0.0, "netBalance": 4700.0, "dailyTarget": 100.0, "interest": 10.67}, {"row": 168, "accNo": "SA-166", "name": "BAPU MANE", "phone": "9987798326", "agent": "PP", "status": "LIVE", "startDate": "01/06/2026", "deposited": 84500.0, "returned": 0.0, "netBalance": 84500.0, "dailyTarget": 500.0, "interest": 1526.51}, {"row": 169, "accNo": "SA-167", "name": "DEVYAAN SINGH", "phone": "8779432266", "agent": "PP", "status": "CLOSED", "startDate": "01/08/2025", "deposited": 32800.0, "returned": 0.0, "netBalance": 32800.0, "dailyTarget": 100.0, "interest": 1071.23}, {"row": 170, "accNo": "SA-168", "name": "JAMEEL KHAN", "phone": "9594525752", "agent": "PP", "status": "CLOSED", "startDate": "08/06/2024", "deposited": 194000.0, "returned": 0.0, "netBalance": 194000.0, "dailyTarget": 501.0, "interest": 7652.57}, {"row": 171, "accNo": "SA-169", "name": "JITU BHAI", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "10/02/2024", "deposited": 15250.0, "returned": 0.0, "netBalance": 15250.0, "dailyTarget": 258.0, "interest": 104.99}, {"row": 172, "accNo": "SA-170", "name": "BHAVESH VP", "phone": "8779432266", "agent": "PP", "status": "LIVE", "startDate": "01/08/2026", "deposited": 10800.0, "returned": 0.0, "netBalance": 10800.0, "dailyTarget": 100.0, "interest": 122.65}, {"row": 173, "accNo": "SA-171", "name": "DIPA BEN BHANUSHALI", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "02/12/2024", "deposited": 491600.0, "returned": 0.0, "netBalance": 491600.0, "dailyTarget": 1294.0, "interest": 22467.09}, {"row": 174, "accNo": "SA-172", "name": "SHAKUNTALA", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "13/02/2024", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 175, "accNo": "SA-173", "name": "BABU (PARESH)", "phone": "9773612807", "agent": "PP", "status": "CLOSED", "startDate": "01/10/2025", "deposited": 198000.0, "returned": 0.0, "netBalance": 198000.0, "dailyTarget": 500.0, "interest": 7905.88}, {"row": 176, "accNo": "SA-174", "name": "CHATAR SINGH", "phone": "", "agent": "PP", "status": "HOLD", "startDate": "14/02/2024", "deposited": 100.0, "returned": 0.0, "netBalance": 100.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 177, "accNo": "SA-175", "name": "DEVIKA SINGH", "phone": "8291647687", "agent": "PP", "status": "CLOSED", "startDate": "18/11/2025", "deposited": 209800.0, "returned": 0.0, "netBalance": 209800.0, "dailyTarget": 1447.0, "interest": 1557.18}, {"row": 178, "accNo": "SA-176", "name": "CHETAN VADOLIA", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "01/06/2026", "deposited": 15300.0, "returned": 0.0, "netBalance": 15300.0, "dailyTarget": 100.0, "interest": 203.31}, {"row": 179, "accNo": "SA-177", "name": "DIVYA JAIN", "phone": "9137728258", "agent": "PP", "status": "CLOSED", "startDate": "01/01/2025", "deposited": 72800.0, "returned": 0.0, "netBalance": 72800.0, "dailyTarget": 200.0, "interest": 2649.07}, {"row": 180, "accNo": "SA-178", "name": "ARIF AC", "phone": "7900112123", "agent": "PP", "status": "HOLD", "startDate": "18/02/2024", "deposited": 200.0, "returned": 0.0, "netBalance": 200.0, "dailyTarget": 200.0, "interest": 0.0}, {"row": 181, "accNo": "SA-179", "name": "CHIRAG BHAI", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "01/01/2026", "deposited": 160000.0, "returned": 0.0, "netBalance": 160000.0, "dailyTarget": 520.0, "interest": 5546.11}, {"row": 182, "accNo": "SA-180", "name": "DR.ASHISH DAMA", "phone": "9987077898", "agent": "PP", "status": "CLOSED", "startDate": "01/01/2025", "deposited": 92600.0, "returned": 0.0, "netBalance": 92600.0, "dailyTarget": 300.0, "interest": 3410.33}, {"row": 183, "accNo": "SA-181", "name": "GANESH KANNOJIA", "phone": "", "agent": "PP", "status": "HOLD", "startDate": "20/02/2025", "deposited": 1200.0, "returned": 0.0, "netBalance": 1200.0, "dailyTarget": 300.0, "interest": 0.0}, {"row": 184, "accNo": "SA-182", "name": "JAINUDDIN SHAIKH", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "16/09/2024", "deposited": 21500.0, "returned": 0.0, "netBalance": 21500.0, "dailyTarget": 101.0, "interest": 554.61}, {"row": 185, "accNo": "SA-183", "name": "JITU BHAI 2", "phone": "9892664075", "agent": "PP", "status": "CLOSED", "startDate": "01/12/2025", "deposited": 21200.0, "returned": 0.0, "netBalance": 21200.0, "dailyTarget": 100.0, "interest": 424.62}, {"row": 186, "accNo": "SA-184", "name": "BARKAT ALI", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "21/02/2024", "deposited": 126000.0, "returned": 0.0, "netBalance": 126000.0, "dailyTarget": 543.0, "interest": 3839.62}, {"row": 187, "accNo": "SA-185", "name": "DARSHIT DAIRY", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "01/06/2026", "deposited": 45400.0, "returned": 0.0, "netBalance": 45400.0, "dailyTarget": 200.0, "interest": 383.3}, {"row": 188, "accNo": "SA-186", "name": "DIVYA TEA", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "01/10/2025", "deposited": 6100.0, "returned": 0.0, "netBalance": 6100.0, "dailyTarget": 100.0, "interest": 20.66}, {"row": 189, "accNo": "SA-187", "name": "DEEPABEN SHIVKRIPA", "phone": "8850665370", "agent": "PP", "status": "LIVE", "startDate": "04/03/2026", "deposited": 215500.0, "returned": 0.0, "netBalance": 215500.0, "dailyTarget": 900.0, "interest": 4976.17}, {"row": 190, "accNo": "SA-188", "name": "DIVYA UMESH TEA", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "01/11/2024", "deposited": 29600.0, "returned": 0.0, "netBalance": 29600.0, "dailyTarget": 100.0, "interest": 972.57}, {"row": 191, "accNo": "SA-189", "name": "HARISHCHANDRA", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "21/02/2024", "deposited": 53000.0, "returned": 0.0, "netBalance": 53000.0, "dailyTarget": 1000.0, "interest": 326.63}, {"row": 192, "accNo": "SA-190", "name": "DHEERAJ CHAVAN", "phone": "9022502646", "agent": "PP", "status": "HOLD", "startDate": "25/12/2025", "deposited": 300.0, "returned": 0.0, "netBalance": 300.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 193, "accNo": "SA-191", "name": "DEEPAK KADAM", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "01/06/2026", "deposited": 4000.0, "returned": 0.0, "netBalance": 4000.0, "dailyTarget": 200.0, "interest": 0.0}, {"row": 194, "accNo": "SA-192", "name": "DR.SOHAIL", "phone": "9021547266", "agent": "PP", "status": "CLOSED", "startDate": "01/06/2025", "deposited": 88200.0, "returned": 0.0, "netBalance": 88200.0, "dailyTarget": 208.0, "interest": 4087.59}, {"row": 195, "accNo": "SA-193", "name": "GULAB YADAV", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "03/03/2025", "deposited": 4000.0, "returned": 0.0, "netBalance": 4000.0, "dailyTarget": 200.0, "interest": 0.0}, {"row": 196, "accNo": "SA-194", "name": "JAYANTILAL BHANUSHALI", "phone": "9892664075", "agent": "PP", "status": "CLOSED", "startDate": "11/09/2024", "deposited": 73600.0, "returned": 0.0, "netBalance": 73600.0, "dailyTarget": 200.0, "interest": 2989.03}, {"row": 197, "accNo": "SA-195", "name": "RAJESH GUPTA", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "21/02/2024", "deposited": 600.0, "returned": 0.0, "netBalance": 600.0, "dailyTarget": 297.0, "interest": 313.97}, {"row": 198, "accNo": "SA-196", "name": "DEWANG NAGDA", "phone": "9967911770", "agent": "PP", "status": "HOLD", "startDate": "22/02/2024", "deposited": 600.0, "returned": 0.0, "netBalance": 600.0, "dailyTarget": 200.0, "interest": 0.0}, {"row": 199, "accNo": "SA-197", "name": "DEEPAK LAD", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "04/10/2026", "deposited": 2800.0, "returned": 0.0, "netBalance": 2800.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 200, "accNo": "SA-198", "name": "GANESH G SINGH", "phone": "", "agent": "PP", "status": "HOLD", "startDate": "16/09/2025", "deposited": 1100.0, "returned": 0.0, "netBalance": 1100.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 201, "accNo": "SA-199", "name": "HARISH JOSHI", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "01/01/2025", "deposited": 35700.0, "returned": 0.0, "netBalance": 35700.0, "dailyTarget": 319.0, "interest": 359.96}, {"row": 202, "accNo": "SA-200", "name": "DILIP DHAME", "phone": "9892190631", "agent": "PP", "status": "HOLD", "startDate": "25/12/2025", "deposited": 7800.0, "returned": 0.0, "netBalance": 7800.0, "dailyTarget": 100.0, "interest": 73.33}, {"row": 203, "accNo": "SA-201", "name": "DEEPAK PANDEY", "phone": "9119959729", "agent": "PP", "status": "LIVE", "startDate": "01/08/2026", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 204, "accNo": "SA-202", "name": "VISHAL GUPTA", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "25/02/2024", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 200.0, "interest": 0.0}, {"row": 205, "accNo": "SA-203", "name": "AMOL GUPTA", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "26/02/2024", "deposited": 3000.0, "returned": 0.0, "netBalance": 3000.0, "dailyTarget": 200.0, "interest": 51.99}, {"row": 206, "accNo": "SA-204", "name": "DEEPAK SAKHARE", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "28/05/2026", "deposited": 6500.0, "returned": 0.0, "netBalance": 6500.0, "dailyTarget": 100.0, "interest": 25.33}, {"row": 207, "accNo": "SA-205", "name": "HARISH JOSHI", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "03/06/2024", "deposited": -5100.0, "returned": 0.0, "netBalance": -5100.0, "dailyTarget": 300.0, "interest": 0.0}, {"row": 208, "accNo": "SA-206", "name": "JAMEEL KHAN", "phone": "9594525752", "agent": "PP", "status": "CLOSED", "startDate": "01/07/2025", "deposited": 182500.0, "returned": 0.0, "netBalance": 182500.0, "dailyTarget": 500.0, "interest": 6719.33}, {"row": 209, "accNo": "SA-207", "name": "AKRAM ELETRICITY", "phone": "9892550437", "agent": "PP", "status": "CLOSED", "startDate": "27/02/2024", "deposited": 37600.0, "returned": 0.0, "netBalance": 37600.0, "dailyTarget": 104.0, "interest": 1660.5}, {"row": 210, "accNo": "SA-208", "name": "DEVIKA SINGH", "phone": "8291647687", "agent": "PP", "status": "LIVE", "startDate": "01/06/2026", "deposited": 225000.0, "returned": 0.0, "netBalance": 225000.0, "dailyTarget": 1000.0, "interest": 2386.43}, {"row": 211, "accNo": "SA-209", "name": "HITESH BHANUSHALI", "phone": "7666661235", "agent": "PP", "status": "HOLD", "startDate": "24/05/2024", "deposited": 11200.0, "returned": 0.0, "netBalance": 11200.0, "dailyTarget": 204.0, "interest": 61.33}, {"row": 212, "accNo": "SA-210", "name": "DIVYA JAIN", "phone": "9137728258", "agent": "PP", "status": "CLOSED", "startDate": "27/02/2024", "deposited": 60800.0, "returned": 0.0, "netBalance": 60800.0, "dailyTarget": 200.0, "interest": 1834.48}, {"row": 213, "accNo": "SA-211", "name": "DEVILAL", "phone": "9967306728", "agent": "PP", "status": "LIVE", "startDate": "24/05/2024", "deposited": 75200.0, "returned": 0.0, "netBalance": 75200.0, "dailyTarget": 105.0, "interest": 6615.34}, {"row": 214, "accNo": "SA-212", "name": "IMRAN KHAN", "phone": "", "agent": "PP", "status": "HOLD", "startDate": "08/06/2024", "deposited": 400.0, "returned": 0.0, "netBalance": 400.0, "dailyTarget": 200.0, "interest": 0.0}, {"row": 215, "accNo": "SA-213", "name": "JAYANTILAL BHANUSHALI", "phone": "9892664075", "agent": "PP", "status": "CLOSED", "startDate": "27/09/2025", "deposited": 55400.0, "returned": 0.0, "netBalance": 55400.0, "dailyTarget": 200.0, "interest": 1507.85}, {"row": 216, "accNo": "SA-214", "name": "KIRAN SAWANT", "phone": "8108580007", "agent": "PP", "status": "CLOSED", "startDate": "01/02/2024", "deposited": 48900.0, "returned": 0.0, "netBalance": 48900.0, "dailyTarget": 155.0, "interest": 2958.37}, {"row": 217, "accNo": "SA-215", "name": "ASHISH CHAURASIYA", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "28/02/2024", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 190.0, "interest": 0.0}, {"row": 218, "accNo": "SA-216", "name": "DEVYAAN SINGH", "phone": "8779432266", "agent": "PP", "status": "LIVE", "startDate": "01/08/2026", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 219, "accNo": "SA-217", "name": "JALALUDDIN POP", "phone": "8655302518", "agent": "PP", "status": "CLOSED", "startDate": "22/01/2025", "deposited": 351800.0, "returned": 0.0, "netBalance": 351800.0, "dailyTarget": 1000.0, "interest": 12585.41}, {"row": 220, "accNo": "SA-218", "name": "LALJI PASWAN", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "01/08/2024", "deposited": 70600.0, "returned": 0.0, "netBalance": 70600.0, "dailyTarget": 200.0, "interest": 3361.0}, {"row": 221, "accNo": "SA-219", "name": "DHARMENDRA  BHAI", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "07/01/2026", "deposited": 33400.0, "returned": 0.0, "netBalance": 33400.0, "dailyTarget": 124.0, "interest": 1075.23}, {"row": 222, "accNo": "SA-220", "name": "GULAB YADAV 1", "phone": "9322039586", "agent": "PP", "status": "CLOSED", "startDate": "15/01/2025", "deposited": 114600.0, "returned": 0.0, "netBalance": 114600.0, "dailyTarget": 300.0, "interest": 4411.56}, {"row": 223, "accNo": "SA-221", "name": "SANTOSH TIWARI (2)", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "28/02/2024", "deposited": 5200.0, "returned": 0.0, "netBalance": 5200.0, "dailyTarget": 200.0, "interest": 2.67}, {"row": 224, "accNo": "SA-222", "name": "DILBAHADUR", "phone": "9076310471", "agent": "PP", "status": "LIVE", "startDate": "14/07/2025", "deposited": 48410.0, "returned": 0.0, "netBalance": 48410.0, "dailyTarget": 103.0, "interest": 2352.9}, {"row": 225, "accNo": "SA-223", "name": "KANHAIYA BHANUSHALI", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "01/07/2025", "deposited": 37900.0, "returned": 0.0, "netBalance": 37900.0, "dailyTarget": 100.0, "interest": 1587.17}, {"row": 226, "accNo": "SA-224", "name": "NAGENDRA YADAV", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "29/02/2024", "deposited": 73100.0, "returned": 0.0, "netBalance": 73100.0, "dailyTarget": 223.0, "interest": 2331.77}, {"row": 227, "accNo": "SA-225", "name": "DIVYA JAIN", "phone": "9137728258", "agent": "PP", "status": "LIVE", "startDate": "01/01/2026", "deposited": 60800.0, "returned": 0.0, "netBalance": 60800.0, "dailyTarget": 200.0, "interest": 1813.15}, {"row": 228, "accNo": "SA-226", "name": "GULAB YADAV", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "01/03/2024", "deposited": 73200.0, "returned": 0.0, "netBalance": 73200.0, "dailyTarget": 225.0, "interest": 2472.42}, {"row": 229, "accNo": "SA-227", "name": "JAYA RAMUGADE", "phone": "", "agent": "PP", "status": "HOLD", "startDate": "05/01/2025", "deposited": 100.0, "returned": 0.0, "netBalance": 100.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 230, "accNo": "SA-228", "name": "KALAM.F SHAIKH", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "28/06/2026", "deposited": 11600.0, "returned": 0.0, "netBalance": 11600.0, "dailyTarget": 200.0, "interest": 49.33}, {"row": 231, "accNo": "SA-229", "name": "DR SOHIL", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "01/09/2026", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 200.0, "interest": 0.0}, {"row": 232, "accNo": "SA-230", "name": "HARIPRATAP", "phone": "9967645228", "agent": "PP", "status": "HOLD", "startDate": "09/08/2025", "deposited": 9300.0, "returned": 0.0, "netBalance": 9300.0, "dailyTarget": 123.0, "interest": 88.66}, {"row": 233, "accNo": "SA-231", "name": "HIRA YADAV", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "01/03/2024", "deposited": -1100.0, "returned": 0.0, "netBalance": -1100.0, "dailyTarget": 101.0, "interest": 0.0}, {"row": 234, "accNo": "SA-232", "name": "JAYANTILAL", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "NOT STARTE", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 235, "accNo": "SA-233", "name": "KANCHAN TIWARI", "phone": "9119959729", "agent": "PP", "status": "CLOSED", "startDate": "01/02/2026", "deposited": 54300.0, "returned": 0.0, "netBalance": 54300.0, "dailyTarget": 300.0, "interest": 891.91}, {"row": 236, "accNo": "SA-234", "name": "MOHAN BHANUSHALI", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "12/02/2024", "deposited": 39000.0, "returned": 0.0, "netBalance": 39000.0, "dailyTarget": 185.0, "interest": 1476.52}, {"row": 237, "accNo": "SA-235", "name": "DR.ASHISH DAMA", "phone": "9987077898", "agent": "PP", "status": "LIVE", "startDate": "01/01/2026", "deposited": 86100.0, "returned": 0.0, "netBalance": 86100.0, "dailyTarget": 300.0, "interest": 2489.75}, {"row": 238, "accNo": "SA-236", "name": "K.M SNEHA DUBEY", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "NOT STARTE", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 239, "accNo": "SA-237", "name": "MAHEK SHAIKH", "phone": "8070400386", "agent": "PP", "status": "CLOSED", "startDate": "26/08/2024", "deposited": 376000.0, "returned": 0.0, "netBalance": 376000.0, "dailyTarget": 1016.0, "interest": 14191.91}, {"row": 240, "accNo": "SA-238", "name": "MANOHAR SOLANKI", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "01/03/2024", "deposited": -500.0, "returned": 0.0, "netBalance": -500.0, "dailyTarget": 596.0, "interest": 0.0}, {"row": 241, "accNo": "SA-239", "name": "EBADAT ALI QURESHI", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "01/06/2026", "deposited": 400.0, "returned": 0.0, "netBalance": 400.0, "dailyTarget": 57.0, "interest": 0.0}, {"row": 242, "accNo": "SA-240", "name": "JAYWANT MALI", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "11/06/2024", "deposited": -400.0, "returned": 0.0, "netBalance": -400.0, "dailyTarget": 200.0, "interest": 0.0}, {"row": 243, "accNo": "SA-241", "name": "KANCHAN TIWARI", "phone": "9119959729", "agent": "PP", "status": "CLOSED", "startDate": "17/03/2025", "deposited": 101100.0, "returned": 0.0, "netBalance": 101100.0, "dailyTarget": 300.0, "interest": 3365.66}, {"row": 244, "accNo": "SA-242", "name": "KHUSAL GYM", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "01/02/2024", "deposited": 137400.0, "returned": 0.0, "netBalance": 137400.0, "dailyTarget": 300.0, "interest": 7329.27}, {"row": 245, "accNo": "SA-243", "name": "DINESH (MAROL)", "phone": "9930221050", "agent": "PP", "status": "CLOSED", "startDate": "01/09/2025", "deposited": 213000.0, "returned": 0.0, "netBalance": 213000.0, "dailyTarget": 500.0, "interest": 9205.75}, {"row": 246, "accNo": "SA-244", "name": "ABHAY SHUKLA", "phone": "9702615914", "agent": "PP", "status": "CLOSED", "startDate": "02/03/2024", "deposited": 36500.0, "returned": 0.0, "netBalance": 36500.0, "dailyTarget": 112.0, "interest": 1480.52}, {"row": 247, "accNo": "SA-245", "name": "EKRAMUNISHA", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "03/06/2026", "deposited": 2100.0, "returned": 0.0, "netBalance": 2100.0, "dailyTarget": 350.0, "interest": 0.0}, {"row": 248, "accNo": "SA-246", "name": "KIRAN DUBEY", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "NOT STARTE", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 249, "accNo": "SA-247", "name": "DAULAT SHAIKH", "phone": "8169363735", "agent": "PP", "status": "HOLD", "startDate": "02/03/2024", "deposited": 4500.0, "returned": 0.0, "netBalance": 4500.0, "dailyTarget": 105.0, "interest": 20.0}, {"row": 250, "accNo": "SA-248", "name": "FARIDA KHATUN", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "03/06/2026", "deposited": 970.0, "returned": 0.0, "netBalance": 970.0, "dailyTarget": 162.0, "interest": 0.0}, {"row": 251, "accNo": "SA-249", "name": "LAXMI SINGH", "phone": "9920223355", "agent": "PP", "status": "CLOSED", "startDate": "17/05/2025", "deposited": 32000.0, "returned": 0.0, "netBalance": 32000.0, "dailyTarget": 111.0, "interest": 1259.87}, {"row": 252, "accNo": "SA-250", "name": "MAYANK ONE N ONE", "phone": "9773789653", "agent": "PP", "status": "CLOSED", "startDate": "05/08/2024", "deposited": 152400.0, "returned": 0.0, "netBalance": 152400.0, "dailyTarget": 389.0, "interest": 5196.81}, {"row": 253, "accNo": "SA-251", "name": "DR.DAMA", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "02/03/2024", "deposited": 103000.0, "returned": 0.0, "netBalance": 103000.0, "dailyTarget": 368.0, "interest": 2941.71}, {"row": 254, "accNo": "SA-252", "name": "FATIMA SHAH", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "01/06/2026", "deposited": 500.0, "returned": 0.0, "netBalance": 500.0, "dailyTarget": 50.0, "interest": 0.0}, {"row": 255, "accNo": "SA-253", "name": "LEELADHAR GRAND PRIDE", "phone": "9867839585", "agent": "PP", "status": "CLOSED", "startDate": "01/06/2025", "deposited": 182500.0, "returned": 0.0, "netBalance": 182500.0, "dailyTarget": 500.0, "interest": 6702.66}, {"row": 256, "accNo": "SA-254", "name": "MAYUR BORKAR", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "01/11/2024", "deposited": 167000.0, "returned": 0.0, "netBalance": 167000.0, "dailyTarget": 500.0, "interest": 5552.78}, {"row": 257, "accNo": "SA-255", "name": "NANDALAL JAISWAL", "phone": "9892348344", "agent": "PP", "status": "CLOSED", "startDate": "10/05/2024", "deposited": 79015.0, "returned": 0.0, "netBalance": 79015.0, "dailyTarget": 950.0, "interest": 13185.35}, {"row": 258, "accNo": "SA-256", "name": "FEYAJ AHAMAD SHAH", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "01/06/2026", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 50.0, "interest": 0.0}, {"row": 259, "accNo": "SA-257", "name": "LOKESH JAIN", "phone": "9833702018", "agent": "PP", "status": "CLOSED", "startDate": "01/01/2025", "deposited": 139500.0, "returned": 0.0, "netBalance": 139500.0, "dailyTarget": 542.0, "interest": 5426.12}, {"row": 260, "accNo": "SA-258", "name": "SHUKLA BAKERY", "phone": "", "agent": "PP", "status": "HOLD", "startDate": "02/03/2024", "deposited": 7950.0, "returned": 0.0, "netBalance": 7950.0, "dailyTarget": 201.0, "interest": 518.61}, {"row": 261, "accNo": "SA-259", "name": "GULAB YADAV 1", "phone": "9322039586", "agent": "PP", "status": "LIVE", "startDate": "01/02/2026", "deposited": 82200.0, "returned": 0.0, "netBalance": 82200.0, "dailyTarget": 303.0, "interest": 2187.78}, {"row": 262, "accNo": "SA-260", "name": "KANNAN (VASANT)", "phone": "9920510079", "agent": "PP", "status": "CLOSED", "startDate": "01/09/2025", "deposited": 5000.0, "returned": 0.0, "netBalance": 5000.0, "dailyTarget": 172.0, "interest": 0.0}, {"row": 263, "accNo": "SA-261", "name": "SURAJ SHARAMA", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "02/03/2024", "deposited": 6250.0, "returned": 0.0, "netBalance": 6250.0, "dailyTarget": 6250.0, "interest": 0.0}, {"row": 264, "accNo": "SA-262", "name": "GULABVATI CHAURASIYA", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "01/06/2026", "deposited": 350.0, "returned": 0.0, "netBalance": 350.0, "dailyTarget": 50.0, "interest": 0.0}, {"row": 265, "accNo": "SA-263", "name": "LALJI PASAWAN", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "NOT STARTE", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 266, "accNo": "SA-264", "name": "NEWASALI PLY", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "01/06/2024", "deposited": 55000.0, "returned": 0.0, "netBalance": 55000.0, "dailyTarget": 500.0, "interest": 2789.72}, {"row": 267, "accNo": "SA-265", "name": "AVDESH FRUIT", "phone": "9326126764", "agent": "PP", "status": "CLOSED", "startDate": "04/03/2024", "deposited": 31100.0, "returned": 0.0, "netBalance": 31100.0, "dailyTarget": 100.0, "interest": 1155.22}, {"row": 268, "accNo": "SA-266", "name": "GULAM AHAMAD", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "01/06/2026", "deposited": 850.0, "returned": 0.0, "netBalance": 850.0, "dailyTarget": 94.0, "interest": 0.0}, {"row": 269, "accNo": "SA-267", "name": "LAXMILAL", "phone": "", "agent": "PP", "status": "HOLD", "startDate": "11/07/2024", "deposited": 4600.0, "returned": 0.0, "netBalance": 4600.0, "dailyTarget": 105.0, "interest": 65.33}, {"row": 270, "accNo": "SA-268", "name": "MAHEK SHAIKH", "phone": "8070400386", "agent": "PP", "status": "CLOSED", "startDate": "01/09/2025", "deposited": 84000.0, "returned": 0.0, "netBalance": 84000.0, "dailyTarget": 1000.0, "interest": 606.61}, {"row": 271, "accNo": "SA-269", "name": "NILESH GUPTA", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "12/05/2024", "deposited": 26200.0, "returned": 0.0, "netBalance": 26200.0, "dailyTarget": 205.0, "interest": 365.3}, {"row": 272, "accNo": "SA-270", "name": "AKASH TIWARI", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "05/03/2024", "deposited": 12400.0, "returned": 0.0, "netBalance": 12400.0, "dailyTarget": 496.0, "interest": 0.0}, {"row": 273, "accNo": "SA-271", "name": "HAFIS SHAIKH", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "NOT STARTE", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 274, "accNo": "SA-272", "name": "MAINUDDIN KHAN", "phone": "", "agent": "PP", "status": "HOLD", "startDate": "NOT STARTE", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 275, "accNo": "SA-273", "name": "PARAS BHANUSHALI", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "01/12/2024", "deposited": 141000.0, "returned": 0.0, "netBalance": 141000.0, "dailyTarget": 1500.0, "interest": 1419.86}, {"row": 276, "accNo": "SA-274", "name": "HALIMA B", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "NOT STARTE", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 277, "accNo": "SA-275", "name": "THAKUR VP", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "05/03/2024", "deposited": 34300.0, "returned": 0.0, "netBalance": 34300.0, "dailyTarget": 100.0, "interest": 1519.18}, {"row": 278, "accNo": "SA-276", "name": "GANESH SINGH", "phone": "8452864280", "agent": "PP", "status": "CLOSED", "startDate": "09/12/2025", "deposited": 24600.0, "returned": 0.0, "netBalance": 24600.0, "dailyTarget": 113.0, "interest": 619.27}, {"row": 279, "accNo": "SA-277", "name": "HARIYA TEA", "phone": "7738486852", "agent": "PP", "status": "CLOSED", "startDate": "06/03/2024", "deposited": 11600.0, "returned": 0.0, "netBalance": 11600.0, "dailyTarget": 100.0, "interest": 111.32}, {"row": 280, "accNo": "SA-278", "name": "HASIN JAHAN SHAH", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "01/06/2026", "deposited": 500.0, "returned": 0.0, "netBalance": 500.0, "dailyTarget": 50.0, "interest": 0.0}, {"row": 281, "accNo": "SA-279", "name": "HASIN KHATUN", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "01/06/2026", "deposited": 100.0, "returned": 0.0, "netBalance": 100.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 282, "accNo": "SA-280", "name": "MANISH KAPDA", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "01/11/2025", "deposited": 27400.0, "returned": 0.0, "netBalance": 27400.0, "dailyTarget": 183.0, "interest": 533.95}, {"row": 283, "accNo": "SA-281", "name": "MANOHAR PAVAL", "phone": "", "agent": "PP", "status": "HOLD", "startDate": "25/06/2024", "deposited": 1300.0, "returned": 0.0, "netBalance": 1300.0, "dailyTarget": 100.0, "interest": 3.33}, {"row": 284, "accNo": "SA-282", "name": "SHIVAM KHARWAR", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "06/03/2024", "deposited": 5100.0, "returned": 0.0, "netBalance": 5100.0, "dailyTarget": 100.0, "interest": 17.33}, {"row": 285, "accNo": "SA-283", "name": "HASINA BANU KHAN", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "NOT STARTE", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 286, "accNo": "SA-284", "name": "LALIT JAIN", "phone": "9152185298", "agent": "PP", "status": "CLOSED", "startDate": "20/07/2025", "deposited": 12700.0, "returned": 0.0, "netBalance": 12700.0, "dailyTarget": 100.0, "interest": 145.32}, {"row": 287, "accNo": "SA-285", "name": "MANISH SONI", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "12/03/2024", "deposited": 529000.0, "returned": 0.0, "netBalance": 529000.0, "dailyTarget": 1445.0, "interest": 18071.53}, {"row": 288, "accNo": "SA-286", "name": "MANOJ BHAGAT", "phone": "9004225608", "agent": "PP", "status": "HOLD", "startDate": "01/02/2025", "deposited": 1400.0, "returned": 0.0, "netBalance": 1400.0, "dailyTarget": 200.0, "interest": 0.0}, {"row": 289, "accNo": "SA-287", "name": "MOHD ANIS SIDD", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "01/08/2025", "deposited": 11700.0, "returned": 0.0, "netBalance": 11700.0, "dailyTarget": 151.0, "interest": 155.32}, {"row": 290, "accNo": "SA-288", "name": "IBRAHIM SAYYED", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "26/07/2026", "deposited": 3600.0, "returned": 0.0, "netBalance": 3600.0, "dailyTarget": 100.0, "interest": 4.0}, {"row": 291, "accNo": "SA-289", "name": "PHOOLCHAND PAN", "phone": "937200196", "agent": "PP", "status": "CLOSED", "startDate": "15/03/2024", "deposited": 162000.0, "returned": 0.0, "netBalance": 162000.0, "dailyTarget": 505.0, "interest": 5712.76}, {"row": 292, "accNo": "SA-290", "name": "PREMRISHI SINGH", "phone": "9323002244", "agent": "PP", "status": "CLOSED", "startDate": "20/06/2024", "deposited": 182500.0, "returned": 0.0, "netBalance": 182500.0, "dailyTarget": 537.0, "interest": 7092.62}, {"row": 293, "accNo": "SA-291", "name": "IMRAHIM.SAYYED", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "01/08/2026", "deposited": 3100.0, "returned": 0.0, "netBalance": 3100.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 294, "accNo": "SA-292", "name": "PRAVEEN GUPTA", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "NOT STARTE", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 295, "accNo": "SA-293", "name": "INDU RAO", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "NOT STARTE", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 296, "accNo": "SA-294", "name": "MARUTI MORE", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "01/02/2025", "deposited": 35000.0, "returned": 0.0, "netBalance": 35000.0, "dailyTarget": 101.0, "interest": 1361.2}, {"row": 297, "accNo": "SA-295", "name": "MOHD IMRAN", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "03/09/2024", "deposited": 78200.0, "returned": 0.0, "netBalance": 78200.0, "dailyTarget": 200.0, "interest": 3086.36}, {"row": 298, "accNo": "SA-296", "name": "GULAM SHAH", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "27/03/2024", "deposited": 200.0, "returned": 0.0, "netBalance": 200.0, "dailyTarget": 122.0, "interest": 6.0}, {"row": 299, "accNo": "SA-297", "name": "J.K ENTERPRISES", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "23/02/2026", "deposited": 24900.0, "returned": 0.0, "netBalance": 24900.0, "dailyTarget": 100.0, "interest": 592.61}, {"row": 300, "accNo": "SA-298", "name": "MAHEK SHAIKH", "phone": "8070400386", "agent": "PP", "status": "CLOSED", "startDate": "24/11/2025", "deposited": 66500.0, "returned": 0.0, "netBalance": 66500.0, "dailyTarget": 702.0, "interest": 656.6}, {"row": 301, "accNo": "SA-299", "name": "MAHEK SHAIKH", "phone": "8070400386", "agent": "PP", "status": "CLOSED", "startDate": "01/03/2026", "deposited": 46000.0, "returned": 0.0, "netBalance": 46000.0, "dailyTarget": 500.0, "interest": 306.64}, {"row": 302, "accNo": "SA-300", "name": "MUKHTAR", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "02/08/2024", "deposited": 40600.0, "returned": 0.0, "netBalance": 40600.0, "dailyTarget": 100.0, "interest": 1908.48}, {"row": 303, "accNo": "SA-301", "name": "JAIBUNISHA SHAIKH", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "07/06/2026", "deposited": 1000.0, "returned": 0.0, "netBalance": 1000.0, "dailyTarget": 1000.0, "interest": 0.0}, {"row": 304, "accNo": "SA-302", "name": "MADHURI PANDEY", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "27/03/2024", "deposited": 25500.0, "returned": 0.0, "netBalance": 25500.0, "dailyTarget": 100.0, "interest": 773.92}, {"row": 305, "accNo": "SA-303", "name": "MOHD RIHAN", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "26/11/2024", "deposited": 43200.0, "returned": 0.0, "netBalance": 43200.0, "dailyTarget": 215.0, "interest": 891.91}, {"row": 306, "accNo": "SA-304", "name": "ANNA N", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "01/04/2024", "deposited": 3000.0, "returned": 0.0, "netBalance": 3000.0, "dailyTarget": 200.0, "interest": 0.0}, {"row": 307, "accNo": "SA-305", "name": "JALALUDDIN POP", "phone": "8655302518", "agent": "PP", "status": "LIVE", "startDate": "01/01/2026", "deposited": 173000.0, "returned": 0.0, "netBalance": 173000.0, "dailyTarget": 643.0, "interest": 5646.1}, {"row": 308, "accNo": "SA-306", "name": "MANSI YADAV", "phone": "7738952529", "agent": "PP", "status": "CLOSED", "startDate": "04/12/2024", "deposited": 156800.0, "returned": 0.0, "netBalance": 156800.0, "dailyTarget": 397.0, "interest": 6239.38}, {"row": 309, "accNo": "SA-307", "name": "MOHD HALIM", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "11/09/2024", "deposited": 13310.0, "returned": 0.0, "netBalance": 13310.0, "dailyTarget": 102.0, "interest": 254.17}, {"row": 310, "accNo": "SA-308", "name": "MOHD ZAID", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "14/11/2024", "deposited": 7500.0, "returned": 0.0, "netBalance": 7500.0, "dailyTarget": 500.0, "interest": 0.0}, {"row": 311, "accNo": "SA-309", "name": "ANNA S 2", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "01/04/2024", "deposited": 9800.0, "returned": 0.0, "netBalance": 9800.0, "dailyTarget": 200.0, "interest": 24.0}, {"row": 312, "accNo": "SA-310", "name": "JAMEEL KHAN", "phone": "9594525752", "agent": "PP", "status": "LIVE", "startDate": "01/07/2026", "deposited": 61500.0, "returned": 0.0, "netBalance": 61500.0, "dailyTarget": 500.0, "interest": 616.61}, {"row": 313, "accNo": "SA-311", "name": "GANPAT ADSUL", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "01/04/2024", "deposited": 1300.0, "returned": 0.0, "netBalance": 1300.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 314, "accNo": "SA-312", "name": "JASMIN KHAN", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "NOT STARTE", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 315, "accNo": "SA-313", "name": "MAYANK ONE N ONE", "phone": "9773789653", "agent": "PP", "status": "CLOSED", "startDate": "01/09/2025", "deposited": 178500.0, "returned": 0.0, "netBalance": 178500.0, "dailyTarget": 747.0, "interest": 5989.4}, {"row": 316, "accNo": "SA-314", "name": "GHARJOT SINGH", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "01/04/2024", "deposited": 306500.0, "returned": 0.0, "netBalance": 306500.0, "dailyTarget": 1152.0, "interest": 7612.57}, {"row": 317, "accNo": "SA-315", "name": "JHED SHESH AJSERUNISHA", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "01/06/2026", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 80.0, "interest": 0.0}, {"row": 318, "accNo": "SA-316", "name": "MOHD IMRAN", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "01/10/2025", "deposited": 48600.0, "returned": 0.0, "netBalance": 48600.0, "dailyTarget": 200.0, "interest": 1135.89}, {"row": 319, "accNo": "SA-317", "name": "JITU BHAI 1", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "01/07/2026", "deposited": 24600.0, "returned": 0.0, "netBalance": 24600.0, "dailyTarget": 200.0, "interest": 246.64}, {"row": 320, "accNo": "SA-318", "name": "NAINA SHRIVASTAV", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "01/05/2025", "deposited": 14500.0, "returned": 0.0, "netBalance": 14500.0, "dailyTarget": 100.0, "interest": 204.65}, {"row": 321, "accNo": "SA-319", "name": "PRAVIN GUPTA", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "01/04/2024", "deposited": 362000.0, "returned": 0.0, "netBalance": 362000.0, "dailyTarget": 1046.0, "interest": 14865.18}, {"row": 322, "accNo": "SA-320", "name": "JITU BHAI 3", "phone": "9892664075", "agent": "PP", "status": "LIVE", "startDate": "01/11/2025", "deposited": 36000.0, "returned": 0.0, "netBalance": 36000.0, "dailyTarget": 100.0, "interest": 1314.54}, {"row": 323, "accNo": "SA-321", "name": "MOHD ISMAIL", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "06/04/2025", "deposited": 63400.0, "returned": 0.0, "netBalance": 63400.0, "dailyTarget": 177.0, "interest": 2237.11}, {"row": 324, "accNo": "SA-322", "name": "MUKHATAR", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "NOT STARTE", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 325, "accNo": "SA-323", "name": "RAJKUMAR JAISWAL-2", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "01/04/2024", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 737.0, "interest": 0.0}, {"row": 326, "accNo": "SA-324", "name": "JUBER QURESHI", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "NOT STARTE", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 327, "accNo": "SA-325", "name": "NAGENDRA YADAV 1", "phone": "9869141508", "agent": "PP", "status": "CLOSED", "startDate": "15/01/2025", "deposited": 70600.0, "returned": 0.0, "netBalance": 70600.0, "dailyTarget": 200.0, "interest": 2479.75}, {"row": 328, "accNo": "SA-326", "name": "JULFIKAR ALI", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "28/10/2026", "deposited": 800.0, "returned": 0.0, "netBalance": 800.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 329, "accNo": "SA-327", "name": "NAGENDRA YADAV", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "03/03/2025", "deposited": 5800.0, "returned": 0.0, "netBalance": 5800.0, "dailyTarget": 200.0, "interest": 0.0}, {"row": 330, "accNo": "SA-328", "name": "NAGESH POOJARY", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "16/04/2024", "deposited": 57300.0, "returned": 0.0, "netBalance": 57300.0, "dailyTarget": 200.0, "interest": 2004.47}, {"row": 331, "accNo": "SA-329", "name": "KAISAR JAHAN", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "01/06/2026", "deposited": 1940.0, "returned": 0.0, "netBalance": 1940.0, "dailyTarget": 75.0, "interest": 0.0}, {"row": 332, "accNo": "SA-330", "name": "NAGESH POOJARY 2", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "16/04/2024", "deposited": 2600.0, "returned": 0.0, "netBalance": 2600.0, "dailyTarget": 200.0, "interest": 0.0}, {"row": 333, "accNo": "SA-331", "name": "SALAHUDDIN KELA", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "26/03/2024", "deposited": 134260.0, "returned": 0.0, "netBalance": 134260.0, "dailyTarget": 509.0, "interest": 5065.36}, {"row": 334, "accNo": "SA-332", "name": "SANJAY SALOON", "phone": "9167303621", "agent": "PP", "status": "CLOSED", "startDate": "01/03/2024", "deposited": -100.0, "returned": 0.0, "netBalance": -100.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 335, "accNo": "SA-333", "name": "CHIRAG", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "18/04/2024", "deposited": 400.0, "returned": 0.0, "netBalance": 400.0, "dailyTarget": 200.0, "interest": 0.0}, {"row": 336, "accNo": "SA-334", "name": "KAMLESH BHANUSHALI", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "01/10/2026", "deposited": 6200.0, "returned": 0.0, "netBalance": 6200.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 337, "accNo": "SA-335", "name": "NANDALAL JAISWAL", "phone": "9892348344", "agent": "PP", "status": "CLOSED", "startDate": "01/06/2025", "deposited": 449000.0, "returned": 0.0, "netBalance": 449000.0, "dailyTarget": 1003.0, "interest": 21251.21}, {"row": 338, "accNo": "SA-336", "name": "PRADEEP GUPTA", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "22/01/2025", "deposited": 96000.0, "returned": 0.0, "netBalance": 96000.0, "dailyTarget": 315.0, "interest": 3119.02}, {"row": 339, "accNo": "SA-337", "name": "ASHISH PAN", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "24/04/2024", "deposited": 1200.0, "returned": 0.0, "netBalance": 1200.0, "dailyTarget": 109.0, "interest": 4.0}, {"row": 340, "accNo": "SA-338", "name": "KANCHAN TIWARI", "phone": "9119959729", "agent": "PP", "status": "LIVE", "startDate": "01/08/2026", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 300.0, "interest": 0.0}, {"row": 341, "accNo": "SA-339", "name": "NAINA SRIVASTVA", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "20/06/2024", "deposited": 8800.0, "returned": 0.0, "netBalance": 8800.0, "dailyTarget": 100.0, "interest": 83.99}, {"row": 342, "accNo": "SA-340", "name": "NANJI GLASS", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "01/01/2025", "deposited": 396000.0, "returned": 0.0, "netBalance": 396000.0, "dailyTarget": 1007.0, "interest": 15751.76}, {"row": 343, "accNo": "SA-341", "name": "NARENDRA GUPTA", "phone": "", "agent": "PP", "status": "HOLD", "startDate": "NOT STARTE", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 344, "accNo": "SA-342", "name": "SAHIL CHOUDHARY", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "01/05/2024", "deposited": 267200.0, "returned": 0.0, "netBalance": 267200.0, "dailyTarget": 1032.0, "interest": 9839.68}, {"row": 345, "accNo": "SA-343", "name": "JITU BHEL", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "29/04/2024", "deposited": 9200.0, "returned": 0.0, "netBalance": 9200.0, "dailyTarget": 101.0, "interest": 147.99}, {"row": 346, "accNo": "SA-344", "name": "KAVITA DEVI", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "NOT STARTE", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 347, "accNo": "SA-345", "name": "NAGESH POOJARY DURGA", "phone": "9594318139", "agent": "PP", "status": "CLOSED", "startDate": "24/02/2025", "deposited": 87500.0, "returned": 0.0, "netBalance": 87500.0, "dailyTarget": 314.0, "interest": 3035.7}, {"row": 348, "accNo": "SA-346", "name": "SAISH MAHAJAN", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "26/02/2025", "deposited": 48000.0, "returned": 0.0, "netBalance": 48000.0, "dailyTarget": 312.0, "interest": 628.6}, {"row": 349, "accNo": "SA-347", "name": "KAVYA PANDEY", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "17/09/2026", "deposited": 6100.0, "returned": 0.0, "netBalance": 6100.0, "dailyTarget": 136.0, "interest": 20.0}, {"row": 350, "accNo": "SA-348", "name": "NAGESH POOJARY SHASHI", "phone": "9594318139", "agent": "PP", "status": "CLOSED", "startDate": "20/02/2025", "deposited": 68600.0, "returned": 0.0, "netBalance": 68600.0, "dailyTarget": 200.0, "interest": 2810.39}, {"row": 351, "accNo": "SA-349", "name": "NANJI GLASS", "phone": "", "agent": "PP", "status": "HOLD", "startDate": "NOT STARTE", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 352, "accNo": "SA-350", "name": "NARENDRA SINGH", "phone": "", "agent": "PP", "status": "HOLD", "startDate": "NOT STARTE", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 353, "accNo": "SA-351", "name": "PRAKASH PANDEY", "phone": "9702631472", "agent": "PP", "status": "CLOSED", "startDate": "21/10/2025", "deposited": 29500.0, "returned": 0.0, "netBalance": 29500.0, "dailyTarget": 114.0, "interest": 793.92}, {"row": 354, "accNo": "SA-352", "name": "PRAVEEN GUPTA", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "01/04/2025", "deposited": 30000.0, "returned": 0.0, "netBalance": 30000.0, "dailyTarget": 1000.0, "interest": 0.0}, {"row": 355, "accNo": "SA-353", "name": "SHABBIR KHAN RETI", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "12/05/2024", "deposited": 189500.0, "returned": 0.0, "netBalance": 189500.0, "dailyTarget": 503.0, "interest": 7365.93}, {"row": 356, "accNo": "SA-354", "name": "KHUSBHOO SHAIKH", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "07/06/2026", "deposited": 1000.0, "returned": 0.0, "netBalance": 1000.0, "dailyTarget": 1000.0, "interest": 0.0}, {"row": 357, "accNo": "SA-355", "name": "NARENDRA GUPTA", "phone": "", "agent": "PP", "status": "HOLD", "startDate": "20/04/2025", "deposited": 6300.0, "returned": 0.0, "netBalance": 6300.0, "dailyTarget": 300.0, "interest": 22.0}, {"row": 358, "accNo": "SA-356", "name": "SATYAM MISHRA", "phone": "9324345396", "agent": "PP", "status": "CLOSED", "startDate": "10/05/2024", "deposited": 73200.0, "returned": 0.0, "netBalance": 73200.0, "dailyTarget": 215.0, "interest": 3033.03}, {"row": 359, "accNo": "SA-357", "name": "SUMIT KESARWANI", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "07/05/2024", "deposited": 11700.0, "returned": 0.0, "netBalance": 11700.0, "dailyTarget": 302.0, "interest": 1029.9}, {"row": 360, "accNo": "SA-358", "name": "KIRAN SAWANT", "phone": "8108580007", "agent": "PP", "status": "LIVE", "startDate": "01/09/2025", "deposited": 42500.0, "returned": 0.0, "netBalance": 42500.0, "dailyTarget": 100.0, "interest": 1837.82}, {"row": 361, "accNo": "SA-359", "name": "NARENDRA SINGH", "phone": "", "agent": "PP", "status": "HOLD", "startDate": "15/02/2025", "deposited": 52000.0, "returned": 0.0, "netBalance": 52000.0, "dailyTarget": 500.0, "interest": 446.62}, {"row": 362, "accNo": "SA-360", "name": "PUSHPA MAM", "phone": "9892899141", "agent": "PP", "status": "CLOSED", "startDate": "16/06/2025", "deposited": 24400.0, "returned": 0.0, "netBalance": 24400.0, "dailyTarget": 102.0, "interest": 803.92}, {"row": 363, "accNo": "SA-361", "name": "KOMAL H BHANU", "phone": "8980981852", "agent": "PP", "status": "LIVE", "startDate": "10/11/2025", "deposited": 14300.0, "returned": 0.0, "netBalance": 14300.0, "dailyTarget": 147.0, "interest": 194.65}, {"row": 364, "accNo": "SA-362", "name": "RABIYA APPA", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "17/02/2025", "deposited": 24500.0, "returned": 0.0, "netBalance": 24500.0, "dailyTarget": 100.0, "interest": 629.27}, {"row": 365, "accNo": "SA-363", "name": "KRISHIKA GUPTA", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "01/06/2026", "deposited": 48600.0, "returned": 0.0, "netBalance": 48600.0, "dailyTarget": 333.0, "interest": 652.6}, {"row": 366, "accNo": "SA-364", "name": "PRADIP DUBEY", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "04/10/2024", "deposited": 53200.0, "returned": 0.0, "netBalance": 53200.0, "dailyTarget": 200.0, "interest": 1398.53}, {"row": 367, "accNo": "SA-365", "name": "RAJENDRA BIKE", "phone": "9892697965", "agent": "PP", "status": "CLOSED", "startDate": "01/01/2025", "deposited": 73000.0, "returned": 0.0, "netBalance": 73000.0, "dailyTarget": 205.0, "interest": 2657.07}, {"row": 368, "accNo": "SA-366", "name": "SARUKH KAPDA", "phone": "9222222995", "agent": "PP", "status": "CLOSED", "startDate": "14/06/2024", "deposited": 27900.0, "returned": 0.0, "netBalance": 27900.0, "dailyTarget": 196.0, "interest": 948.57}, {"row": 369, "accNo": "SA-367", "name": "KUNAL BHANUSHALI", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "29/01/2026", "deposited": 327000.0, "returned": 0.0, "netBalance": 327000.0, "dailyTarget": 1280.0, "interest": 9759.02}, {"row": 370, "accNo": "SA-368", "name": "PRATIMA PANDEY", "phone": "9892899141", "agent": "PP", "status": "CLOSED", "startDate": "03/02/2025", "deposited": 162000.0, "returned": 0.0, "netBalance": 162000.0, "dailyTarget": 507.0, "interest": 5916.08}, {"row": 371, "accNo": "SA-369", "name": "KIRAN M DUBEY", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "24/06/2025", "deposited": 173600.0, "returned": 0.0, "netBalance": 173600.0, "dailyTarget": 500.0, "interest": 7141.29}, {"row": 372, "accNo": "SA-370", "name": "KUNAL BHANUSHALI (2}", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "25/02/2026", "deposited": 324000.0, "returned": 0.0, "netBalance": 324000.0, "dailyTarget": 1537.0, "interest": 9579.04}, {"row": 373, "accNo": "SA-371", "name": "PAYAL MORE", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "03/07/2024", "deposited": 2500.0, "returned": 0.0, "netBalance": 2500.0, "dailyTarget": 357.0, "interest": 13.33}, {"row": 374, "accNo": "SA-372", "name": "LEELADHAR GRAND PRIDE", "phone": "9867839585", "agent": "PP", "status": "LIVE", "startDate": "01/06/2026", "deposited": 112800.0, "returned": 0.0, "netBalance": 112800.0, "dailyTarget": 500.0, "interest": 1374.53}, {"row": 375, "accNo": "SA-373", "name": "PHOOLCHAND PAN", "phone": "937200196", "agent": "PP", "status": "CLOSED", "startDate": "02/03/2025", "deposited": 177000.0, "returned": 0.0, "netBalance": 177000.0, "dailyTarget": 500.0, "interest": 6569.34}, {"row": 376, "accNo": "SA-374", "name": "RAHIM BHAI", "phone": "9820535446", "agent": "PP", "status": "CLOSED", "startDate": "01/09/2024", "deposited": 81800.0, "returned": 0.0, "netBalance": 81800.0, "dailyTarget": 195.0, "interest": 4083.59}, {"row": 377, "accNo": "SA-375", "name": "RAKESH TIWARI", "phone": "9119959729", "agent": "PP", "status": "CLOSED", "startDate": "05/10/2024", "deposited": 180500.0, "returned": 0.0, "netBalance": 180500.0, "dailyTarget": 500.0, "interest": 6542.68}, {"row": 378, "accNo": "SA-376", "name": "SAKSHI SINGH", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "01/02/2025", "deposited": 115000.0, "returned": 0.0, "netBalance": 115000.0, "dailyTarget": 500.0, "interest": 2843.05}, {"row": 379, "accNo": "SA-377", "name": "KM SNEHA DUBEY", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "24/06/2025", "deposited": 173100.0, "returned": 0.0, "netBalance": 173100.0, "dailyTarget": 500.0, "interest": 7124.62}, {"row": 380, "accNo": "SA-378", "name": "LOKESH JAIN", "phone": "9833702018", "agent": "PP", "status": "LIVE", "startDate": "01/01/2026", "deposited": 151000.0, "returned": 0.0, "netBalance": 151000.0, "dailyTarget": 500.0, "interest": 4499.55}, {"row": 381, "accNo": "SA-379", "name": "NILESH PARMAR", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "12/05/2024", "deposited": 19600.0, "returned": 0.0, "netBalance": 19600.0, "dailyTarget": 121.0, "interest": 571.28}, {"row": 382, "accNo": "SA-380", "name": "PRINT HUB", "phone": "9892901211", "agent": "PP", "status": "CLOSED", "startDate": "04/08/2025", "deposited": 182000.0, "returned": 0.0, "netBalance": 182000.0, "dailyTarget": 500.0, "interest": 6669.33}, {"row": 383, "accNo": "SA-381", "name": "SHAHBAZ CHAIR", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "01/06/2024", "deposited": 127500.0, "returned": 0.0, "netBalance": 127500.0, "dailyTarget": 506.0, "interest": 4479.55}, {"row": 384, "accNo": "SA-382", "name": "LUTFAR SHAIKH", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "13/07/2026", "deposited": 11100.0, "returned": 0.0, "netBalance": 11100.0, "dailyTarget": 100.0, "interest": 99.32}, {"row": 385, "accNo": "SA-383", "name": "PRAKASH SALUNKHE", "phone": "9833995798", "agent": "PP", "status": "CLOSED", "startDate": "15/06/2024", "deposited": 20200.0, "returned": 0.0, "netBalance": 20200.0, "dailyTarget": 174.0, "interest": 531.28}, {"row": 386, "accNo": "SA-384", "name": "SHAIBAAZ J SHAIKH", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "06/02/2025", "deposited": 7300.0, "returned": 0.0, "netBalance": 7300.0, "dailyTarget": 100.0, "interest": 44.0}, {"row": 387, "accNo": "SA-385", "name": "SHRIPRAKASH PANDEY", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "15/04/2024", "deposited": 190500.0, "returned": 0.0, "netBalance": 190500.0, "dailyTarget": 501.0, "interest": 7365.93}, {"row": 388, "accNo": "SA-386", "name": "SUNIL DRYFRUIT", "phone": "8169485934", "agent": "PP", "status": "CLOSED", "startDate": "12/05/2024", "deposited": 700.0, "returned": 0.0, "netBalance": 700.0, "dailyTarget": 100.0, "interest": 175.32}, {"row": 389, "accNo": "SA-387", "name": "LUTFAR SHAIKH", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "NOT STARTE", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 390, "accNo": "SA-388", "name": "RAJESH MADYE", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "18/06/2025", "deposited": 12000.0, "returned": 0.0, "netBalance": 12000.0, "dailyTarget": 160.0, "interest": 75.99}, {"row": 391, "accNo": "SA-389", "name": "MAHADEV ALAT", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "13/04/2026", "deposited": 1700.0, "returned": 0.0, "netBalance": 1700.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 392, "accNo": "SA-390", "name": "PREMRISHI SINGH", "phone": "9323002244", "agent": "PP", "status": "CLOSED", "startDate": "23/06/2025", "deposited": 171500.0, "returned": 0.0, "netBalance": 171500.0, "dailyTarget": 500.0, "interest": 5896.08}, {"row": 393, "accNo": "SA-391", "name": "MAHEK SHAIKH", "phone": "8070400386", "agent": "PP", "status": "LIVE", "startDate": "01/06/2026", "deposited": 76500.0, "returned": 0.0, "netBalance": 76500.0, "dailyTarget": 500.0, "interest": 1016.57}, {"row": 394, "accNo": "SA-392", "name": "RAJESH KAPDA", "phone": "9172820133", "agent": "PP", "status": "CLOSED", "startDate": "01/11/2025", "deposited": 13500.0, "returned": 0.0, "netBalance": 13500.0, "dailyTarget": 500.0, "interest": 0.0}, {"row": 395, "accNo": "SA-393", "name": "SHAMSUDDIN SHAIKH", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "19/05/2024", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 1000.0, "interest": 0.0}, {"row": 396, "accNo": "SA-394", "name": "AJEET PANDEY", "phone": "8850802254", "agent": "PP", "status": "CLOSED", "startDate": "20/05/2024", "deposited": 23700.0, "returned": 0.0, "netBalance": 23700.0, "dailyTarget": 199.0, "interest": 305.3}, {"row": 397, "accNo": "SA-395", "name": "MAHESH VISHWAKARMA", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "NOT STARTE", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 398, "accNo": "SA-396", "name": "PRAVIN GALPHADE", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "11/06/2024", "deposited": 26000.0, "returned": 0.0, "netBalance": 26000.0, "dailyTarget": 1040.0, "interest": 59.99}, {"row": 399, "accNo": "SA-397", "name": "MANISHA KSHIRSAGAR", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "NOT STARTE", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 400, "accNo": "SA-398", "name": "PREMA GAUDA", "phone": "8879800750", "agent": "PP", "status": "HOLD", "startDate": "02/10/2024", "deposited": 2000.0, "returned": 0.0, "netBalance": 2000.0, "dailyTarget": 500.0, "interest": 96.66}, {"row": 401, "accNo": "SA-399", "name": "IRSHAD SHAIKH", "phone": "", "agent": "PP", "status": "HOLD", "startDate": "22/05/2024", "deposited": 400.0, "returned": 0.0, "netBalance": 400.0, "dailyTarget": 200.0, "interest": 0.0}, {"row": 402, "accNo": "SA-400", "name": "MANJU .A. JAIWAL", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "NOT STARTE", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 403, "accNo": "SA-401", "name": "SANTOSH SINGH", "phone": "8779432266", "agent": "PP", "status": "CLOSED", "startDate": "01/09/2024", "deposited": 39500.0, "returned": 0.0, "netBalance": 39500.0, "dailyTarget": 100.0, "interest": 1577.84}, {"row": 404, "accNo": "SA-402", "name": "SHOIBH CHAUDHARY KHERANI", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "01/05/2025", "deposited": 61000.0, "returned": 0.0, "netBalance": 61000.0, "dailyTarget": 1000.0, "interest": 206.65}, {"row": 405, "accNo": "SA-403", "name": "MANSI JADHAV", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "NOT STARTE", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 406, "accNo": "SA-404", "name": "SUMIT KESARWANI", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "20/10/2024", "deposited": 33900.0, "returned": 0.0, "netBalance": 33900.0, "dailyTarget": 300.0, "interest": 395.96}, {"row": 407, "accNo": "SA-405", "name": "SUMIT KESARWANI", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "NOT STARTE", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 408, "accNo": "SA-406", "name": "MANSI YADAV", "phone": "7738952529", "agent": "PP", "status": "LIVE", "startDate": "01/02/2026", "deposited": 121200.0, "returned": 0.0, "netBalance": 121200.0, "dailyTarget": 393.0, "interest": 3133.02}, {"row": 409, "accNo": "SA-407", "name": "SARUKH SALOON", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "04/02/2025", "deposited": 7000.0, "returned": 0.0, "netBalance": 7000.0, "dailyTarget": 100.0, "interest": 260.64}, {"row": 410, "accNo": "SA-408", "name": "MANUWAR  SHAIKH", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "10/02/2026", "deposited": 3300.0, "returned": 0.0, "netBalance": 3300.0, "dailyTarget": 114.0, "interest": 15.33}, {"row": 411, "accNo": "SA-409", "name": "RAHUL DUBEY", "phone": "9169403606", "agent": "PP", "status": "HOLD", "startDate": "05/02/2025", "deposited": 1000.0, "returned": 0.0, "netBalance": 1000.0, "dailyTarget": 500.0, "interest": 0.0}, {"row": 412, "accNo": "SA-410", "name": "RAKESH TIWARI", "phone": "9119959729", "agent": "PP", "status": "CLOSED", "startDate": "01/10/2025", "deposited": 167500.0, "returned": 0.0, "netBalance": 167500.0, "dailyTarget": 500.0, "interest": 5572.78}, {"row": 413, "accNo": "SA-411", "name": "MARUTI DHOTARE", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "01/05/2026", "deposited": 3100.0, "returned": 0.0, "netBalance": 3100.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 414, "accNo": "SA-412", "name": "MAYANK ONE N ONE", "phone": "9773789653", "agent": "PP", "status": "LIVE", "startDate": "11/04/2026", "deposited": 84500.0, "returned": 0.0, "netBalance": 84500.0, "dailyTarget": 500.0, "interest": 1283.21}, {"row": 415, "accNo": "SA-413", "name": "SALAHUDDIN KELA", "phone": "", "agent": "PP", "status": "HOLD", "startDate": "NOT STARTE", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 416, "accNo": "SA-414", "name": "MEHNUDIN KHAN", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "NOT STARTE", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 417, "accNo": "SA-415", "name": "SUDAM SAHIL", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "11/06/2024", "deposited": 31000.0, "returned": 0.0, "netBalance": 31000.0, "dailyTarget": 1000.0, "interest": 99.99}, {"row": 418, "accNo": "SA-416", "name": "MOD GUFRAN SHAIKH", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "NOT STARTE", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 419, "accNo": "SA-417", "name": "RAVI GAIKWAD", "phone": "9769847341", "agent": "PP", "status": "CLOSED", "startDate": "27/01/2025", "deposited": 86400.0, "returned": 0.0, "netBalance": 86400.0, "dailyTarget": 203.0, "interest": 3766.29}, {"row": 420, "accNo": "SA-418", "name": "MOH RAFIK AHAMAD", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "NOT STARTE", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 421, "accNo": "SA-419", "name": "BABLU SHARAMA", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "01/06/2024", "deposited": 57400.0, "returned": 0.0, "netBalance": 57400.0, "dailyTarget": 200.0, "interest": 1734.49}, {"row": 422, "accNo": "SA-420", "name": "MOHAN BHANUSHALI", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "01/06/2026", "deposited": 6700.0, "returned": 0.0, "netBalance": 6700.0, "dailyTarget": 100.0, "interest": 58.66}, {"row": 423, "accNo": "SA-421", "name": "ROSHAN MANIHAR", "phone": "9819100222", "agent": "PP", "status": "CLOSED", "startDate": "16/02/2025", "deposited": 1000.0, "returned": 0.0, "netBalance": 1000.0, "dailyTarget": 1000.0, "interest": 0.0}, {"row": 424, "accNo": "SA-422", "name": "ROSHAN MANIHAR", "phone": "9819100222", "agent": "PP", "status": "CLOSED", "startDate": "30/01/2025", "deposited": 540700.0, "returned": 0.0, "netBalance": 540700.0, "dailyTarget": 1007.0, "interest": 28907.11}, {"row": 425, "accNo": "SA-423", "name": "SHASHIKANT SHETTY", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "02/04/2025", "deposited": 31850.0, "returned": 0.0, "netBalance": 31850.0, "dailyTarget": 134.0, "interest": 712.6}, {"row": 426, "accNo": "SA-424", "name": "MOHD IMRAN", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "01/06/2026", "deposited": 27200.0, "returned": 0.0, "netBalance": 27200.0, "dailyTarget": 100.0, "interest": 315.97}, {"row": 427, "accNo": "SA-425", "name": "ROSHAN MORE", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "03/07/2024", "deposited": 2200.0, "returned": 0.0, "netBalance": 2200.0, "dailyTarget": 314.0, "interest": 13.33}, {"row": 428, "accNo": "SA-426", "name": "MUKESH PANI", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "01/06/2024", "deposited": 37200.0, "returned": 0.0, "netBalance": 37200.0, "dailyTarget": 200.0, "interest": 851.91}, {"row": 429, "accNo": "SA-427", "name": "MOHD IMRAN SIDD", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "01/08/2025", "deposited": 10600.0, "returned": 0.0, "netBalance": 10600.0, "dailyTarget": 142.0, "interest": 60.66}, {"row": 430, "accNo": "SA-428", "name": "ROSHAN MANIHAR", "phone": "9819100222", "agent": "PP", "status": "CLOSED", "startDate": "01/02/2026", "deposited": 181000.0, "returned": 0.0, "netBalance": 181000.0, "dailyTarget": 1000.0, "interest": 2973.04}, {"row": 431, "accNo": "SA-429", "name": "SATYAM MISHRA", "phone": "9324345396", "agent": "PP", "status": "CLOSED", "startDate": "11/05/2025", "deposited": 83200.0, "returned": 0.0, "netBalance": 83200.0, "dailyTarget": 200.0, "interest": 3531.65}, {"row": 432, "accNo": "SA-430", "name": "SHIVDHANI VERMA", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "01/08/2025", "deposited": 5200.0, "returned": 0.0, "netBalance": 5200.0, "dailyTarget": 100.0, "interest": 20.0}, {"row": 433, "accNo": "SA-431", "name": "VIKKY YADAV", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "01/08/2024", "deposited": 25400.0, "returned": 0.0, "netBalance": 25400.0, "dailyTarget": 110.0, "interest": 725.26}, {"row": 434, "accNo": "SA-432", "name": "MOHD ISMAIL", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "01/06/2026", "deposited": 30600.0, "returned": 0.0, "netBalance": 30600.0, "dailyTarget": 200.0, "interest": 406.63}, {"row": 435, "accNo": "SA-433", "name": "SADIK SHAIKH", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "18/09/2024", "deposited": 7100.0, "returned": 0.0, "netBalance": 7100.0, "dailyTarget": 101.0, "interest": 83.99}, {"row": 436, "accNo": "SA-434", "name": "TABASSUM J KHAN T-ONE PARK", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "11/01/2025", "deposited": 41800.0, "returned": 0.0, "netBalance": 41800.0, "dailyTarget": 210.0, "interest": 815.92}, {"row": 437, "accNo": "SA-435", "name": "MOHD JUNED", "phone": "9082028928", "agent": "PP", "status": "LIVE", "startDate": "13/08/2025", "deposited": 41682.0, "returned": 0.0, "netBalance": 41682.0, "dailyTarget": 200.0, "interest": 4028.93}, {"row": 438, "accNo": "SA-436", "name": "SABNAM KHAN", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "14/03/2026", "deposited": 25800.0, "returned": 0.0, "netBalance": 25800.0, "dailyTarget": 179.0, "interest": 329.3}, {"row": 439, "accNo": "SA-437", "name": "MOHD KYAMUDDIN", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "01/06/2026", "deposited": 12200.0, "returned": 0.0, "netBalance": 12200.0, "dailyTarget": 100.0, "interest": 121.99}, {"row": 440, "accNo": "SA-438", "name": "SACHIN KAMBLE", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "28/01/2026", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 102.0, "interest": 0.0}, {"row": 441, "accNo": "SA-439", "name": "MOHD ZAHID", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "10/01/2026", "deposited": 4100.0, "returned": 0.0, "netBalance": 4100.0, "dailyTarget": 103.0, "interest": 29.33}, {"row": 442, "accNo": "SA-440", "name": "SHOBHANATH YADAV", "phone": "9969377255", "agent": "PP", "status": "CLOSED", "startDate": "30/03/2025", "deposited": 138000.0, "returned": 0.0, "netBalance": 138000.0, "dailyTarget": 500.0, "interest": 4612.87}, {"row": 443, "accNo": "SA-441", "name": "SUJAL SINGH", "phone": "9820484373", "agent": "PP", "status": "CLOSED", "startDate": "01/02/2025", "deposited": 115000.0, "returned": 0.0, "netBalance": 115000.0, "dailyTarget": 500.0, "interest": 2843.05}, {"row": 444, "accNo": "SA-442", "name": "NAGESH SHUKLA", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "NOT STARTE", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 445, "accNo": "SA-443", "name": "MOHD.JUNED SHAH", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "28/07/2026", "deposited": 48000.0, "returned": 0.0, "netBalance": 48000.0, "dailyTarget": 500.0, "interest": 346.63}, {"row": 446, "accNo": "SA-444", "name": "SALAHUDDIN", "phone": "", "agent": "PP", "status": "HOLD", "startDate": "04/08/2024", "deposited": 800.0, "returned": 0.0, "netBalance": 800.0, "dailyTarget": 200.0, "interest": 0.0}, {"row": 447, "accNo": "SA-445", "name": "SALAHUDDIN KELA", "phone": "", "agent": "PP", "status": "HOLD", "startDate": "02/05/2025", "deposited": 16000.0, "returned": 0.0, "netBalance": 16000.0, "dailyTarget": 516.0, "interest": 6.67}, {"row": 448, "accNo": "SA-446", "name": "SUNIL DRYFRUIT", "phone": "8169485934", "agent": "PP", "status": "CLOSED", "startDate": "08/09/2024", "deposited": 35400.0, "returned": 0.0, "netBalance": 35400.0, "dailyTarget": 101.0, "interest": 1273.21}, {"row": 449, "accNo": "SA-447", "name": "SUYEB B KHAN", "phone": "9082028928", "agent": "PP", "status": "CLOSED", "startDate": "23/05/2025", "deposited": 42500.0, "returned": 0.0, "netBalance": 42500.0, "dailyTarget": 290.0, "interest": 724.59}, {"row": 450, "accNo": "SA-448", "name": "TUFAIL AHMED", "phone": "9702971884", "agent": "PP", "status": "CLOSED", "startDate": "03/06/2024", "deposited": 197500.0, "returned": 0.0, "netBalance": 197500.0, "dailyTarget": 503.0, "interest": 7919.21}, {"row": 451, "accNo": "SA-449", "name": "MOHMAD FIROJ", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "NOT STARTE", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 452, "accNo": "SA-450", "name": "SAMREEN SHAIKH", "phone": "", "agent": "PP", "status": "HOLD", "startDate": "09/08/2025", "deposited": 2300.0, "returned": 0.0, "netBalance": 2300.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 453, "accNo": "SA-451", "name": "SHIVSHANKAR GUPTA", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "18/07/2024", "deposited": 482000.0, "returned": 0.0, "netBalance": 482000.0, "dailyTarget": 1000.0, "interest": 25670.77}, {"row": 454, "accNo": "SA-452", "name": "NAFIS .R.KHAN", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "16/06/2026", "deposited": 59300.0, "returned": 0.0, "netBalance": 59300.0, "dailyTarget": 733.0, "interest": 767.26}, {"row": 455, "accNo": "SA-453", "name": "NIRAJ TEA", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "03/06/2024", "deposited": 37200.0, "returned": 0.0, "netBalance": 37200.0, "dailyTarget": 202.0, "interest": 851.91}, {"row": 456, "accNo": "SA-454", "name": "SAMEER (RAVI)", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "02/10/2024", "deposited": 8800.0, "returned": 0.0, "netBalance": 8800.0, "dailyTarget": 200.0, "interest": 38.66}, {"row": 457, "accNo": "SA-455", "name": "SIDDHARTH SONKAMBLE", "phone": "9768442775", "agent": "PP", "status": "CLOSED", "startDate": "26/01/2025", "deposited": 32100.0, "returned": 0.0, "netBalance": 32100.0, "dailyTarget": 100.0, "interest": 1025.9}, {"row": 458, "accNo": "SA-456", "name": "VIKRAM VP", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "01/07/2024", "deposited": 63700.0, "returned": 0.0, "netBalance": 63700.0, "dailyTarget": 175.0, "interest": 2068.46}, {"row": 459, "accNo": "SA-457", "name": "NAGENDRA YADAV 1", "phone": "9869141508", "agent": "PP", "status": "LIVE", "startDate": "01/02/2026", "deposited": 51500.0, "returned": 0.0, "netBalance": 51500.0, "dailyTarget": 179.0, "interest": 1337.87}, {"row": 460, "accNo": "SA-458", "name": "SANDIP CHANDIKAR", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "11/06/2024", "deposited": 9000.0, "returned": 0.0, "netBalance": 9000.0, "dailyTarget": 1000.0, "interest": 0.0}, {"row": 461, "accNo": "SA-459", "name": "SHIVRAJ SOLANKI", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "01/11/2024", "deposited": 63700.0, "returned": 0.0, "netBalance": 63700.0, "dailyTarget": 506.0, "interest": 1019.9}, {"row": 462, "accNo": "SA-460", "name": "SHOIBH CHAUDHARY KHERANI", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "01/07/2025", "deposited": 78500.0, "returned": 0.0, "netBalance": 78500.0, "dailyTarget": 500.0, "interest": 1183.22}, {"row": 463, "accNo": "SA-461", "name": "NAGESH DURGA", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "01/03/2026", "deposited": 73500.0, "returned": 0.0, "netBalance": 73500.0, "dailyTarget": 300.0, "interest": 1713.83}, {"row": 464, "accNo": "SA-462", "name": "SRIPRAKASH PANDEY", "phone": "9969377255", "agent": "PP", "status": "CLOSED", "startDate": "01/05/2025", "deposited": 198000.0, "returned": 0.0, "netBalance": 198000.0, "dailyTarget": 500.0, "interest": 7942.54}, {"row": 465, "accNo": "SA-463", "name": "NAJBU NISHA", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "NOT STARTE", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 466, "accNo": "SA-464", "name": "SANJAY SALOON", "phone": "9167303621", "agent": "PP", "status": "CLOSED", "startDate": "29/04/2025", "deposited": 45500.0, "returned": 0.0, "netBalance": 45500.0, "dailyTarget": 100.0, "interest": 2133.79}, {"row": 467, "accNo": "SA-465", "name": "SANKET DHANWAT", "phone": "9702711720", "agent": "PP", "status": "HOLD", "startDate": "15/10/2025", "deposited": 29500.0, "returned": 0.0, "netBalance": 29500.0, "dailyTarget": 203.0, "interest": 543.95}, {"row": 468, "accNo": "SA-466", "name": "NAJMA .B BARBAR", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "NOT STARTE", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 469, "accNo": "SA-467", "name": "SHABBIR KHAN RETI", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "01/06/2025", "deposited": 197500.0, "returned": 0.0, "netBalance": 197500.0, "dailyTarget": 500.0, "interest": 7919.21}, {"row": 470, "accNo": "SA-468", "name": "SUDEER SHETTY", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "18/01/2026", "deposited": 15500.0, "returned": 0.0, "netBalance": 15500.0, "dailyTarget": 500.0, "interest": 769.92}, {"row": 471, "accNo": "SA-469", "name": "TAHIR CHIRAGNAGAR", "phone": "9833972668", "agent": "PP", "status": "CLOSED", "startDate": "21/03/2025", "deposited": 51300.0, "returned": 0.0, "netBalance": 51300.0, "dailyTarget": 300.0, "interest": 999.9}, {"row": 472, "accNo": "SA-470", "name": "NANDALAL JAISWAL", "phone": "9892348344", "agent": "PP", "status": "LIVE", "startDate": "01/08/2026", "deposited": 68000.0, "returned": 0.0, "netBalance": 68000.0, "dailyTarget": 1000.0, "interest": 293.3}, {"row": 473, "accNo": "SA-471", "name": "TAHIR GHATKOPAR", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "21/03/2025", "deposited": 46800.0, "returned": 0.0, "netBalance": 46800.0, "dailyTarget": 300.0, "interest": 955.9}, {"row": 474, "accNo": "SA-472", "name": "NANDALAL JAISWAL", "phone": "9892348344", "agent": "PP", "status": "LIVE", "startDate": "01/08/2026", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 1000.0, "interest": 0.0}, {"row": 475, "accNo": "SA-473", "name": "NATIONAL MEDICAL", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "20/03/2026", "deposited": 21000.0, "returned": 0.0, "netBalance": 21000.0, "dailyTarget": 500.0, "interest": 40.0}, {"row": 476, "accNo": "SA-474", "name": "MOHD IMRAN", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "09/06/2024", "deposited": 2400.0, "returned": 0.0, "netBalance": 2400.0, "dailyTarget": 200.0, "interest": 321.3}, {"row": 477, "accNo": "SA-475", "name": "NATIONAL MEDICAL 2", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "20/03/2026", "deposited": 21000.0, "returned": 0.0, "netBalance": 21000.0, "dailyTarget": 500.0, "interest": 40.0}, {"row": 478, "accNo": "SA-476", "name": "SAYYED WAJID", "phone": "", "agent": "PP", "status": "HOLD", "startDate": "15/11/2025", "deposited": 1200.0, "returned": 0.0, "netBalance": 1200.0, "dailyTarget": 150.0, "interest": 0.0}, {"row": 479, "accNo": "SA-477", "name": "NIDHI DAIRY", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "06/11/2025", "deposited": 69700.0, "returned": 0.0, "netBalance": 69700.0, "dailyTarget": 190.0, "interest": 2424.42}, {"row": 480, "accNo": "SA-478", "name": "SHUBHAM PATIL", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "11/07/2025", "deposited": 183000.0, "returned": 0.0, "netBalance": 183000.0, "dailyTarget": 500.0, "interest": 7535.91}, {"row": 481, "accNo": "SA-479", "name": "NIKITA SHAH", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "17/09/2026", "deposited": 7600.0, "returned": 0.0, "netBalance": 7600.0, "dailyTarget": 169.0, "interest": 9.33}, {"row": 482, "accNo": "SA-480", "name": "SHAKSHI SINGH", "phone": "9820484373", "agent": "PP", "status": "HOLD", "startDate": "01/10/2025", "deposited": 28000.0, "returned": 0.0, "netBalance": 28000.0, "dailyTarget": 500.0, "interest": 103.32}, {"row": 483, "accNo": "SA-481", "name": "SHANTILAL BHANUSHALI", "phone": "9004800312", "agent": "PP", "status": "HOLD", "startDate": "06/07/2024", "deposited": 11600.0, "returned": 0.0, "netBalance": 11600.0, "dailyTarget": 157.0, "interest": 107.32}, {"row": 484, "accNo": "SA-482", "name": "SHARAD SHUKLA", "phone": "9892686565", "agent": "PP", "status": "CLOSED", "startDate": "04/02/2025", "deposited": 72200.0, "returned": 0.0, "netBalance": 72200.0, "dailyTarget": 200.0, "interest": 2595.74}, {"row": 485, "accNo": "SA-483", "name": "NIRMAL MURMU", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "13/07/2026", "deposited": 11100.0, "returned": 0.0, "netBalance": 11100.0, "dailyTarget": 100.0, "interest": 99.32}, {"row": 486, "accNo": "SA-484", "name": "NISHA S SINGH", "phone": "9322839456", "agent": "PP", "status": "LIVE", "startDate": "07/05/2025", "deposited": 274500.0, "returned": 0.0, "netBalance": 274500.0, "dailyTarget": 500.0, "interest": 15558.44}, {"row": 487, "accNo": "SA-485", "name": "SUSHMA R YADAV", "phone": "9594580418", "agent": "PP", "status": "CLOSED", "startDate": "02/04/2025", "deposited": 42600.0, "returned": 0.0, "netBalance": 42600.0, "dailyTarget": 100.0, "interest": 1848.48}, {"row": 488, "accNo": "SA-486", "name": "NOORU JAHAN SHAIKH", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "02/06/2026", "deposited": 1020.0, "returned": 0.0, "netBalance": 1020.0, "dailyTarget": 44.0, "interest": 0.0}, {"row": 489, "accNo": "SA-487", "name": "SHASHIKANT SHETTY 2", "phone": "9867839585", "agent": "PP", "status": "CLOSED", "startDate": "16/08/2025", "deposited": 51800.0, "returned": 0.0, "netBalance": 51800.0, "dailyTarget": 156.0, "interest": 1307.87}, {"row": 490, "accNo": "SA-488", "name": "VINOD PASWAN", "phone": "9892664075", "agent": "PP", "status": "CLOSED", "startDate": "14/10/2024", "deposited": 60600.0, "returned": 0.0, "netBalance": 60600.0, "dailyTarget": 200.0, "interest": 2153.12}, {"row": 491, "accNo": "SA-489", "name": "NUSRAT SHAH", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "NOT STARTE", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 492, "accNo": "SA-490", "name": "NAGESH SHUKLA", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "20/06/2024", "deposited": 150715.0, "returned": 0.0, "netBalance": 150715.0, "dailyTarget": 547.0, "interest": 4956.17}, {"row": 493, "accNo": "SA-491", "name": "PADAMCHARAN SAHU", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "NOT STARTE", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 494, "accNo": "SA-492", "name": "SOMNATH SINDHE", "phone": "9967348148", "agent": "PP", "status": "CLOSED", "startDate": "10/03/2025", "deposited": 11300.0, "returned": 0.0, "netBalance": 11300.0, "dailyTarget": 100.0, "interest": 104.66}, {"row": 495, "accNo": "SA-493", "name": "TAHIR CHIRAGNAGAR", "phone": "9833972668", "agent": "PP", "status": "CLOSED", "startDate": "15/09/2025", "deposited": 18900.0, "returned": 0.0, "netBalance": 18900.0, "dailyTarget": 300.0, "interest": 193.98}, {"row": 496, "accNo": "SA-494", "name": "PANKAJ JAISWAL", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "NOT STARTE", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 497, "accNo": "SA-495", "name": "SHIVSHANKAR MISHRA", "phone": "9920898291", "agent": "PP", "status": "HOLD", "startDate": "22/09/2024", "deposited": 600.0, "returned": 0.0, "netBalance": 600.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 498, "accNo": "SA-496", "name": "SOHEB  KHAIRANI", "phone": "9706755259", "agent": "PP", "status": "CLOSED", "startDate": "01/04/2026", "deposited": 109000.0, "returned": 0.0, "netBalance": 109000.0, "dailyTarget": 857.0, "interest": 953.24}, {"row": 499, "accNo": "SA-497", "name": "TAHIR STATION", "phone": "9833972668", "agent": "PP", "status": "CLOSED", "startDate": "15/09/2025", "deposited": 18000.0, "returned": 0.0, "netBalance": 18000.0, "dailyTarget": 300.0, "interest": 103.99}, {"row": 500, "accNo": "SA-498", "name": "PHOOLCHAND PAN", "phone": "937200196", "agent": "PP", "status": "LIVE", "startDate": "08/03/2026", "deposited": 117500.0, "returned": 0.0, "netBalance": 117500.0, "dailyTarget": 500.0, "interest": 2649.74}, {"row": 501, "accNo": "SA-499", "name": "SOHEB  KHAIRANI", "phone": "9706755259", "agent": "PP", "status": "CLOSED", "startDate": "24/11/2025", "deposited": 117500.0, "returned": 0.0, "netBalance": 117500.0, "dailyTarget": 768.0, "interest": 1419.86}, {"row": 502, "accNo": "SA-500", "name": "SUBHASH PRAJAPATI", "phone": "9594780447", "agent": "PP", "status": "CLOSED", "startDate": "08/03/2025", "deposited": 36400.0, "returned": 0.0, "netBalance": 36400.0, "dailyTarget": 100.0, "interest": 1339.2}, {"row": 503, "accNo": "SA-501", "name": "PINKEY DEVI", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "22/06/2026", "deposited": 19200.0, "returned": 0.0, "netBalance": 19200.0, "dailyTarget": 556.0, "interest": 294.64}, {"row": 504, "accNo": "SA-502", "name": "PANKAJ VERMA", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "01/07/2024", "deposited": -2700.0, "returned": 0.0, "netBalance": -2700.0, "dailyTarget": 532.0, "interest": 0.0}, {"row": 505, "accNo": "SA-503", "name": "POOLKUMARI PASWAN", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "NOT STARTE", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 506, "accNo": "SA-504", "name": "SOHEB  KHAIRANI", "phone": "9706755259", "agent": "PP", "status": "CLOSED", "startDate": "01/08/2026", "deposited": 61000.0, "returned": 0.0, "netBalance": 61000.0, "dailyTarget": 1000.0, "interest": 206.65}, {"row": 507, "accNo": "SA-505", "name": "PRAKASH CHAVAN", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "01/07/2024", "deposited": 15800.0, "returned": 0.0, "netBalance": 15800.0, "dailyTarget": 103.0, "interest": 307.3}, {"row": 508, "accNo": "SA-506", "name": "POOLSUN SHAH", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "NOT STARTE", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 509, "accNo": "SA-507", "name": "SOHEB CHAUDHARY", "phone": "", "agent": "PP", "status": "HOLD", "startDate": "20/04/2025", "deposited": 11000.0, "returned": 0.0, "netBalance": 11000.0, "dailyTarget": 1000.0, "interest": 0.0}, {"row": 510, "accNo": "SA-508", "name": "PRACHI THORAT", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "NOT STARTE", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 511, "accNo": "SA-509", "name": "SUJAL SINGH", "phone": "9820484373", "agent": "PP", "status": "HOLD", "startDate": "01/10/2025", "deposited": 28000.0, "returned": 0.0, "netBalance": 28000.0, "dailyTarget": 500.0, "interest": 103.32}, {"row": 512, "accNo": "SA-510", "name": "SWARNI PATIL", "phone": "9920804543", "agent": "PP", "status": "CLOSED", "startDate": "11/07/2025", "deposited": 183000.0, "returned": 0.0, "netBalance": 183000.0, "dailyTarget": 500.0, "interest": 7535.91}, {"row": 513, "accNo": "SA-511", "name": "VINOD SONI", "phone": "9867238932", "agent": "PP", "status": "CLOSED", "startDate": "01/01/2025", "deposited": 36400.0, "returned": 0.0, "netBalance": 36400.0, "dailyTarget": 100.0, "interest": 1331.2}, {"row": 514, "accNo": "SA-512", "name": "PRAKSH PANDEY", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "01/07/2026", "deposited": 17900.0, "returned": 0.0, "netBalance": 17900.0, "dailyTarget": 146.0, "interest": 235.31}, {"row": 515, "accNo": "SA-513", "name": "SONIYA PARLOUR", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "01/06/2024", "deposited": 11100.0, "returned": 0.0, "netBalance": 11100.0, "dailyTarget": 370.0, "interest": 131.99}, {"row": 516, "accNo": "SA-514", "name": "TULSIRAM SARODE", "phone": "", "agent": "PP", "status": "HOLD", "startDate": "22/09/2025", "deposited": 900.0, "returned": 0.0, "netBalance": 900.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 517, "accNo": "SA-515", "name": "ZAHID ALI PLY", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "01/01/2025", "deposited": 19300.0, "returned": 0.0, "netBalance": 19300.0, "dailyTarget": 157.0, "interest": 294.64}, {"row": 518, "accNo": "SA-516", "name": "PRAMOD SAROJ", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "NOT STARTE", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 519, "accNo": "SA-517", "name": "PRATIMA PANDEY", "phone": "9892899141", "agent": "PP", "status": "LIVE", "startDate": "01/02/2026", "deposited": 134000.0, "returned": 0.0, "netBalance": 134000.0, "dailyTarget": 500.0, "interest": 3552.98}, {"row": 520, "accNo": "SA-518", "name": "SUBHASH RETI", "phone": "9869958652", "agent": "PP", "status": "HOLD", "startDate": "01/06/2024", "deposited": 2000.0, "returned": 0.0, "netBalance": 2000.0, "dailyTarget": 200.0, "interest": 12.0}, {"row": 521, "accNo": "SA-519", "name": "SUNITA JAISWAL", "phone": "", "agent": "PP", "status": "HOLD", "startDate": "15/11/2025", "deposited": 1500.0, "returned": 0.0, "netBalance": 1500.0, "dailyTarget": 100.0, "interest": 0.67}, {"row": 522, "accNo": "SA-520", "name": "PREETI RAJU KAMBLE", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "NOT STARTE", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 523, "accNo": "SA-521", "name": "PREMRISHI SINGH", "phone": "9323002244", "agent": "PP", "status": "LIVE", "startDate": "01/06/2026", "deposited": 76500.0, "returned": 0.0, "netBalance": 76500.0, "dailyTarget": 500.0, "interest": 1016.57}, {"row": 524, "accNo": "SA-522", "name": "PRINT HUB", "phone": "9892901211", "agent": "PP", "status": "LIVE", "startDate": "01/08/2026", "deposited": 46000.0, "returned": 0.0, "netBalance": 46000.0, "dailyTarget": 500.0, "interest": 306.64}, {"row": 525, "accNo": "SA-523", "name": "SULEMAN GYM", "phone": "9930570014", "agent": "PP", "status": "HOLD", "startDate": "09/01/2025", "deposited": 2000.0, "returned": 0.0, "netBalance": 2000.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 526, "accNo": "SA-524", "name": "VIKRAM VADAPAV", "phone": "9920707449", "agent": "PP", "status": "CLOSED", "startDate": "01/07/2025", "deposited": 108400.0, "returned": 0.0, "netBalance": 108400.0, "dailyTarget": 300.0, "interest": 3950.94}, {"row": 527, "accNo": "SA-525", "name": "PRITEE RAJGOR", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "23/02/2026", "deposited": 25900.0, "returned": 0.0, "netBalance": 25900.0, "dailyTarget": 108.0, "interest": 641.27}, {"row": 528, "accNo": "SA-526", "name": "PRIYANKA KEVAT", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "NOT STARTE", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 529, "accNo": "SA-527", "name": "TABBASUM KHAN TONE PARK", "phone": "9920949096", "agent": "PP", "status": "CLOSED", "startDate": "01/08/2025", "deposited": 45400.0, "returned": 0.0, "netBalance": 45400.0, "dailyTarget": 200.0, "interest": 1139.89}, {"row": 530, "accNo": "SA-528", "name": "PRIYANKA TIWARI", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "15/06/2026", "deposited": 600.0, "returned": 0.0, "netBalance": 600.0, "dailyTarget": 600.0, "interest": 0.0}, {"row": 531, "accNo": "SA-529", "name": "BIRENDRA SHUKLA", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "01/08/2024", "deposited": 6400.0, "returned": 0.0, "netBalance": 6400.0, "dailyTarget": 200.0, "interest": 41.33}, {"row": 532, "accNo": "SA-530", "name": "PUNIT JAIN", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "20/09/2026", "deposited": 2200.0, "returned": 0.0, "netBalance": 2200.0, "dailyTarget": 200.0, "interest": 0.0}, {"row": 533, "accNo": "SA-531", "name": "SUNIL SHETTY", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "08/08/2024", "deposited": 10000.0, "returned": 0.0, "netBalance": 10000.0, "dailyTarget": 1000.0, "interest": 0.0}, {"row": 534, "accNo": "SA-532", "name": "PUSHPA MAM", "phone": "9892899141", "agent": "PP", "status": "LIVE", "startDate": "01/06/2026", "deposited": 10100.0, "returned": 0.0, "netBalance": 10100.0, "dailyTarget": 100.0, "interest": 131.32}, {"row": 535, "accNo": "SA-533", "name": "PUTLA CHAUGULE", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "02/06/2026", "deposited": 900.0, "returned": 0.0, "netBalance": 900.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 536, "accNo": "SA-534", "name": "SURENDRA GUPTA", "phone": "9833902335", "agent": "PP", "status": "CLOSED", "startDate": "05/06/2024", "deposited": 13010.0, "returned": 0.0, "netBalance": 13010.0, "dailyTarget": 101.0, "interest": 406.36}, {"row": 537, "accNo": "SA-535", "name": "TUFAIL AHMED", "phone": "9702971884", "agent": "PP", "status": "CLOSED", "startDate": "01/07/2025", "deposited": 121500.0, "returned": 0.0, "netBalance": 121500.0, "dailyTarget": 500.0, "interest": 2866.38}, {"row": 538, "accNo": "SA-536", "name": "RAGHUBAR T. GUPTA", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "01/05/2026", "deposited": 184000.0, "returned": 0.0, "netBalance": 184000.0, "dailyTarget": 1000.0, "interest": 3066.36}, {"row": 539, "accNo": "SA-537", "name": "RAHIM BHAI", "phone": "9820535446", "agent": "PP", "status": "LIVE", "startDate": "01/12/2025", "deposited": 58200.0, "returned": 0.0, "netBalance": 58200.0, "dailyTarget": 200.0, "interest": 1843.82}, {"row": 540, "accNo": "SA-538", "name": "SWAPNIL JOGDAND", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "20/09/2024", "deposited": 2100.0, "returned": 0.0, "netBalance": 2100.0, "dailyTarget": 300.0, "interest": 12.0}, {"row": 541, "accNo": "SA-539", "name": "TASBIYA  KHAN", "phone": "", "agent": "PP", "status": "HOLD", "startDate": "01/03/2026", "deposited": 100.0, "returned": 0.0, "netBalance": 100.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 542, "accNo": "SA-540", "name": "RAHISUN NISHA", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "NOT STARTE", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 543, "accNo": "SA-541", "name": "SHARAD SHUKLA", "phone": "9892686565", "agent": "PP", "status": "CLOSED", "startDate": "01/02/2026", "deposited": 3400.0, "returned": 0.0, "netBalance": 3400.0, "dailyTarget": 213.0, "interest": 0.0}, {"row": 544, "accNo": "SA-542", "name": "THAKUR V.P", "phone": "9920434303", "agent": "PP", "status": "CLOSED", "startDate": "01/04/2025", "deposited": 34400.0, "returned": 0.0, "netBalance": 34400.0, "dailyTarget": 102.0, "interest": 1319.2}, {"row": 545, "accNo": "SA-543", "name": "RAHUL JAIN", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "27/06/2026", "deposited": 127000.0, "returned": 0.0, "netBalance": 127000.0, "dailyTarget": 1000.0, "interest": 1339.87}, {"row": 546, "accNo": "SA-544", "name": "RAJENDRA BIKE", "phone": "9892697965", "agent": "PP", "status": "LIVE", "startDate": "01/01/2026", "deposited": 60800.0, "returned": 0.0, "netBalance": 60800.0, "dailyTarget": 200.0, "interest": 1813.15}, {"row": 547, "accNo": "SA-545", "name": "UDAYRAJ YADAV", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "05/07/2025", "deposited": 6100.0, "returned": 0.0, "netBalance": 6100.0, "dailyTarget": 105.0, "interest": 20.0}, {"row": 548, "accNo": "SA-546", "name": "VIJAY JAISWAL", "phone": "9823674284", "agent": "PP", "status": "CLOSED", "startDate": "03/09/2025", "deposited": 87500.0, "returned": 0.0, "netBalance": 87500.0, "dailyTarget": 500.0, "interest": 1489.85}, {"row": 549, "accNo": "SA-547", "name": "ATIQUR REHMAN", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "05/08/2024", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 200.0, "interest": 0.0}, {"row": 550, "accNo": "SA-548", "name": "RAJENDRA JAISWAL", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "NOT STARTE", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 551, "accNo": "SA-549", "name": "VAIKUNTA NAYAK", "phone": "", "agent": "PP", "status": "HOLD", "startDate": "04/08/2025", "deposited": 10600.0, "returned": 0.0, "netBalance": 10600.0, "dailyTarget": 200.0, "interest": 41.33}, {"row": 552, "accNo": "SA-550", "name": "RAJESH TIWARI", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "22/06/2026", "deposited": 13200.0, "returned": 0.0, "netBalance": 13200.0, "dailyTarget": 100.0, "interest": 147.32}, {"row": 553, "accNo": "SA-551", "name": "UMESH TEA", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "03/03/2025", "deposited": 2800.0, "returned": 0.0, "netBalance": 2800.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 554, "accNo": "SA-552", "name": "VISHAL PANDIT", "phone": "7506589864", "agent": "PP", "status": "HOLD", "startDate": "04/01/2026", "deposited": 13000.0, "returned": 0.0, "netBalance": 13000.0, "dailyTarget": 164.0, "interest": 74.66}, {"row": 555, "accNo": "SA-553", "name": "RAJJAK BHAI", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "10/01/2026", "deposited": 27200.0, "returned": 0.0, "netBalance": 27200.0, "dailyTarget": 140.0, "interest": 517.28}, {"row": 556, "accNo": "SA-554", "name": "VANDANA TAMTKAR", "phone": "8454087161", "agent": "PP", "status": "HOLD", "startDate": "01/06/2024", "deposited": 5600.0, "returned": 0.0, "netBalance": 5600.0, "dailyTarget": 200.0, "interest": 34.66}, {"row": 557, "accNo": "SA-555", "name": "VEER MEDICAL", "phone": "9773789653", "agent": "PP", "status": "CLOSED", "startDate": "01/02/2025", "deposited": 250000.0, "returned": 0.0, "netBalance": 250000.0, "dailyTarget": 688.0, "interest": 11772.16}, {"row": 558, "accNo": "SA-556", "name": "VEER MEDICAL", "phone": "9773789653", "agent": "PP", "status": "CLOSED", "startDate": "11/04/2026", "deposited": 8500.0, "returned": 0.0, "netBalance": 8500.0, "dailyTarget": 500.0, "interest": 0.0}, {"row": 559, "accNo": "SA-557", "name": "KIRAN DUBEY", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "NOT STARTE", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 560, "accNo": "SA-558", "name": "RAJKUMARI KANOJIYA", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "NOT STARTE", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 561, "accNo": "SA-559", "name": "VASANT HOTEL", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "03/06/2024", "deposited": 9700.0, "returned": 0.0, "netBalance": 9700.0, "dailyTarget": 237.0, "interest": 165.32}, {"row": 562, "accNo": "SA-560", "name": "K.M SNEHA DUBEY", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "NOT STARTE", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 563, "accNo": "SA-561", "name": "RAKESH KUMAR MEHTA", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "NOT STARTE", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 564, "accNo": "SA-562", "name": "VASANT HOTEL", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "22/01/2025", "deposited": 2700.0, "returned": 0.0, "netBalance": 2700.0, "dailyTarget": 300.0, "interest": 14.0}, {"row": 565, "accNo": "SA-563", "name": "RAKESH SHIVSWAR", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "NOT STARTE", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 566, "accNo": "SA-564", "name": "HARIPRATAP", "phone": "9967645228", "agent": "PP", "status": "CLOSED", "startDate": "01/09/2024", "deposited": 99600.0, "returned": 0.0, "netBalance": 99600.0, "dailyTarget": 766.0, "interest": 1649.84}, {"row": 567, "accNo": "SA-565", "name": "RAKESH TIWARI", "phone": "9119959729", "agent": "PP", "status": "LIVE", "startDate": "31/08/2026", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 500.0, "interest": 0.0}, {"row": 568, "accNo": "SA-566", "name": "VIJAY (POWAI)", "phone": "", "agent": "PP", "status": "HOLD", "startDate": "22/02/2025", "deposited": 400.0, "returned": 0.0, "netBalance": 400.0, "dailyTarget": 200.0, "interest": 0.0}, {"row": 569, "accNo": "SA-567", "name": "RAJENDRA JOSHI", "phone": "9322005017", "agent": "PP", "status": "CLOSED", "startDate": "01/10/2025", "deposited": 198000.0, "returned": 0.0, "netBalance": 198000.0, "dailyTarget": 500.0, "interest": 7905.88}, {"row": 570, "accNo": "SA-568", "name": "RAMASUDDHAM MAHUKAR", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "NOT STARTE", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 571, "accNo": "SA-569", "name": "RAMBABU", "phone": "9752774668", "agent": "PP", "status": "LIVE", "startDate": "03/09/2025", "deposited": 42600.0, "returned": 0.0, "netBalance": 42600.0, "dailyTarget": 101.0, "interest": 1841.15}, {"row": 572, "accNo": "SA-570", "name": "RANI AGRAHARI", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "16/01/2026", "deposited": 87900.0, "returned": 0.0, "netBalance": 87900.0, "dailyTarget": 311.0, "interest": 2521.75}, {"row": 573, "accNo": "SA-571", "name": "RANJANA SHELAR", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "01/06/2026", "deposited": 400.0, "returned": 0.0, "netBalance": 400.0, "dailyTarget": 40.0, "interest": 0.0}, {"row": 574, "accNo": "SA-572", "name": "VINOD PASWAN", "phone": "9892664075", "agent": "PP", "status": "CLOSED", "startDate": "NOT STARTE", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 575, "accNo": "SA-573", "name": "RATAN TATTOO", "phone": "9821179035", "agent": "PP", "status": "LIVE", "startDate": "01/12/2024", "deposited": 12300.0, "returned": 0.0, "netBalance": 12300.0, "dailyTarget": 400.0, "interest": 558.61}, {"row": 576, "accNo": "SA-574", "name": "RAVEENA JALORA", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "01/10/2026", "deposited": 9300.0, "returned": 0.0, "netBalance": 9300.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 577, "accNo": "SA-575", "name": "VIVEK VERMA", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "20/09/2024", "deposited": 3000.0, "returned": 0.0, "netBalance": 3000.0, "dailyTarget": 300.0, "interest": 0.0}, {"row": 578, "accNo": "SA-576", "name": "ALAUDEEN J.J", "phone": "", "agent": "PP", "status": "HOLD", "startDate": "01/04/2026", "deposited": 14000.0, "returned": 0.0, "netBalance": 14000.0, "dailyTarget": 467.0, "interest": 0.0}, {"row": 579, "accNo": "SA-577", "name": "RAVI GAIKWAD", "phone": "9769847341", "agent": "PP", "status": "LIVE", "startDate": "01/03/2026", "deposited": 49000.0, "returned": 0.0, "netBalance": 49000.0, "dailyTarget": 200.0, "interest": 1142.55}, {"row": 580, "accNo": "SA-578", "name": "ZAFAR SHAIKH", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "05/01/2025", "deposited": 1300.0, "returned": 0.0, "netBalance": 1300.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 581, "accNo": "SA-579", "name": "RESHMA SABBIR SHAIKH", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "NOT STARTE", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 582, "accNo": "SA-580", "name": "RITESH HAZARI", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "18/04/2026", "deposited": 19700.0, "returned": 0.0, "netBalance": 19700.0, "dailyTarget": 100.0, "interest": 358.63}, {"row": 583, "accNo": "SA-581", "name": "ZAKIR RETI", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "01/01/2025", "deposited": 3100.0, "returned": 0.0, "netBalance": 3100.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 584, "accNo": "SA-582", "name": "RISHIKESH [ VEER MEDICAL ]", "phone": "", "agent": "PP", "status": "HOLD", "startDate": "28/04/2026", "deposited": 2500.0, "returned": 0.0, "netBalance": 2500.0, "dailyTarget": 500.0, "interest": 10.0}, {"row": 585, "accNo": "SA-583", "name": "ROMI SINGH", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "15/06/2026", "deposited": 139000.0, "returned": 0.0, "netBalance": 139000.0, "dailyTarget": 1000.0, "interest": 1659.83}, {"row": 586, "accNo": "SA-584", "name": "ROMI SINGH", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "15/06/2026", "deposited": 139000.0, "returned": 0.0, "netBalance": 139000.0, "dailyTarget": 1000.0, "interest": 1659.83}, {"row": 587, "accNo": "SA-585", "name": "ROSHAN MANIHAR", "phone": "9819100222", "agent": "PP", "status": "LIVE", "startDate": "01/08/2026", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 1000.0, "interest": 0.0}, {"row": 588, "accNo": "SA-586", "name": "RUBI BANU SHAIKH", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "01/06/2026", "deposited": 4330.0, "returned": 0.0, "netBalance": 4330.0, "dailyTarget": 155.0, "interest": 0.0}, {"row": 589, "accNo": "SA-587", "name": "RUDRA A.SHUKLA", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "10/09/2026", "deposited": 30500.0, "returned": 0.0, "netBalance": 30500.0, "dailyTarget": 598.0, "interest": 99.99}, {"row": 590, "accNo": "SA-588", "name": "SABA SHAIKH", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "NOT STARTE", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 591, "accNo": "SA-589", "name": "SAYEDA .M.I .SAYYED", "phone": "", "agent": "PP", "status": "HOLD", "startDate": "09/05/2026", "deposited": 2300.0, "returned": 0.0, "netBalance": 2300.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 592, "accNo": "SA-590", "name": "SABANA", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "08/01/2026", "deposited": 24300.0, "returned": 0.0, "netBalance": 24300.0, "dailyTarget": 157.0, "interest": 529.28}, {"row": 593, "accNo": "SA-591", "name": "SABHA MEHBOOB", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "NOT STARTE", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 594, "accNo": "SA-592", "name": "SABNAM FIROJ", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "NOT STARTE", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 595, "accNo": "SA-593", "name": "SABNAM KHAN", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "01/08/2026", "deposited": 18400.0, "returned": 0.0, "netBalance": 18400.0, "dailyTarget": 200.0, "interest": 122.65}, {"row": 596, "accNo": "SA-594", "name": "SABRIN BANU ANSARI", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "NOT STARTE", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 597, "accNo": "SA-595", "name": "SAHIL ANSARI", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "10/01/2026", "deposited": 2200.0, "returned": 0.0, "netBalance": 2200.0, "dailyTarget": 105.0, "interest": 13.33}, {"row": 598, "accNo": "SA-596", "name": "SAHIN J NAIK", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "04/01/2026", "deposited": 26500.0, "returned": 0.0, "netBalance": 26500.0, "dailyTarget": 100.0, "interest": 687.26}, {"row": 599, "accNo": "SA-597", "name": "SAJEEDA KHATUN", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "01/06/2026", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 27.0, "interest": 0.0}, {"row": 600, "accNo": "SA-598", "name": "SAKIL KHAN", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "09/03/2026", "deposited": 20600.0, "returned": 0.0, "netBalance": 20600.0, "dailyTarget": 100.0, "interest": 396.63}, {"row": 601, "accNo": "SA-599", "name": "SAMA BANU ALI SHAH", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "NOT STARTE", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 602, "accNo": "SA-600", "name": "SAMAD.A.HUSSAIN", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "07/06/2026", "deposited": 2800.0, "returned": 0.0, "netBalance": 2800.0, "dailyTarget": 117.0, "interest": 0.0}, {"row": 603, "accNo": "SA-601", "name": "SAMEER BHANUSHALI", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "21/10/2026", "deposited": 11000.0, "returned": 0.0, "netBalance": 11000.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 604, "accNo": "SA-602", "name": "SAMIRA MUMTAJ", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "19/06/2026", "deposited": 2000.0, "returned": 0.0, "netBalance": 2000.0, "dailyTarget": 2000.0, "interest": 0.0}, {"row": 605, "accNo": "SA-603", "name": "SANDIP JAISWAL", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "24/12/2025", "deposited": 37200.0, "returned": 0.0, "netBalance": 37200.0, "dailyTarget": 300.0, "interest": 651.93}, {"row": 606, "accNo": "SA-604", "name": "SANJAY  THAKOR", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "18/01/2026", "deposited": 53900.0, "returned": 0.0, "netBalance": 53900.0, "dailyTarget": 198.0, "interest": 1587.84}, {"row": 607, "accNo": "SA-605", "name": "SANJAY SALOON", "phone": "9167303621", "agent": "PP", "status": "LIVE", "startDate": "01/08/2026", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 608, "accNo": "SA-606", "name": "SANKET DHANWAT", "phone": "9702711720", "agent": "PP", "status": "LIVE", "startDate": "01/10/2026", "deposited": 3100.0, "returned": 0.0, "netBalance": 3100.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 609, "accNo": "SA-607", "name": "SANTOSH SINGH", "phone": "8779432266", "agent": "PP", "status": "LIVE", "startDate": "01/10/2025", "deposited": 36400.0, "returned": 0.0, "netBalance": 36400.0, "dailyTarget": 119.0, "interest": 923.24}, {"row": 610, "accNo": "SA-608", "name": "SARUKH KAPDA", "phone": "9222222995", "agent": "PP", "status": "LIVE", "startDate": "03/08/2025", "deposited": 9600.0, "returned": 0.0, "netBalance": 9600.0, "dailyTarget": 100.0, "interest": 126.65}, {"row": 611, "accNo": "SA-609", "name": "SASHI MAHARANA", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "04/06/2026", "deposited": 620.0, "returned": 0.0, "netBalance": 620.0, "dailyTarget": 207.0, "interest": 0.0}, {"row": 612, "accNo": "SA-610", "name": "SATHAYM MISRA", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "01/06/2026", "deposited": 30600.0, "returned": 0.0, "netBalance": 30600.0, "dailyTarget": 200.0, "interest": 406.63}, {"row": 613, "accNo": "SA-611", "name": "SATISH RAJBHAR", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "NOT STARTE", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 614, "accNo": "SA-612", "name": "SAPNA R JOSHI", "phone": "9027681811", "agent": "PP", "status": "CLOSED", "startDate": "01/09/2025", "deposited": 198000.0, "returned": 0.0, "netBalance": 198000.0, "dailyTarget": 509.0, "interest": 7910.54}, {"row": 615, "accNo": "SA-613", "name": "SAVITA BHANDARE", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "NOT STARTE", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 616, "accNo": "SA-614", "name": "SAYEDA.M.I.SAYYED", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "09/05/2026", "deposited": 17600.0, "returned": 0.0, "netBalance": 17600.0, "dailyTarget": 100.0, "interest": 279.97}, {"row": 617, "accNo": "SA-615", "name": "SEEMA YADAV", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "01/10/2026", "deposited": 9000.0, "returned": 0.0, "netBalance": 9000.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 618, "accNo": "SA-616", "name": "SEETA SINGH", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "02/10/2026", "deposited": 3100.0, "returned": 0.0, "netBalance": 3100.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 619, "accNo": "SA-617", "name": "SEHRA BANU SHAH", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "NOT STARTE", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 620, "accNo": "SA-618", "name": "SEHRANA KHATUN", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "NOT STARTE", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 621, "accNo": "SA-619", "name": "SHABBIR KHAN RETI", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "01/07/2026", "deposited": 61500.0, "returned": 0.0, "netBalance": 61500.0, "dailyTarget": 500.0, "interest": 616.61}, {"row": 622, "accNo": "SA-620", "name": "SHADIYA NISHA", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "NOT STARTE", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 623, "accNo": "SA-621", "name": "SHAHNAJ MULA", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "NOT STARTE", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 624, "accNo": "SA-622", "name": "SHAKEELA SHAH", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "28/07/2026", "deposited": 48000.0, "returned": 0.0, "netBalance": 48000.0, "dailyTarget": 500.0, "interest": 346.63}, {"row": 625, "accNo": "SA-623", "name": "SHANKAR (WIND)", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "22/09/2025", "deposited": 96000.0, "returned": 0.0, "netBalance": 96000.0, "dailyTarget": 1000.0, "interest": 16258.37}, {"row": 626, "accNo": "SA-624", "name": "SHANKAR BHANDARE", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "NOT STARTE", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 627, "accNo": "SA-625", "name": "SHANSHOVATI KAMBLE", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "NOT STARTE", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 628, "accNo": "SA-626", "name": "SHARAD SHUKLA", "phone": "9892686565", "agent": "PP", "status": "LIVE", "startDate": "01/02/2026", "deposited": 81900.0, "returned": 0.0, "netBalance": 81900.0, "dailyTarget": 291.0, "interest": 2161.78}, {"row": 629, "accNo": "SA-627", "name": "SHASHIKANT SHETTY", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "01/09/2026", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 300.0, "interest": 0.0}, {"row": 630, "accNo": "SA-628", "name": "SHRI PRAKASH PANDEY", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "01/06/2026", "deposited": 76500.0, "returned": 0.0, "netBalance": 76500.0, "dailyTarget": 500.0, "interest": 1016.57}, {"row": 631, "accNo": "SA-629", "name": "SIDDHARTH SONKAMBLE", "phone": "9768442775", "agent": "PP", "status": "LIVE", "startDate": "01/01/2026", "deposited": 30400.0, "returned": 0.0, "netBalance": 30400.0, "dailyTarget": 100.0, "interest": 906.58}, {"row": 632, "accNo": "SA-630", "name": "SIDHANATH TIWARI", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "01/04/2026", "deposited": 7400.0, "returned": 0.0, "netBalance": 7400.0, "dailyTarget": 123.0, "interest": 29.33}, {"row": 633, "accNo": "SA-631", "name": "SIMA GUPTA", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "NOT STARTE", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 634, "accNo": "SA-632", "name": "SIMRAN ANSARI", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "NOT STARTE", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 635, "accNo": "SA-633", "name": "SITARUN NISHA", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "04/06/2026", "deposited": 800.0, "returned": 0.0, "netBalance": 800.0, "dailyTarget": 133.0, "interest": 0.0}, {"row": 636, "accNo": "SA-634", "name": "SOHEB KHAIRANI", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "01/10/2026", "deposited": 31000.0, "returned": 0.0, "netBalance": 31000.0, "dailyTarget": 1000.0, "interest": 0.0}, {"row": 637, "accNo": "SA-635", "name": "SONAM CHAUGULE", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "NOT STARTE", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 638, "accNo": "SA-636", "name": "SUBAN MEHBOOB", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "NOT STARTE", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 639, "accNo": "SA-637", "name": "SUBHASH PRAJAPATI", "phone": "9594780447", "agent": "PP", "status": "LIVE", "startDate": "01/03/2026", "deposited": 24500.0, "returned": 0.0, "netBalance": 24500.0, "dailyTarget": 100.0, "interest": 571.28}, {"row": 640, "accNo": "SA-638", "name": "SUNIL DRYFRUIT", "phone": "8169485934", "agent": "PP", "status": "LIVE", "startDate": "01/09/2025", "deposited": 42600.0, "returned": 0.0, "netBalance": 42600.0, "dailyTarget": 100.0, "interest": 1841.15}, {"row": 641, "accNo": "SA-639", "name": "SUNIL MAURYA MAHAVEER", "phone": "7977542392", "agent": "PP", "status": "LIVE", "startDate": "01/03/2025", "deposited": 73800.0, "returned": 0.0, "netBalance": 73800.0, "dailyTarget": 123.0, "interest": 4962.84}, {"row": 642, "accNo": "SA-640", "name": "SUNITA GAIKWAD", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "NOT STARTE", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 643, "accNo": "SA-641", "name": "SUNNY WAGH", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "01/02/2026", "deposited": 25900.0, "returned": 0.0, "netBalance": 25900.0, "dailyTarget": 102.0, "interest": 697.26}, {"row": 644, "accNo": "SA-642", "name": "SURAJ WAGH", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "12/03/2026", "deposited": 17500.0, "returned": 0.0, "netBalance": 17500.0, "dailyTarget": 100.0, "interest": 345.97}, {"row": 645, "accNo": "SA-643", "name": "SURENDRA  WAGH", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "01/02/2026", "deposited": 32000.0, "returned": 0.0, "netBalance": 32000.0, "dailyTarget": 114.0, "interest": 899.24}, {"row": 646, "accNo": "SA-644", "name": "SURESH SHINDE", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "17/02/2026", "deposited": 11700.0, "returned": 0.0, "netBalance": 11700.0, "dailyTarget": 101.0, "interest": 145.32}, {"row": 647, "accNo": "SA-645", "name": "SUYEB B KHAN", "phone": "9082028928", "agent": "PP", "status": "LIVE", "startDate": "20/06/2026", "deposited": 39100.0, "returned": 0.0, "netBalance": 39100.0, "dailyTarget": 200.0, "interest": 428.62}, {"row": 648, "accNo": "SA-646", "name": "SWATI BARGE", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "01/06/2026", "deposited": 10800.0, "returned": 0.0, "netBalance": 10800.0, "dailyTarget": 360.0, "interest": 0.0}, {"row": 649, "accNo": "SA-647", "name": "SURENDRA C.A", "phone": "9867388754", "agent": "PP", "status": "CLOSED", "startDate": "24/05/2024", "deposited": 177200.0, "returned": 0.0, "netBalance": 177200.0, "dailyTarget": 200.0, "interest": 16710.33}, {"row": 650, "accNo": "SA-648", "name": "TABBASUM KHAN TONE PARK", "phone": "9920949096", "agent": "PP", "status": "LIVE", "startDate": "01/04/2026", "deposited": 42600.0, "returned": 0.0, "netBalance": 42600.0, "dailyTarget": 200.0, "interest": 851.91}, {"row": 651, "accNo": "SA-649", "name": "TAHI TAMATAR", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "03/08/2026", "deposited": 5900.0, "returned": 0.0, "netBalance": 5900.0, "dailyTarget": 100.0, "interest": 19.33}, {"row": 652, "accNo": "SA-650", "name": "TAHIR TAMATAR", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "01/09/2026", "deposited": 6100.0, "returned": 0.0, "netBalance": 6100.0, "dailyTarget": 100.0, "interest": 20.0}, {"row": 653, "accNo": "SA-651", "name": "TARANUM NISHA", "phone": "", "agent": "CC", "status": "LIVE", "startDate": "NOT STARTE", "deposited": 0.0, "returned": 0.0, "netBalance": 0.0, "dailyTarget": 100.0, "interest": 0.0}, {"row": 654, "accNo": "SA-652", "name": "THAKUR V.P", "phone": "9920434303", "agent": "PP", "status": "LIVE", "startDate": "01/05/2026", "deposited": 18400.0, "returned": 0.0, "netBalance": 18400.0, "dailyTarget": 100.0, "interest": 306.64}, {"row": 655, "accNo": "SA-653", "name": "BHAVISHKA (GKP)", "phone": "", "agent": "PP", "status": "CLOSED", "startDate": "21/02/2025", "deposited": 33000.0, "returned": 0.0, "netBalance": 33000.0, "dailyTarget": 1000.0, "interest": 53.33}, {"row": 656, "accNo": "SA-654", "name": "TUFAIL AHMED", "phone": "9702971884", "agent": "PP", "status": "LIVE", "startDate": "01/03/2026", "deposited": 122500.0, "returned": 0.0, "netBalance": 122500.0, "dailyTarget": 500.0, "interest": 2856.38}, {"row": 657, "accNo": "SA-655", "name": "VAISHALI BHANUSHALI", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "13/07/2025", "deposited": 9100.0, "returned": 0.0, "netBalance": 9100.0, "dailyTarget": 100.0, "interest": 71.33}, {"row": 658, "accNo": "SA-656", "name": "VANDANA .R.GUPTA", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "15/05/2026", "deposited": 17000.0, "returned": 0.0, "netBalance": 17000.0, "dailyTarget": 100.0, "interest": 259.97}, {"row": 659, "accNo": "SA-657", "name": "VIDYA PATEL", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "01/08/2026", "deposited": 9200.0, "returned": 0.0, "netBalance": 9200.0, "dailyTarget": 100.0, "interest": 61.33}, {"row": 660, "accNo": "SA-658", "name": "VIKRAM VADAPAV", "phone": "9920707449", "agent": "PP", "status": "LIVE", "startDate": "01/08/2026", "deposited": 36800.0, "returned": 0.0, "netBalance": 36800.0, "dailyTarget": 400.0, "interest": 245.31}, {"row": 661, "accNo": "SA-659", "name": "VINOD PASWAN", "phone": "9892664075", "agent": "PP", "status": "LIVE", "startDate": "27/09/2025", "deposited": 79800.0, "returned": 0.0, "netBalance": 79800.0, "dailyTarget": 200.0, "interest": 3221.01}, {"row": 662, "accNo": "SA-660", "name": "VINOD SONI", "phone": "9867238932", "agent": "PP", "status": "LIVE", "startDate": "01/01/2026", "deposited": 27600.0, "returned": 0.0, "netBalance": 27600.0, "dailyTarget": 100.0, "interest": 736.59}, {"row": 663, "accNo": "SA-661", "name": "VINOD TAMATAR", "phone": "", "agent": "PP", "status": "LIVE", "startDate": "11/03/2026", "deposited": 61500.0, "returned": 0.0, "netBalance": 61500.0, "dailyTarget": 539.0, "interest": 1943.14}];

    function handleLocalMock(func, args, cb) {
      if (func === "verifyPin") cb({ success: true, message: "PIN verified" });
      else if (func === "getClientDirectory") {
        cb({
          success: true,
          clients: MOCK_ACCOUNTS_DATA
        });
      }
      else if (func === "getDashboardData") {
        cb({
          success: true,
          data: {
            systemDate: "18/11/2026",
            totalCollections: 35446910,
            totalReturned: 2918477,
            netPortfolio: 8428202,
            accruedInterest: 1124015,
            activeAccounts: 195,
            closedAccounts: 327,
            holdAccounts: 57,
            notStartedAccounts: 82,
            totalCustomers: 661,
            dailyRunRate: 181779,
            statusBreakdown: [
              { status: "LIVE (Active)", accounts: 195, amount: 8428202, color: "#16a34a" },
              { status: "CLOSED (Settled)", accounts: 327, amount: 2918477, color: "#dc2626" },
              { status: "HOLD (Suspended)", accounts: 57, amount: 0, color: "#d97706" }
            ],
            agentBreakdown: [
              { agent: "PP", accounts: 569, liveAccounts: 420, deposited: 29000000, returned: 2200000 },
              { agent: "CC", accounts: 92, liveAccounts: 75, deposited: 4500000, returned: 400000 }
            ],
            leaderboard: [
              { rank: 1, row: 3, accNo: "SA-1", name: "AAGNNYA JAISWAL", agent: "PP", status: "CLOSED", dailyRate: 100, deposited: 30000, returned: 0, netBalance: 30000 }
            ],
            fd: { totalPrincipal: 2400000, monthlyInterestObligation: 48000, totalAccruedInterest: 384000, totalInterestPaid: 336000, activeAccounts: 7 },
            expenses: { thisMonthExpenses: 108729, lastMonthExpenses: 106129, ytdExpenses: 1194564 },
            netCashPosition: 33733869
          }
        });
      }
      else if (func === "getDailyGridData") {
        cb({
          success: true,
          currentMonth: "NOV 2026",
          availableMonths: ["NOV 2026", "OCT 2026", "SEP 2026"],
          columns: [
            { colIndex: 12, day: 1, displayStr: "01/11", fullDateStr: "01/11/2026", isoDate: "2026-11-01" },
            { colIndex: 13, day: 2, displayStr: "02/11", fullDateStr: "02/11/2026", isoDate: "2026-11-02" },
            { colIndex: 14, day: 3, displayStr: "03/11", fullDateStr: "03/11/2026", isoDate: "2026-11-03" },
            { colIndex: 15, day: 4, displayStr: "04/11", fullDateStr: "04/11/2026", isoDate: "2026-11-04" },
            { colIndex: 16, day: 5, displayStr: "05/11", fullDateStr: "05/11/2026", isoDate: "2026-11-05" }
          ],
          rows: [
            { row: 3, accNo: "SA-1", name: "AAGNNYA JAISWAL", agent: "PP", status: "CLOSED", deposited: 30000, returned: 0, netBalance: 30000, amounts: { 12: 500, 13: 500, 14: 0, 15: 500, 16: 0 } },
            { row: 4, accNo: "SA-2", name: "ABDUL NAEEM", agent: "PP", status: "CLOSED", deposited: 33200, returned: 0, netBalance: 33200, amounts: { 12: 0, 13: 200, 14: 200, 15: 0, 16: -1000 } },
            { row: 5, accNo: "SA-3", name: "AAGNNYA JAISWAL", agent: "PP", status: "LIVE", deposited: 13900, returned: 0, netBalance: 13900, amounts: { 12: 100, 13: 100, 14: 100, 15: 100, 16: 100 } }
          ]
        });
      }
      else if (func === "getClientLedgerData") {
        const targetAccNo = args && args[0] ? String(args[0]).trim().toUpperCase() : "";
        const targetRow = args && args[1] ? parseInt(args[1], 10) : null;
        let found = null;
        if (targetRow) {
          found = (typeof MOCK_ACCOUNTS_DATA !== "undefined" ? MOCK_ACCOUNTS_DATA : []).find(a => a.row === targetRow);
        }
        if (!found && targetAccNo) {
          found = (typeof MOCK_ACCOUNTS_DATA !== "undefined" ? MOCK_ACCOUNTS_DATA : []).find(a => (a.accNo || "").toUpperCase() === targetAccNo || (a.name || "").toUpperCase() === targetAccNo);
        }
        if (!found) {
          found = (typeof MOCK_ACCOUNTS_DATA !== "undefined" && MOCK_ACCOUNTS_DATA.length > 0) ? MOCK_ACCOUNTS_DATA[0] : { row: 3, accNo: "SA-1", name: "AAGNNYA JAISWAL", agent: "PP", netBalance: 30000 };
        }
        const bal = found.netBalance !== undefined ? found.netBalance : ((found.deposited || 0) - (found.returned || 0));
        const intr = found.interest !== undefined ? found.interest : (bal > 0 ? Math.round(bal * 0.006666 * 12) : 0);
        cb({
          success: true,
          data: {
            client: {
              row: found.row,
              accNo: found.accNo,
              name: found.name,
              phone: found.phone || "9820011223",
              agent: found.agent || "PP",
              status: found.status || "ACTIVE",
              agreementDate: found.startDate || "01/09/2025",
              totalDeposited: found.deposited || bal,
              returnedAmount: found.returned || 0,
              netBalance: bal,
              dailyTarget: found.dailyTarget || 100,
              interest: intr,
              netSettlement: bal + intr,
              yieldReturn: "8.00%",
              totalDaysCollected: 30
            },
            schedule: [
              { month: "SEP 2025", deposited: Math.round(bal/3), returned: 0, net: Math.round(bal/3), monthsHeld: 9, interest: Math.round(intr/3), cumulativeBalance: Math.round(bal/3) },
              { month: "OCT 2025", deposited: Math.round(bal/3), returned: 0, net: Math.round(bal/3), monthsHeld: 8, interest: Math.round(intr/3), cumulativeBalance: Math.round(2*bal/3) },
              { month: "NOV 2025", deposited: Math.round(bal/3), returned: 0, net: Math.round(bal/3), monthsHeld: 7, interest: Math.round(intr/3), cumulativeBalance: bal }
            ],
            transactions: [
              { date: "05/11/2026", isoDate: "2026-11-05", type: "Daily Deposit", amount: 500, runningBalance: bal },
              { date: "04/11/2026", isoDate: "2026-11-04", type: "Daily Deposit", amount: 500, runningBalance: bal - 500 }
            ],
            statementText: "SAVINGS • ACCOUNT STATEMENT\n" + found.accNo + ": " + found.name + "\nNET BALANCE: ₹" + (bal || 0).toLocaleString("en-IN") + "\nINTEREST: ₹" + (intr || 0).toLocaleString("en-IN") + "\nNET PAYABLE: ₹" + ((bal + intr) || 0).toLocaleString("en-IN")
          }
        });
      }
      else if (func === "getAgentsData") {
        cb({
          success: true,
          agents: [
            { code: "PP", name: "Pradeep Pandey", contact: "9820123456", activeAccounts: 569, totalCollections: 29000000, status: "ACTIVE", remarks: "North Territory" },
            { code: "CC", name: "Chetan Chauhan", contact: "9819001122", activeAccounts: 92, totalCollections: 4500000, status: "ACTIVE", remarks: "South Territory" }
          ]
        });
      }
      else if (func === "getExpenseData") {
        cb({
          success: true,
          grandTotal: 854172,
          categoryBreakdown: [
            { category: "Salary", total: 420000, pct: "49.2%" },
            { category: "Office Rent", total: 240000, pct: "28.1%" },
            { category: "Electricity", total: 65000, pct: "7.6%" }
          ],
          expenses: [
            { id: "EXP-025", date: "15/11/2026", category: "Salary", amount: 35000, vendor: "Staff", paymentMode: "Bank Transfer", notes: "Monthly salary" },
            { id: "EXP-024", date: "10/11/2026", category: "Office Rent", amount: 25000, vendor: "Landlord", paymentMode: "Bank Transfer", notes: "Rent Nov 2026" }
          ]
        });
      }
      else if (func === "getFdData") {
        cb({
          success: true,
          stats: { totalPrincipal: 2400000, monthlyInterestObligation: 48000, totalAccruedInterest: 384000, totalInterestPaid: 336000, netPendingLiability: 2448000, activeAccounts: 7 },
          records: [
            { id: "FD-001", row: 2, name: "Ramesh Sharma", phone: "9820011223", dateStr: "15/01/2024", principal: 500000, rateMonthly: 2.0, tenureMonths: 12, maturityDate: "15/01/2025", monthlyInterest: 10000, interestPaidToDate: 120000, netPendingPayout: 500000, status: "LIVE" }
          ]
        });
      }
      else if (func === "getClientsList") {
        cb({
          success: true,
          count: MOCK_CLIENTS_DATA.length,
          clients: MOCK_CLIENTS_DATA
        });
      }
      else if (func === "getReportSummaryData") {
        cb({
          success: true,
          headers: ["METRIC", "YTD", "NOV 2026", "OCT 2026", "SEP 2026"],
          rows: [
            { metric: "Total Accounts", ytd: 318, values: [318, 318, 318], isCurrency: false },
            { metric: "Active Clients", ytd: 254, values: [254, 254, 254], isCurrency: false },
            { metric: "PP Clients", ytd: 164, values: [164, 164, 164], isCurrency: false },
            { metric: "CC Clients", ytd: 90, values: [90, 90, 90], isCurrency: false },
            { metric: "New Clients", ytd: 18, values: [4, 6, 8], isCurrency: false },
            { metric: "Total Collection", ytd: 32277518, values: [145800, 1465200, 1404500], isCurrency: true },
            { metric: "Average Collection", ytd: 127076, values: [574, 5768, 5529], isCurrency: true },
            { metric: "PP Collection", ytd: 32223438, values: [145800, 1465200, 1404500], isCurrency: true },
            { metric: "CC Collection", ytd: 54080, values: [0, 0, 0], isCurrency: true },
            { metric: "Returned", ytd: 2918477, values: [0, 10000, 0], isCurrency: true },
            { metric: "Upcoming Return", ytd: 146300, values: [95400, 146300, 113900], isCurrency: true },
            { metric: "Total FD", ytd: 2400000, values: [2400000, 2400000, 2400000], isCurrency: true },
            { metric: "Expenses", ytd: 1194564, values: [108729, 106129, 227023], isCurrency: true },
            { metric: "Net Surplus", ytd: 28164477, values: [37071, 1349071, 1177477], isCurrency: true }
          ]
        });
      }
      else if (func === "getAccruedInterestData") {
        const sourceAccounts = (typeof MOCK_ACCOUNTS_DATA !== "undefined" && MOCK_ACCOUNTS_DATA.length > 0)
          ? MOCK_ACCOUNTS_DATA
          : ((typeof allAccountsDirectory !== "undefined" && allAccountsDirectory.length > 0) ? allAccountsDirectory : []);
        const mapped = sourceAccounts.map(a => {
          const bal = a.netBalance !== undefined ? a.netBalance : ((a.deposited || 0) - (a.returned || 0));
          const interest = a.interest !== undefined ? a.interest : (bal > 0 ? Math.round(bal * 0.006666 * 12) : 0);
          return {
            row: a.row,
            accNo: a.accNo,
            name: a.name,
            phone: a.phone,
            agent: a.agent,
            status: a.status,
            startDate: a.startDate,
            totalDeposited: a.deposited || 0,
            returnedAmount: a.returned || 0,
            netBalance: bal,
            accruedInterest: interest,
            totalPayout: bal + interest,
            deposited: a.deposited || 0,
            returned: a.returned || 0,
            interest: interest
          };
        });
        cb({
          success: true,
          totalAccounts: mapped.length,
          eligibleAccounts: mapped.filter(a => a.status === 'LIVE' || a.netBalance > 0).length,
          totalNetBalance: 32277518,
          totalInterest: 1087077,
          totalPayout: 33364595,
          accounts: mapped
        });
      }
      else if (func === "getAllInterestReportData") {
        cb({
          success: true,
          accounts: [
            { accNo: "SA-1", name: "AAGNNYA JAISWAL", agent: "PP", status: "CLOSED", totalDeposited: 30000, returnedAmount: 0, netBalance: 30000, accruedInterest: 903, totalPayout: 30903 },
            { accNo: "SA-2", name: "ABDUL NAEEM", agent: "PP", status: "CLOSED", totalDeposited: 33200, returnedAmount: 0, netBalance: 33200, accruedInterest: 1399, totalPayout: 34599 }
          ]
        });
      }
      else if (func === "getAuditLogs") {
        cb({
          success: true,
          logs: [
            { logId: "LOG-0005", timestamp: "2026-11-18 18:30:00", action: "SCHEMA_VERIFY", accountRef: "SYSTEM", entity: "Database Engine", dateAffected: "-", oldVal: "-", newVal: "-", operator: "Master (2020)", details: "Verified all 6 tabs and schemas automatically." },
            { logId: "LOG-0004", timestamp: "2026-11-18 18:15:20", action: "DAILY_DEPOSIT", accountRef: "SA-1", entity: "AAGNNYA JAISWAL", dateAffected: "2026-11-18", oldVal: "0", newVal: "500", operator: "Master (2020)", details: "Recorded Collection Deposit of ₹500" },
            { logId: "LOG-0003", timestamp: "2026-11-18 17:40:10", action: "COLLECTION_DELETED", accountRef: "SA-4", entity: "ANNA S", dateAffected: "2026-11-17", oldVal: "200", newVal: "0", operator: "Master (2020)", details: "Deleted collection of ₹200" }
          ]
        });
      }
      else if (func === "getStaleAccounts") {
        cb({
          success: true,
          accounts: [
            { row: 6, accNo: "SA-4", name: "ANNA S", phone: "9819998877", agent: "PP", netBalance: -72975, lastDepositDate: "12/09/2026", daysInactive: 67 },
            { row: 12, accNo: "SA-10", name: "ABDULLA SHAIKH", phone: "9820554433", agent: "CC", netBalance: 800, lastDepositDate: "05/08/2026", daysInactive: 105 },
            { row: 15, accNo: "SA-13", name: "ABDUL SHAH (GANI)", phone: "9867001122", agent: "PP", netBalance: 34400, lastDepositDate: "01/06/2025", daysInactive: 170 }
          ]
        });
      }
      else if (func === "ensureDatabaseSchema") {
        cb({ success: true, message: "Database schema verified. 6 tabs active.", createdTabs: [], repairedTabs: [] });
      }
      else {
        cb({ success: true, message: "Mock response for " + func });
      }
    }
  