import React, { useState, useRef, useEffect } from 'react';
import { Send, Leaf, Loader2 } from 'lucide-react';
import { useAuth } from '../contexts/AuthContext';

const initialMessages: Message[] = [
  {
    id: 1,
    sender: 'ai',
    text: "Hello Alex! I noticed you've been consistent with logging your commutes. Ready to tackle your energy bill next?",
    timestamp: '10:00 AM'
  },
  {
    id: 2,
    sender: 'user',
    text: "Yes, definitely. Where should I start?",
    timestamp: '10:02 AM'
  },
  {
    id: 3,
    sender: 'ai',
    text: "Great! First, let's identify the biggest energy drain in your home. Are you currently using LED bulbs in your main living areas?",
    timestamp: '10:03 AM'
  }
];

const quickReplies = [
  "How do I reduce my energy bill?",
  "Suggest a low-carbon recipe",
  "What is my current streak?"
];

interface Message {
  id: number;
  sender: 'ai' | 'user';
  text: string;
  timestamp: string;
}

const AICoaching: React.FC = () => {
  const { getToken } = useAuth();
  const [messages, setMessages] = useState<Message[]>(initialMessages);
  const [inputValue, setInputValue] = useState('');
  const [isTyping, setIsTyping] = useState(false);
  const endOfMessagesRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    endOfMessagesRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isTyping]);

  const handleSend = async () => {
    if (!inputValue.trim()) return;
    
    const textToSend = inputValue;
    const newUserMsg: Message = {
      id: messages.length + 1,
      sender: 'user',
      text: textToSend,
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
    };
    
    setMessages(prev => [...prev, newUserMsg]);
    setInputValue('');
    setIsTyping(true);

    try {
      const token = await getToken();
      
      const history = messages.map(m => ({
        role: m.sender === 'ai' ? 'assistant' : 'user',
        content: m.text
      }));

      const response = await fetch(`${import.meta.env.VITE_API_BASE_URL}/api/chat/message`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`
        },
        body: JSON.stringify({
          message: textToSend,
          conversation_history: history
        })
      });

      if (!response.body) throw new Error("No response body");

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      
      let aiText = '';
      const aiMsgId = messages.length + 2;

      // Add placeholder AI message
      setMessages(prev => [...prev, {
        id: aiMsgId,
        sender: 'ai',
        text: '',
        timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
      }]);

      while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        
        const chunk = decoder.decode(value);
        const lines = chunk.split('\n\n');
        
        for (const line of lines) {
          if (line.startsWith('data: ')) {
            const data = line.slice(6);
            if (data === '[DONE]') break;
            try {
              const parsed = JSON.parse(data);
              if (parsed.text) {
                aiText += parsed.text;
                // Update the AI message text in state
                setMessages(prev => prev.map(m => m.id === aiMsgId ? { ...m, text: aiText } : m));
              }
            } catch (e) {
              console.error("Parse error", e);
            }
          }
        }
      }
    } catch (err) {
      console.error(err);
      setMessages(prev => [...prev, {
        id: Date.now(),
        sender: 'ai',
        text: 'Sorry, I encountered an error connecting to the backend.',
        timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
      }]);
    } finally {
      setIsTyping(false);
    }
  };

  return (
    <div style={styles.page}>
      <div className="container" style={styles.container}>
        
        {/* Chat Area */}
        <div style={styles.chatArea}>
          {messages.map((msg) => (
            <div 
              key={msg.id} 
              style={{
                ...styles.messageRow,
                justifyContent: msg.sender === 'user' ? 'flex-end' : 'flex-start'
              }}
            >
              {msg.sender === 'ai' && (
                <div style={styles.aiAvatar}>
                  <Leaf size={16} color="var(--color-primary)" />
                </div>
              )}
              
              <div 
                style={{
                  ...styles.bubble,
                  ...(msg.sender === 'user' ? styles.userBubble : styles.aiBubble)
                }}
              >
                <p className="text-body-md" style={{ color: msg.sender === 'user' ? 'white' : 'var(--color-on-surface)' }}>
                  {msg.text}
                </p>
                <span className="text-label-sm" style={{ 
                  color: msg.sender === 'user' ? 'rgba(255,255,255,0.7)' : 'var(--color-outline)',
                  display: 'block',
                  textAlign: 'right',
                  marginTop: '4px'
                }}>
                  {msg.timestamp}
                </span>
              </div>
            </div>
          ))}
          {isTyping && (
            <div style={{ ...styles.messageRow, justifyContent: 'flex-start' }}>
              <div style={styles.aiAvatar}>
                <Loader2 size={16} color="var(--color-primary)" className="animate-spin" />
              </div>
              <div style={{ ...styles.bubble, ...styles.aiBubble }}>
                <p className="text-body-md" style={{ color: 'var(--color-on-surface)' }}>Thinking...</p>
              </div>
            </div>
          )}
          <div ref={endOfMessagesRef} />
        </div>

        {/* Input Area */}
        <div style={styles.inputSection}>
          <div style={styles.quickReplies}>
            {quickReplies.map((reply, idx) => (
              <button 
                key={idx} 
                style={styles.chip}
                onClick={() => setInputValue(reply)}
              >
                <span className="text-label-md">{reply}</span>
              </button>
            ))}
          </div>
          
          <div style={styles.inputWrapper}>
            <input 
              type="text" 
              placeholder="Ask your sustainability coach..." 
              style={styles.input}
              value={inputValue}
              onChange={(e) => setInputValue(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && handleSend()}
            />
            <button style={styles.sendButton} onClick={handleSend}>
              <Send size={18} color="white" />
            </button>
          </div>
        </div>

      </div>
    </div>
  );
};

const styles = {
  page: {
    height: 'calc(100vh - 64px)', // Account for TopAppBar
    backgroundColor: 'var(--color-surface)',
  },
  container: {
    height: '100%',
    display: 'flex',
    flexDirection: 'column' as const,
    maxWidth: '800px',
  },
  chatArea: {
    flex: 1,
    overflowY: 'auto' as const,
    padding: '32px 0',
    display: 'flex',
    flexDirection: 'column' as const,
    gap: '24px',
  },
  messageRow: {
    display: 'flex',
    alignItems: 'flex-end',
    gap: '12px',
  },
  aiAvatar: {
    width: '32px',
    height: '32px',
    borderRadius: 'var(--radius-full)',
    backgroundColor: 'var(--color-surface-container)',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
  },
  bubble: {
    maxWidth: '70%',
    padding: '16px 20px',
  },
  aiBubble: {
    backgroundColor: 'var(--color-surface-container-lowest)',
    borderRadius: '24px 24px 24px 4px',
    boxShadow: 'var(--shadow-level-1)',
    border: '1px solid var(--color-surface-dim)',
  },
  userBubble: {
    backgroundColor: 'var(--color-primary)',
    borderRadius: '24px 24px 4px 24px',
    boxShadow: 'var(--shadow-level-1)',
  },
  inputSection: {
    padding: '24px 0',
    backgroundColor: 'var(--color-surface)',
    borderTop: '1px solid var(--color-surface-dim)',
  },
  quickReplies: {
    display: 'flex',
    gap: '12px',
    marginBottom: '16px',
    overflowX: 'auto' as const,
    paddingBottom: '8px',
  },
  chip: {
    padding: '8px 16px',
    backgroundColor: 'var(--color-secondary-container)',
    color: 'var(--color-on-secondary-container)',
    border: 'none',
    borderRadius: 'var(--radius-full)',
    whiteSpace: 'nowrap' as const,
  },
  inputWrapper: {
    display: 'flex',
    gap: '16px',
  },
  input: {
    flex: 1,
    padding: '16px 24px',
    backgroundColor: 'var(--color-surface-container-lowest)',
    border: '1px solid var(--color-outline-variant)',
    borderRadius: 'var(--radius-full)',
    fontFamily: 'var(--font-family-body)',
    fontSize: '16px',
    outline: 'none',
    boxShadow: 'var(--shadow-level-1)',
  },
  sendButton: {
    width: '56px',
    height: '56px',
    borderRadius: 'var(--radius-full)',
    backgroundColor: 'var(--color-primary)',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
    boxShadow: 'var(--shadow-level-1)',
  }
};

export default AICoaching;
