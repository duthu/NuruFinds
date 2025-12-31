chrome.runtime.onMessage.addListener((msg, sender, sendResponse) => {
    if (msg.type === 'DOWNLOAD_URLS') {
        chrome.storage.local.get({ savedUrls: [] }, (data) => {
            if (!data.savedUrls || data.savedUrls.length === 0) {
                sendResponse({ ok: false });
                return;
            }

            const content = data.savedUrls.join('\n');
            // Using Base64 encoding for the data URL is more stable for large lists
            const base64Content = btoa(unescape(encodeURIComponent(content)));
            const dataUrl = 'data:text/plain;base64,' + base64Content;

            chrome.downloads.download({
                url: dataUrl,
                filename: 'google-search-results.txt',
                conflictAction: 'uniquify',
                saveAs: true
            }, (downloadId) => {
                if (chrome.runtime.lastError) {
                    sendResponse({ ok: false });
                } else {
                    sendResponse({ ok: true });
                }
            });
        });
        return true; // Keeps the message channel open for the async response
    }
});