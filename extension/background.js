/**
 * Background Service Worker - Manages extension lifecycle
 * Minimal implementation - most work done in content script
 */

// Extension installed/updated
chrome.runtime.onInstalled.addListener(() => {
    console.log('Process Capture Browser Helper installed');
});

// Handle extension icon click
chrome.action.onClicked.addListener((tab) => {
    // Could add a popup or toggle recording here
    console.log('Extension clicked on tab:', tab.url);
});