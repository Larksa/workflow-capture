/**
 * Content Script - Captures DOM selectors and highlights elements
 * Runs in every web page to capture context
 */

// WebSocket connection to Python bridge
let ws = null;
let isRecording = false;
let highlightedElement = null;

// Connect to Python bridge
function connectToBridge() {
    console.log('[Process Capture] Attempting to connect to ws://localhost:9876...');
    try {
        ws = new WebSocket('ws://localhost:9876');
        
        ws.onopen = () => {
            console.log('[Process Capture] ✅ Connected to Python bridge!');
            // Add visual indicator
            showStatus('connected');
        };
        
        ws.onclose = () => {
            console.log('[Process Capture] Connection closed');
            showStatus('disconnected');
            ws = null;
            // Don't auto-reconnect - wait for manual reconnection
            // setTimeout(connectToBridge, 2000);
        };
        
        ws.onerror = (error) => {
            console.error('[Process Capture] WebSocket error:', error);
            console.log('[Process Capture] Is Python capture_with_session.py running?');
        };
        
        ws.onmessage = (event) => {
            console.log('[Process Capture] Message from Python:', event.data);
            const data = JSON.parse(event.data);
            if (data.command === 'start_recording') {
                isRecording = true;
                showStatus('recording');
                console.log('[Process Capture] Recording started - green highlights enabled');
            } else if (data.command === 'stop_recording') {
                isRecording = false;
                showStatus('connected');
                console.log('[Process Capture] Recording stopped');
            }
        };
    } catch (error) {
        console.error('[Process Capture] Failed to connect:', error);
        // Don't auto-retry
        // setTimeout(connectToBridge, 2000);
    }
}

// Get unique selector for element
function getSelector(element) {
    // Try ID first
    if (element.id) {
        return `#${element.id}`;
    }
    
    // Try unique class combination
    if (element.className && typeof element.className === 'string') {
        const classes = element.className.trim().split(/\s+/);
        if (classes.length > 0) {
            const classSelector = '.' + classes.join('.');
            if (document.querySelectorAll(classSelector).length === 1) {
                return classSelector;
            }
        }
    }
    
    // Build path selector
    const path = [];
    let current = element;
    
    while (current && current.nodeType === Node.ELEMENT_NODE) {
        let selector = current.nodeName.toLowerCase();
        
        if (current.id) {
            selector = `#${current.id}`;
            path.unshift(selector);
            break;
        } else if (current.className && typeof current.className === 'string') {
            selector += '.' + current.className.trim().split(/\s+/).join('.');
        }
        
        // Add nth-child if needed
        let sibling = current;
        let nth = 1;
        while (sibling.previousElementSibling) {
            sibling = sibling.previousElementSibling;
            if (sibling.nodeName === current.nodeName) {
                nth++;
            }
        }
        
        if (nth > 1) {
            selector += `:nth-of-type(${nth})`;
        }
        
        path.unshift(selector);
        current = current.parentElement;
    }
    
    return path.join(' > ');
}

// Get XPath for element
function getXPath(element) {
    if (element.id) {
        return `//*[@id="${element.id}"]`;
    }
    
    const path = [];
    let current = element;
    
    while (current && current.nodeType === Node.ELEMENT_NODE) {
        let index = 1;
        let sibling = current.previousSibling;
        
        while (sibling) {
            if (sibling.nodeType === Node.ELEMENT_NODE && sibling.nodeName === current.nodeName) {
                index++;
            }
            sibling = sibling.previousSibling;
        }
        
        const tagName = current.nodeName.toLowerCase();
        const pathPart = `${tagName}[${index}]`;
        path.unshift(pathPart);
        
        current = current.parentElement;
    }
    
    return '/' + path.join('/');
}

// Highlight element on hover
function highlightElement(element) {
    if (highlightedElement) {
        highlightedElement.style.outline = '';
        highlightedElement.style.boxShadow = '';
    }
    
    if (element && isRecording) {  // Only highlight when recording
        // Green outline with subtle glow effect
        element.style.outline = '3px solid #00ff00';
        element.style.boxShadow = '0 0 10px rgba(0, 255, 0, 0.5)';
        highlightedElement = element;
    }
}

// Show recording status
function showStatus(status) {
    // Remove existing status
    const existing = document.getElementById('process-capture-status');
    if (existing) {
        existing.remove();
    }
    
    // Create status indicator
    const indicator = document.createElement('div');
    indicator.id = 'process-capture-status';
    indicator.style.cssText = `
        position: fixed;
        top: 10px;
        right: 10px;
        padding: 8px 12px;
        border-radius: 20px;
        font-family: system-ui, -apple-system, sans-serif;
        font-size: 12px;
        font-weight: 500;
        z-index: 999999;
        pointer-events: none;
        transition: all 0.3s ease;
    `;
    
    switch (status) {
        case 'connected':
            indicator.textContent = '✓ Process Capture Ready';
            indicator.style.background = '#e8f5e9';
            indicator.style.color = '#2e7d32';
            indicator.style.border = '1px solid #4caf50';
            break;
        case 'recording':
            indicator.textContent = '⏺ Recording...';
            indicator.style.background = '#ffebee';
            indicator.style.color = '#c62828';
            indicator.style.border = '1px solid #f44336';
            break;
        case 'disconnected':
            indicator.textContent = '⚠ Process Capture Disconnected';
            indicator.style.background = '#fff3e0';
            indicator.style.color = '#e65100';
            indicator.style.border = '1px solid #ff9800';
            break;
    }
    
    document.body.appendChild(indicator);
    
    // Auto-hide after 3 seconds if not recording
    if (status !== 'recording') {
        setTimeout(() => {
            if (indicator.parentNode) {
                indicator.style.opacity = '0';
                setTimeout(() => indicator.remove(), 300);
            }
        }, 3000);
    }
}

// Capture click events
document.addEventListener('click', (event) => {
    console.log('[Process Capture] Click detected on:', event.target.tagName);
    
    if (!ws) {
        console.log('[Process Capture] WebSocket not initialized, trying to connect...');
        connectToBridge();
        return;
    }
    
    if (ws.readyState !== WebSocket.OPEN) {
        console.log('[Process Capture] WebSocket not open, state:', ws.readyState);
        console.log('[Process Capture] States: 0=CONNECTING, 1=OPEN, 2=CLOSING, 3=CLOSED');
        return;
    }
    
    const element = event.target;
    const rect = element.getBoundingClientRect();
    
    const context = {
        type: 'browser_click',
        selector: getSelector(element),
        xpath: getXPath(element),
        tagName: element.tagName.toLowerCase(),
        text: element.textContent.substring(0, 100).trim(),
        value: element.value || null,
        href: element.href || null,
        classes: element.className || null,
        id: element.id || null,
        x: event.pageX,
        y: event.pageY,
        screenX: event.screenX,
        screenY: event.screenY,
        elementRect: {
            top: rect.top,
            left: rect.left,
            width: rect.width,
            height: rect.height
        },
        url: window.location.href,
        title: document.title
    };
    
    console.log('[Process Capture] Sending click event:', context.selector);
    
    // Send to bridge
    try {
        ws.send(JSON.stringify(context));
        console.log('[Process Capture] ✅ Click event sent successfully');
    } catch (error) {
        console.error('[Process Capture] Failed to send event:', error);
    }
}, true);

// Capture form inputs
document.addEventListener('input', (event) => {
    if (!ws || ws.readyState !== WebSocket.OPEN) {
        return;
    }
    
    const element = event.target;
    
    if (element.tagName === 'INPUT' || element.tagName === 'TEXTAREA' || element.tagName === 'SELECT') {
        const context = {
            type: 'browser_input',
            selector: getSelector(element),
            xpath: getXPath(element),
            tagName: element.tagName.toLowerCase(),
            inputType: element.type || null,
            name: element.name || null,
            id: element.id || null,
            value: element.value,
            url: window.location.href
        };
        
        ws.send(JSON.stringify(context));
    }
});

// Highlight elements on hover (only when recording)
document.addEventListener('mouseover', (event) => {
    if (ws && ws.readyState === WebSocket.OPEN) {
        highlightElement(event.target);
    }
});

document.addEventListener('mouseout', (event) => {
    if (highlightedElement) {
        highlightedElement.style.outline = '';
        highlightedElement.style.boxShadow = '';
        highlightedElement = null;
    }
});

// Initialize connection
connectToBridge();