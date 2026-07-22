/**
 * doubao-daily-stock — A股热点复盘看板
 * v2.0 - 改进的数据加载机制
 * - 清单文件优先
 * - 文件名扫描兜底（最近30天）
 * - 增量合并，避免重复请求
 * - 1分钟自动刷新 + 页面可见性触发
 */
 
const STATE = {
    knownIds: new Set(),
    reports: [],
    filteredReports: [],
    activeId: null,
    filter: 'all',
    lastFetchTime: 0,
};
 
const SCAN_DAYS = 30;
const REFRESH_MS = 60000;
 const MANIFEST_PATH = '../reports/index.json';
 
function $(sel) { return document.querySelector(sel); }
function $$(sel) { return document.querySelectorAll(sel); }
 
function fmt(val, digits) {
    if (val === null || val === undefined || val === '-') return '—';
    const n = typeof val === 'string' ? parseFloat(val) : val;
    if (isNaN(n)) return val;
    return n.toFixed(digits ?? (n % 1 === 0 ? 0 : 2));
}
 
function changeColor(val) {
    if (val === null || val === undefined) return '';
    const n = typeof val === 'string' ? parseFloat(val) : val;
    if (isNaN(n)) return '';
    return n > 0 ? 'up' : (n < 0 ? 'down' : '');
}
 
function changeSign(val) {
    if (val === null || val === undefined) return '—';
    const n = typeof val === 'string' ? parseFloat(val) : val;
    if (isNaN(n)) return val;
    return (n > 0 ? '+' : '') + fmt(n);
}
 
function generateCandidates() {
    const today = new Date();
    const files = [];
    for (let i = 0; i < SCAN_DAYS; i++) {
        const d = new Date(today);
        d.setDate(d.getDate() - i);
        const ds = d.toISOString().slice(0, 10).replace(/-/g, '');
        files.push(`${ds}_premarket.json`, `${ds}_closing.json`);
    }
    return files;
}
 
async function tryLoadManifest() {
    try {
        const resp = await fetch(MANIFEST_PATH + '?_=' + Date.now());
        if (!resp.ok) return null;
        const manifest = await resp.json();
        return Array.isArray(manifest.files) ? manifest.files : null;
    } catch (e) {
        return null;
    }
}
 
async function loadReportList() {
    STATE.lastFetchTime = Date.now();
    let fileList = await tryLoadManifest();
    if (!fileList) fileList = generateCandidates();
    let newCount = 0;
    for (const file of fileList) {
        if (STATE.knownIds.has(file)) continue;
        try {
             const resp = await fetch(`../reports/${file}?_=${Date.now()}`);
            if (!resp.ok) continue;
            const json = await resp.json();
            STATE.knownIds.add(file);
            STATE.reports.push({
                id: file.replace('.json', ''),
                file: file,
                date: json.date || file.slice(0, 8),
                type: json.type || (file.includes('premarket') ? 'premarket' : 'closing'),
                timestamp: json.timestamp || '',
                data: json,
            });
            newCount++;
        } catch (e) { /* skip */ }
    }
    if (newCount > 0 || STATE.reports.length === 0) {
        STATE.reports.sort((a, b) => b.id.localeCompare(a.id));
        applyFilter();
        renderSidebar();
        updateTimestamp();
        if (STATE.reports.length > 0 && !STATE.activeId) {
            selectReport(STATE.reports[0].id);
        }
    }
}
 
function applyFilter() {
    STATE.filteredReports = STATE.filter === 'all'
        ? [...STATE.reports]
        : STATE.reports.filter(r => r.type === STATE.filter);
}
 
function renderSidebar() {
    const list = $('#reportList');
    if (STATE.filteredReports.length === 0) {
        list.innerHTML = '<div class="loading-spinner">暂无报告，请先执行数据采集</div>';
        return;
    }
    list.innerHTML = STATE.filteredReports.map(r => `
        <div class="report-item ${STATE.activeId === r.id ? 'active' : ''}"
             onclick="selectReport('${r.id}')">
            <div class="item-date">${r.date}</div>
            <div class="item-type">
                <span class="type-dot ${r.type}"></span>
                ${r.type === 'premarket' ? '早盘' : '收盘'}
                <span style="color:var(--text-muted);font-size:0.7rem;">${r.timestamp ? r.timestamp.slice(11, 16) : ''}</span>
            </div>
        </div>
    `).join('');
}
 
function updateTimestamp() {
    const count = STATE.reports.length;
    $('#lastUpdate').textContent = `共 ${count} 份报告 · ${new Date().toLocaleString('zh-CN', { hour12: false })}`;
}
 
function selectReport(id) {
    STATE.activeId = id;
    const report = STATE.reports.find(r => r.id === id);
    if (!report) return;
    renderSidebar();
    renderReport(report);
}
 
function renderReport(report) {
    const d = report.data;
    const data = d.data || d;
    $('#welcomeScreen').style.display = 'none';
    $('#reportContent').style.display = 'block';
    $('#reportDate').textContent = report.date;
    const badge = $('#reportTypeBadge');
    badge.textContent = report.type === 'premarket' ? '早盘' : '收盘';
    badge.className = `report-type-badge ${report.type}`;
    $('#reportTimestamp').textContent = `采集: ${report.timestamp || '—'}`;
    $('#oneLinerText').textContent = data.conclusion || data.one_liner || '(由 Codex 生成中文内参时填入)';
    const tempVal = data.temp || data.market_temp || '—';
    const tempEl = $('#marketTempBody .temp-value');
    tempEl.textContent = tempVal;
    tempEl.className = `temp-value ${tempVal}`;
    const indices = data.indices || {};
    const totalTurnover = Object.values(indices).reduce((sum, idx) => {
        return sum + (parseFloat(idx['成交额(亿)'] || idx['成交额(万)'] || 0) || 0);
    }, 0);
    $('#turnoverBody .stat-value').textContent = totalTurnover > 0 ? `${fmt(totalTurnover, 0)} 亿` : '—';
    $('#upDownBody .stat-value').textContent = '—';
    const limitData = data.limit_up || {};
    const upCount = (limitData.涨停 || []).length;
    const downCount = (limitData.跌停 || []).length;
    $('#limitBody .stat-value').innerHTML = upCount > 0 || downCount > 0
        ? `<span class="up">+${upCount}</span> / <span class="down">-${downCount}</span>`
        : '—';
    renderIndexTable(indices);
    renderHotspots(data.hotspots || data.hot_topics || []);
    renderIndustryTable(data.industry || []);
    renderLimitAnalysis(limitData);
    renderWatchList(data.watch_list || data.watchlist || []);
    renderPositionNotes(data.position_notes || data.position || '');
    renderSources(data.sources || []);
    window._currentReport = report;
}
 
function renderIndexTable(indices) {
    if (!indices || Object.keys(indices).length === 0) {
        $('#indexTable').innerHTML = '<span style="color:var(--text-muted);">暂无指数数据</span>';
        return;
    }
    let html = `<table class="data-table"><thead><tr>
        <th>指数</th><th>最新价</th><th>涨跌幅</th><th>涨跌额</th><th>最高</th><th>最低</th>
    </tr></thead><tbody>`;
    for (const [name, idx] of Object.entries(indices)) {
        const changePct = idx['涨跌幅(%)'] ?? idx['涨跌幅%'];
        const changeAmt = idx['涨跌额'];
        html += `<tr>
            <td><strong>${name}</strong></td>
            <td>${fmt(idx['最新价'])}</td>
            <td class="${changeColor(changePct)}">${changeSign(changePct)}%</td>
            <td class="${changeColor(changeAmt)}">${changeSign(changeAmt)}</td>
            <td>${fmt(idx['最高价'])}</td>
            <td>${fmt(idx['最低价'])}</td>
        </tr>`;
    }
    html += '</tbody></table>';
    $('#indexTable').innerHTML = html;
}
 
function renderHotspots(hotspots) {
    if (!hotspots || hotspots.length === 0) {
        $('#hotspotsList').innerHTML = '<span style="color:var(--text-muted);">暂无热点数据</span>';
        return;
    }
    $('#hotspotsList').innerHTML = hotspots.slice(0, 5).map(h => `
        <div class="hotspot-item">
            <div class="hotspot-title">${h.name || h.title || '—'}</div>
            <div class="hotspot-meta">
                <span>${h.source ? `📰 ${h.source}` : ''}</span>
                <span>${h.strength ? `💪 强度: ${h.strength}` : ''}</span>
                <span>${h.sustainability ? `⏳ 持续性: ${h.sustainability}` : ''}</span>
                <span>${h.tag ? `🏷️ ${h.tag}` : ''}</span>
            </div>
            ${h.description ? `<div style="font-size:0.82rem;color:var(--text-secondary);margin-top:4px;">${h.description}</div>` : ''}
            ${h.risk ? `<div style="font-size:0.78rem;color:var(--accent-red);margin-top:2px;">⚠️ ${h.risk}</div>` : ''}
        </div>
    `).join('');
}
 
function renderIndustryTable(industries) {
    if (!industries || industries.length === 0) {
        $('#industryTable').innerHTML = '<span style="color:var(--text-muted);">暂无行业数据</span>';
        return;
    }
    let html = `<table class="data-table"><thead><tr>
        <th>行业板块</th><th>涨跌幅</th><th>上涨家数</th><th>下跌家数</th>
    </tr></thead><tbody>`;
    for (const ind of industries) {
        const change = ind['涨跌幅(%)'];
        html += `<tr>
            <td>${ind['板块名称'] || ind['板块代码'] || '—'}</td>
            <td class="${changeColor(change)}">${changeSign(change)}%</td>
            <td>${fmt(ind['上涨家数'])}</td>
            <td>${fmt(ind['下跌家数'])}</td>
        </tr>`;
    }
    html += '</tbody></table>';
    $('#industryTable').innerHTML = html;
}
 
function renderLimitAnalysis(limitData) {
    if (!limitData) {
        $('#limitUpList').innerHTML = '<span style="color:var(--text-muted);font-size:0.82rem;">—</span>';
        $('#limitDownList').innerHTML = '<span style="color:var(--text-muted);font-size:0.82rem;">—</span>';
        return;
    }
    const upStocks = limitData.涨停 || [];
    const downStocks = limitData.跌停 || [];
    $('#limitUpList').innerHTML = upStocks.length > 0
        ? upStocks.map(s => `<div class="limit-stock">
            <span class="name">${s['股票名称'] || s['股票代码'] || '—'}</span>
            <span class="change up">${changeSign(s['涨跌幅(%)'])}%</span>
        </div>`).join('')
        : '<span style="color:var(--text-muted);font-size:0.82rem;">无涨停</span>';
    $('#limitDownList').innerHTML = downStocks.length > 0
        ? downStocks.map(s => `<div class="limit-stock">
            <span class="name">${s['股票名称'] || s['股票代码'] || '—'}</span>
            <span class="change down">${changeSign(s['涨跌幅(%)'])}%</span>
        </div>`).join('')
        : '<span style="color:var(--text-muted);font-size:0.82rem;">无跌停</span>';
}
 
function renderWatchList(items) {
    if (!items || items.length === 0) {
        $('#watchList').innerHTML = '<li style="color:var(--text-muted);">暂无观察清单</li>';
        return;
    }
    $('#watchList').innerHTML = items.map(item => `<li>${item.question || item.text || item}</li>`).join('');
}
 
function renderPositionNotes(content) {
    if (!content) {
        $('#positionContent').innerHTML = '<span style="color:var(--text-muted);">暂无持仓检查内容</span>';
        return;
    }
    $('#positionContent').innerHTML = typeof content === 'string' ? content : JSON.stringify(content, null, 2);
}
 
function renderSources(sources) {
    if (!sources || sources.length === 0) {
        $('#sourcesList').innerHTML = '<span style="color:var(--text-muted);">暂无来源列表</span>';
        return;
    }
    $('#sourcesList').innerHTML = sources.map(s => `
        <div class="source-item">
            <span class="source-level ${s.level || 'B'}">${s.level || 'B'}</span>
            ${s.url ? `<a href="${s.url}" target="_blank">${s.title || s.url}</a>` : s.title || s.url || '—'}
            <span style="color:var(--text-muted);font-size:0.75rem;">${s.source || ''}</span>
        </div>
    `).join('');
}
 
function exportCurrentReport() {
    const report = window._currentReport;
    if (!report) return;
    const blob = new Blob([JSON.stringify(report.data, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = report.file;
    a.click();
    URL.revokeObjectURL(url);
}
 
let refreshPending = false;
async function doRefresh() {
    if (refreshPending) return;
    refreshPending = true;
    try {
        await loadReportList();
    } finally {
        refreshPending = false;
    }
}
 
document.addEventListener('DOMContentLoaded', () => {
    loadReportList();
    $$('.filter-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            $$('.filter-btn').forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            STATE.filter = btn.dataset.filter;
            applyFilter();
            renderSidebar();
        });
    });
    setInterval(doRefresh, REFRESH_MS);
    document.addEventListener('visibilitychange', () => {
        if (document.visibilityState === 'visible') {
            const elapsed = Date.now() - STATE.lastFetchTime;
            if (elapsed > REFRESH_MS * 2) doRefresh();
        }
    });
});
