const statusDiv = document.getElementById('status');
function updateStatus(msg) {
    statusDiv.innerText = msg;
    setTimeout(() => { statusDiv.innerText = ""; }, 3000);
}

// --- 1. SCRAPE & APPEND ---
// --- 1. SCRAPE & APPEND ---
document.getElementById('saveBtn').addEventListener('click', async () => {
    let [tab] = await chrome.tabs.query({ active: true, currentWindow: true });

    if (!tab.url.includes("google.com/search")) {
        updateStatus("Not a search page");
        return;
    }

    chrome.scripting.executeScript({
        target: { tabId: tab.id },
        func: () => {
            const links = Array.from(document.querySelectorAll('a'))
                .filter(a => a.hasAttribute('data-ved') && a.querySelector('h3'));

            return links.map(a => {
                try {
                    const urlObj = new URL(a.href);
                    // This removes the ?srsltid=... and any other tracking params
                    urlObj.searchParams.delete('srsltid');
                    // Return the URL without the trailing '?' if it's now empty
                    return urlObj.toString().replace(/\?$/, '');
                } catch (e) {
                    return a.href;
                }
            }).filter(href => href && href.startsWith('http'));
        }
    }, (results) => {
        if (!results || !results[0].result) return;
        const newFound = results[0].result;

        chrome.storage.local.get({ savedUrls: [] }, (data) => {
            const oldList = data.savedUrls;
            // The Set now handles uniqueness on the CLEANED URLs
            const combined = [...new Set([...oldList, ...newFound])];

            chrome.storage.local.set({ savedUrls: combined }, () => {
                const addedCount = combined.length - oldList.length;
                updateStatus(`Added ${addedCount} new! (Total: ${combined.length})`);

                chrome.scripting.executeScript({
                    target: { tabId: tab.id },
                    args: [combined],
                    func: (fullList) => {
                        console.log("%c[Google URL Saver] Cleaned & Accumulated List:", "color: #2196F3; font-weight: bold;");
                        console.table(fullList);
                    }
                });
            });
        });
    });
});
// --- 2. DOWNLOAD (Sends to Background) ---
document.getElementById('downloadBtn').addEventListener('click', () => {
    chrome.runtime.sendMessage({ type: 'DOWNLOAD_URLS' }, (res) => {
        if (chrome.runtime.lastError) {
            console.error(chrome.runtime.lastError);
            updateStatus("Error: Background script busy");
        } else if (res && res.ok) {
            updateStatus("Downloaded!");
        } else {
            updateStatus("No links to download");
        }
    });
});

// --- 3. CLEAR ---
document.getElementById('clearBtn').addEventListener('click', () => {
    chrome.storage.local.set({ savedUrls: [] }, () => {
        updateStatus("Cleared!");
    });
});