(function() {
    // 1. Auto-detect Backend URL from the script source itself
    // If the script is loaded from https://your-app.render.com/static/widget.js
    // it will automatically set apiBaseUrl to https://your-app.render.com
    const scriptTag = document.currentScript || document.querySelector('script[src*="widget.js"]');
    let autoBaseUrl = "http://localhost:8000";
    if (scriptTag && scriptTag.src.includes('http')) {
        try {
            const url = new URL(scriptTag.src);
            autoBaseUrl = url.origin;
        } catch (e) {
            console.warn("AI Widget: Could not auto-detect base URL, using default.");
        }
    }

    // 2. Configuration with Data Attribute support (for multi-store usage)
    const CONFIG = {
        apiBaseUrl: scriptTag?.dataset.apiBaseUrl || autoBaseUrl,
        clientId: scriptTag?.dataset.clientId || "shopify_store_1",
        platform: scriptTag?.dataset.platform || "shopify",
        accessToken: scriptTag?.dataset.accessToken || "your_shopify_token_here",
        aiModel: scriptTag?.dataset.aiModel || "openai",
        storeUrl: scriptTag?.dataset.storeUrl || "http://ujz3xw-fj.myshopify.com",
        botName: scriptTag?.dataset.botName || "Mayilo Assistant",
        initialMessage: scriptTag?.dataset.initialMessage || "👋 Welcome to Mayilo! How can I help you find the perfect outfit today?"
    };

    console.log("AI Widget Initialized with API:", CONFIG.apiBaseUrl);

    // Style Injection
    const injectStyles = () => {
        const style = document.createElement('style');
        style.textContent = `
            @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&display=swap');
            :root {
                --primary-color: #a10035;
                --primary-hover: #760027;
                --bg-gradient: linear-gradient(135deg, #a10035 0%, #760027 100%);
                --glass-bg: rgba(255, 255, 255, 0.95);
                --glass-border: rgba(161, 0, 53, 0.1);
                --text-main: #1f2937;
                --text-muted: #6b7280;
                --bot-msg-bg: #fdf2f4;
                --user-msg-bg: #a10035;
                --shadow: 0 10px 25px -5px rgba(161, 0, 53, 0.1), 0 8px 10px -6px rgba(161, 0, 53, 0.1);
            }
            #ai-chat-widget-container {
                font-family: 'Inter', sans-serif;
                position: fixed;
                bottom: 20px;
                right: 20px;
                z-index: 999999;
                display: flex;
                flex-direction: column;
                align-items: flex-end;
            }
            #ai-chat-bubble {
                width: 60px;
                height: 60px;
                border-radius: 30px;
                background: var(--bg-gradient);
                box-shadow: var(--shadow);
                cursor: pointer;
                display: flex;
                align-items: center;
                justify-content: center;
                transition: transform 0.3s cubic-bezier(0.175, 0.885, 0.32, 1.275), box-shadow 0.3s ease;
            }
            #ai-chat-bubble:hover {
                transform: scale(1.1);
                box-shadow: 0 20px 25px -5px rgba(161, 0, 53, 0.4);
            }
            #ai-chat-bubble svg { width: 30px; height: 30px; fill: white; }
            #ai-chat-window {
                width: 380px;
                height: 600px;
                max-height: calc(100vh - 100px);
                background: var(--glass-bg);
                backdrop-filter: blur(12px);
                -webkit-backdrop-filter: blur(12px);
                border: 1px solid var(--glass-border);
                border-radius: 24px;
                box-shadow: 0 25px 50px -12px rgba(0, 0, 0, 0.15);
                margin-bottom: 20px;
                display: none;
                flex-direction: column;
                overflow: hidden;
                transform-origin: bottom right;
                animation: window-appear 0.4s cubic-bezier(0.175, 0.885, 0.32, 1.1);
            }
            #ai-chat-window.active { display: flex; }
            #ai-chat-header {
                padding: 20px;
                background: var(--bg-gradient);
                color: white;
                display: flex;
                align-items: center;
                justify-content: space-between;
            }
            #ai-chat-header .title-area { display: flex; align-items: center; gap: 12px; }
            #ai-chat-header .status-dot {
                width: 8px; height: 8px; background: #4ade80;
                border-radius: 50%; box-shadow: 0 0 10px #4ade80;
            }
            #ai-chat-header h3 { margin: 0; font-size: 16px; font-weight: 600; }
            #ai-chat-header .close-btn { cursor: pointer; opacity: 0.8; transition: opacity 0.2s; }
            #ai-chat-header .close-btn:hover { opacity: 1; }
            #ai-chat-messages {
                flex: 1; padding: 20px; overflow-y: auto;
                display: flex; flex-direction: column; gap: 16px;
                scrollbar-width: thin;
            }
            #ai-chat-messages::-webkit-scrollbar { width: 4px; }
            #ai-chat-messages::-webkit-scrollbar-thumb { background: rgba(0,0,0,0.1); border-radius: 10px; }
            .chat-msg {
                max-width: 85%; padding: 12px 16px; border-radius: 16px;
                font-size: 14px; line-height: 1.5; position: relative;
                animation: msg-slide 0.3s ease-out;
                word-wrap: break-word;
            }
            .bot-msg { align-self: flex-start; background: var(--bot-msg-bg); color: var(--text-main); border-bottom-left-radius: 4px; }
            .user-msg { align-self: flex-end; background: var(--user-msg-bg); color: white; border-bottom-right-radius: 4px; }
            .typing { display: flex; gap: 4px; padding: 10px 15px; }
            .typing span {
                width: 6px; height: 6px; background: var(--text-muted); border-radius: 50%;
                animation: typing-dots 1.4s infinite; opacity: 0.4;
            }
            .typing span:nth-child(2) { animation-delay: 0.2s; }
            .typing span:nth-child(3) { animation-delay: 0.4s; }
            #ai-chat-input-container {
                padding: 15px 20px; background: white;
                border-top: 1px solid #f3f4f6; display: flex; gap: 10px; align-items: center;
            }
            #ai-chat-input {
                flex: 1; border: 1px solid #e5e7eb; padding: 12px 15px;
                border-radius: 12px; outline: none; font-size: 14px;
                transition: border-color 0.2s;
            }
            #ai-chat-input:focus { border-color: var(--primary-color); }
            #ai-chat-send {
                background: var(--bg-gradient); border: none;
                width: 44px; height: 44px; border-radius: 12px;
                cursor: pointer; display: flex; align-items: center; justify-content: center;
                transition: transform 0.2s;
            }
            #ai-chat-send:hover { transform: scale(1.05); }
            @keyframes bubble-bounce { 0%, 100% { transform: translateY(0); } 50% { transform: translateY(-5px); } }
            @keyframes window-appear { from { opacity: 0; transform: scale(0.9) translateY(20px); } to { opacity: 1; transform: scale(1) translateY(0); } }
            @keyframes msg-slide { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: translateY(0); } }
            @keyframes typing-dots { 0%, 100% { transform: translateY(0); } 50% { transform: translateY(-4px); } }
            @media (max-width: 480px) {
                #ai-chat-window { width: calc(100vw - 40px); height: calc(100vh - 120px); right: 20px; }
            }
        `;
        document.head.appendChild(style);
    };

    // Initialize Widget
    const init = () => {
        injectStyles();

        const container = document.createElement('div');
        container.id = 'ai-chat-widget-container';
        container.innerHTML = `
            <div id="ai-chat-window">
                <div id="ai-chat-header">
                    <div class="title-area">
                        <div class="status-dot"></div>
                        <h3>${CONFIG.botName}</h3>
                    </div>
                    <div class="close-btn" id="ai-chat-close">
                        <svg viewBox="0 0 24 24" width="24" height="24"><path d="M19 6.41L17.59 5 12 10.59 6.41 5 5 6.41 10.59 12 5 17.59 6.41 19 12 13.41 17.59 19 19 17.59 13.41 12z" fill="currentColor"/></svg>
                    </div>
                </div>
                <div id="ai-chat-messages"></div>
                <div id="ai-chat-input-container">
                    <input type="text" id="ai-chat-input" placeholder="Type a message..." autocomplete="off">
                    <button id="ai-chat-send">
                        <svg viewBox="0 0 24 24" width="20" height="20" fill="white"><path d="M2.01 21L23 12 2.01 3 2 10l15 2-15 2z"/></svg>
                    </button>
                </div>
            </div>
            <div id="ai-chat-bubble">
                <svg viewBox="0 0 24 24" width="30" height="30" fill="white"><path d="M20 2H4c-1.1 0-2 .9-2 2v18l4-4h14c1.1 0 2-.9 2-2V4c0-1.1-.9-2-2-2zm0 14H5.17L4 17.17V4h16v12z"/></svg>
            </div>
        `;
        document.body.appendChild(container);

        const bubble = document.getElementById('ai-chat-bubble');
        const window = document.getElementById('ai-chat-window');
        const closeBtn = document.getElementById('ai-chat-close');
        const input = document.getElementById('ai-chat-input');
        const sendBtn = document.getElementById('ai-chat-send');
        const messagesArea = document.getElementById('ai-chat-messages');

        let userId = localStorage.getItem('ai_chat_user_id');
        if (!userId) {
            userId = 'user_' + Math.random().toString(36).substr(2, 9);
            localStorage.setItem('ai_chat_user_id', userId);
        }

        bubble.addEventListener('click', () => {
            window.classList.toggle('active');
            if (window.classList.contains('active')) {
                input.focus();
                if (messagesArea.children.length === 0) {
                    addMessage(CONFIG.initialMessage, 'bot');
                }
            }
        });

        closeBtn.addEventListener('click', () => window.classList.remove('active'));

        const handleSend = () => {
            const text = input.value.trim();
            if (!text) return;

            addMessage(text, 'user');
            input.value = '';
            
            const typingId = showTyping();

            fetch(`${CONFIG.apiBaseUrl}/chat`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-Client-ID': CONFIG.clientId,
                    'X-Platform': CONFIG.platform,
                    'X-Access-Token': CONFIG.accessToken,
                    'X-AI-Model': CONFIG.aiModel,
                    'X-Store-URL': CONFIG.storeUrl
                },
                body: JSON.stringify({ user_id: userId, message: text })
            })
            .then(res => res.json())
            .then(data => {
                removeTyping(typingId);
                if (data.success) {
                    addMessage(data.answer, 'bot');
                } else {
                    addMessage("Sorry, I'm having trouble connecting. Please try again.", 'bot');
                }
            })
            .catch(err => {
                removeTyping(typingId);
                addMessage("Error: Could not reach the server.", 'bot');
            });
        };

        sendBtn.addEventListener('click', handleSend);
        input.addEventListener('keypress', (e) => { if (e.key === 'Enter') handleSend(); });

        function addMessage(text, sender) {
            const div = document.createElement('div');
            div.className = `chat-msg ${sender}-msg`;
            div.textContent = text;
            messagesArea.appendChild(div);
            messagesArea.scrollTop = messagesArea.scrollHeight;
        }

        function showTyping() {
            const id = 'typing-' + Date.now();
            const div = document.createElement('div');
            div.id = id; div.className = 'typing';
            div.innerHTML = '<span></span><span></span><span></span>';
            messagesArea.appendChild(div);
            messagesArea.scrollTop = messagesArea.scrollHeight;
            return id;
        }

        function removeTyping(id) {
            const el = document.getElementById(id);
            if (el) el.remove();
        }
    };

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', init);
    } else {
        init();
    }
})();
