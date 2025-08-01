import React, { useState, useEffect, useRef } from 'react';
import './App.css';
import axios from 'axios';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

function App() {
  const [isListening, setIsListening] = useState(false);
  const [isMinimized, setIsMinimized] = useState(false);
  const [currentQuestion, setCurrentQuestion] = useState('');
  const [currentAnswer, setCurrentAnswer] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [sessionId, setSessionId] = useState('');
  const [position, setPosition] = useState({ x: 50, y: 50 });
  const [size, setSize] = useState({ width: 400, height: 500 });
  const [isDragging, setIsDragging] = useState(false);
  const [isResizing, setIsResizing] = useState(false);
  const [dragOffset, setDragOffset] = useState({ x: 0, y: 0 });

  const recognitionRef = useRef(null);
  const windowRef = useRef(null);

  // Initialize session on app start
  useEffect(() => {
    initializeSession();
    setupSpeechRecognition();
    
    // Cleanup on unmount
    return () => {
      if (recognitionRef.current) {
        recognitionRef.current.stop();
      }
    };
  }, []);

  const initializeSession = async () => {
    try {
      const response = await axios.post(`${API}/session`, {
        session_name: "Interview Session " + new Date().toLocaleTimeString()
      });
      setSessionId(response.data.session_id);
    } catch (error) {
      console.error('Failed to create session:', error);
      setSessionId('fallback-session-' + Date.now());
    }
  };

  const setupSpeechRecognition = () => {
    if (!('webkitSpeechRecognition' in window) && !('SpeechRecognition' in window)) {
      alert('Speech recognition not supported in this browser. Please use Chrome or Edge.');
      return;
    }

    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    const recognition = new SpeechRecognition();
    
    recognition.continuous = true;
    recognition.interimResults = false;
    recognition.lang = 'en-US';
    recognition.maxAlternatives = 1;

    recognition.onresult = (event) => {
      const lastResult = event.results[event.results.length - 1];
      if (lastResult.isFinal) {
        const transcript = lastResult[0].transcript.trim();
        if (transcript && transcript.includes('?')) {
          setCurrentQuestion(transcript);
          processQuestion(transcript);
        }
      }
    };

    recognition.onerror = (event) => {
      console.error('Speech recognition error:', event.error);
      if (event.error === 'not-allowed') {
        alert('Please allow microphone access to use this feature.');
      }
    };

    recognition.onend = () => {
      if (isListening) {
        recognition.start(); // Restart for continuous listening
      }
    };

    recognitionRef.current = recognition;
  };

  const toggleListening = () => {
    if (!recognitionRef.current) return;

    if (isListening) {
      recognitionRef.current.stop();
      setIsListening(false);
    } else {
      recognitionRef.current.start();
      setIsListening(true);
    }
  };

  const processQuestion = async (question) => {
    if (!sessionId) return;

    setIsLoading(true);
    setCurrentAnswer('');

    try {
      const response = await axios.post(`${API}/question`, {
        session_id: sessionId,
        question: question
      });
      
      setCurrentAnswer(response.data.answer);
    } catch (error) {
      console.error('Error processing question:', error);
      setCurrentAnswer("I'm having trouble processing that question. Please try again.");
    } finally {
      setIsLoading(false);
    }
  };

  // Drag functionality
  const handleMouseDown = (e) => {
    if (e.target.closest('.resize-handle') || e.target.closest('.control-button')) return;
    
    setIsDragging(true);
    const rect = windowRef.current.getBoundingClientRect();
    setDragOffset({
      x: e.clientX - rect.left,
      y: e.clientY - rect.top
    });
  };

  const handleMouseMove = (e) => {
    if (isDragging) {
      setPosition({
        x: e.clientX - dragOffset.x,
        y: e.clientY - dragOffset.y
      });
    }
    if (isResizing) {
      const newWidth = Math.max(300, Math.min(600, e.clientX - position.x));
      const newHeight = Math.max(200, Math.min(800, e.clientY - position.y));
      setSize({ width: newWidth, height: newHeight });
    }
  };

  const handleMouseUp = () => {
    setIsDragging(false);
    setIsResizing(false);
  };

  const handleResizeStart = (e) => {
    e.stopPropagation();
    setIsResizing(true);
  };

  useEffect(() => {
    if (isDragging || isResizing) {
      document.addEventListener('mousemove', handleMouseMove);
      document.addEventListener('mouseup', handleMouseUp);
      return () => {
        document.removeEventListener('mousemove', handleMouseMove);
        document.removeEventListener('mouseup', handleMouseUp);
      };
    }
  }, [isDragging, isResizing, dragOffset, position]);

  // Responsive size for mobile
  const isMobile = window.innerWidth <= 768;
  const windowStyle = {
    position: 'fixed',
    left: isMobile ? '2.5%' : `${position.x}px`,
    top: isMobile ? '2.5%' : `${position.y}px`,
    width: isMobile ? '95%' : `${size.width}px`,
    height: isMobile ? '95%' : `${size.height}px`,
    zIndex: 9999,
    borderRadius: '16px',
    overflow: 'hidden',
    boxShadow: '0 25px 50px -12px rgba(0, 0, 0, 0.6)',
    backdropFilter: 'blur(10px)',
    border: '1px solid rgba(255, 255, 255, 0.1)',
    cursor: isDragging ? 'grabbing' : 'grab'
  };

  const minimizedStyle = {
    position: 'fixed',
    right: '20px',
    bottom: '20px',
    width: '60px',
    height: '60px',
    zIndex: 9999,
    borderRadius: '50%',
    boxShadow: '0 10px 25px rgba(0, 0, 0, 0.3)',
    cursor: 'pointer'
  };

  if (isMinimized) {
    return (
      <div 
        style={minimizedStyle}
        className={`floating-mic ${isListening ? 'listening' : ''}`}
        onClick={() => setIsMinimized(false)}
      >
        <div className="mic-icon">
          🎤
        </div>
      </div>
    );
  }

  return (
    <div 
      ref={windowRef}
      style={windowStyle}
      className="floating-window"
      onMouseDown={handleMouseDown}
    >
      {/* Header */}
      <div className="window-header">
        <div className="header-content">
          <div className="header-left">
            <div className="app-icon">🎯</div>
            <h3 className="app-title">IAM Interview Assistant</h3>
          </div>
          <div className="header-controls">
            <button 
              className={`control-button mic-button ${isListening ? 'listening' : ''}`}
              onClick={toggleListening}
              title={isListening ? 'Stop Listening' : 'Start Listening'}
            >
              🎤
            </button>
            <button 
              className="control-button minimize-button"
              onClick={() => setIsMinimized(true)}
              title="Minimize"
            >
              ➖
            </button>
          </div>
        </div>
      </div>

      {/* Content */}
      <div className="window-content">
        <div className="status-section">
          <div className={`status-indicator ${isListening ? 'active' : ''}`}>
            <div className="status-dot"></div>
            <span className="status-text">
              {isListening ? 'Listening for questions...' : 'Click mic to start listening'}
            </span>
          </div>
        </div>

        {currentQuestion && (
          <div className="question-section">
            <div className="section-header">
              <span className="section-icon">❓</span>
              <span className="section-title">Question Detected</span>
            </div>
            <div className="question-text">{currentQuestion}</div>
          </div>
        )}

        <div className="answer-section">
          <div className="section-header">
            <span className="section-icon">👔</span>
            <span className="section-title">Sandeep's Response</span>
          </div>
          <div className="answer-content">
            {isLoading ? (
              <div className="loading-container">
                <div className="loading-spinner"></div>
                <span>Generating expert response...</span>
              </div>
            ) : currentAnswer ? (
              <div className="answer-text" dangerouslySetInnerHTML={{
                __html: currentAnswer.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
              }} />
            ) : (
              <div className="placeholder-text">
                Your AI interview wingman is ready! Ask any IAM question and get expert responses instantly.
              </div>
            )}
          </div>
        </div>

        <div className="footer-info">
          <div className="persona-info">
            <strong>Sandeep Joshi</strong> • 8+ years IAM Expert
          </div>
        </div>
      </div>

      {/* Resize handle for desktop */}
      {!isMobile && (
        <div 
          className="resize-handle"
          onMouseDown={handleResizeStart}
        >
          ↘️
        </div>
      )}
    </div>
  );
}

export default App;