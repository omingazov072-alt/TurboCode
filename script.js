const chatHistory = document.getElementById('chat-history');
const emptyState = document.getElementById('empty-state');
const messageInput = document.getElementById('message-input');
const sendBtn = document.getElementById('send-btn');

// Отправка по Enter (без Shift)
messageInput.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        sendMessage();
    }
});

sendBtn.addEventListener('click', sendMessage);

async function sendMessage() {
    const text = messageInput.value.trim();
    if (!text) return;

    // Убираем пустой экран
    if (emptyState) emptyState.style.display = 'none';

    // Добавляем сообщение пользователя
    addMessage(text, 'user');
    messageInput.value = '';
    messageInput.style.height = 'auto';
    
    // Блокируем кнопку и показываем загрузку
    sendBtn.disabled = true;
    const loadingMsg = addMessage('Агент думает...', 'bot');

    try {
        const response = await fetch('/api/chat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ message: text })
        });

        const data = await response.json();
        
        // Удаляем сообщение о загрузке и добавляем реальный ответ
        loadingMsg.remove();
        addMessage(data.response, 'bot');
        
    } catch (error) {
        loadingMsg.remove();
        addMessage('Ошибка соединения с сервером.', 'bot');
    } finally {
        sendBtn.disabled = false;
        messageInput.focus();
    }
}

function addMessage(text, sender) {
    const msgDiv = document.createElement('div');
    msgDiv.classList.add('message', sender);
    msgDiv.textContent = text;
    chatHistory.appendChild(msgDiv);
    chatHistory.scrollTop = chatHistory.scrollHeight;
    return msgDiv;
}

// Авто-увеличение высоты textarea
messageInput.addEventListener('input', function() {
    this.style.height = 'auto';
    this.style.height = (this.scrollHeight) + 'px';
});