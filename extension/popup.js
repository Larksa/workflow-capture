// Popup script for manual connection control

document.addEventListener('DOMContentLoaded', () => {
    const statusDiv = document.getElementById('status');
    const connectBtn = document.getElementById('connectBtn');
    
    // Check current connection status
    chrome.runtime.sendMessage({ type: 'GET_CONNECTION_STATUS' }, (response) => {
        updateStatus(response?.connected || false);
    });
    
    // Connect button handler
    connectBtn.addEventListener('click', () => {
        connectBtn.disabled = true;
        connectBtn.textContent = 'Connecting...';
        
        chrome.runtime.sendMessage({ type: 'TRY_CONNECT' }, (response) => {
            console.log('Connection attempt:', response);
            
            // Check status after a moment
            setTimeout(() => {
                chrome.runtime.sendMessage({ type: 'GET_CONNECTION_STATUS' }, (response) => {
                    updateStatus(response?.connected || false);
                    connectBtn.disabled = false;
                    connectBtn.textContent = 'Connect to Python Server';
                });
            }, 1000);
        });
    });
    
    function updateStatus(connected) {
        if (connected) {
            statusDiv.textContent = '✓ Connected to Python Server';
            statusDiv.className = 'status connected';
            connectBtn.disabled = true;
            connectBtn.textContent = 'Already Connected';
        } else {
            statusDiv.textContent = '✗ Not Connected';
            statusDiv.className = 'status disconnected';
            connectBtn.disabled = false;
            connectBtn.textContent = 'Connect to Python Server';
        }
    }
});