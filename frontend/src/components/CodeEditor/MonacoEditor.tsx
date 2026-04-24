// frontend/src/components/CodeEditor/MonacoEditor.tsx

import React, { useRef, useEffect, useState, useCallback } from 'react';
import Editor from '@monaco-editor/react';
import { Button, ButtonGroup, Row, Col, Card, Alert, Spinner, Badge } from 'react-bootstrap';
import { FaPlay, FaSave, FaUndo, FaCopy, FaDownload, FaExpand, FaCompress, FaCode, FaKeyboard, FaInfoCircle } from 'react-icons/fa';
import { showToast } from '../Common/Toast';

interface MonacoEditorProps {
  code: string;
  onChange: (code: string) => void;
  language?: string;
  readOnly?: boolean;
  height?: string | number;
  theme?: 'vs-dark' | 'light' | 'hc-black';
  onSubmit?: (code: string) => void;
  onSave?: (code: string) => void;
  showToolbar?: boolean;
  problemId?: number;
  isSubmitting?: boolean;
}

// Mã mặc định cho Python (có thể giữ nguyên hoặc dịch comment bên trong)
const DEFAULT_CODE = `# Chào mừng đến với Online Judge Python
# Viết lời giải của bạn tại đây

def solve():
    # Mã của bạn ở đây
    pass

if __name__ == "__main__":
    solve();
`;

// Ánh xạ ngôn ngữ cho Monaco
const LANGUAGE_MAPPING: Record<string, string> = {
  python: 'python',
  javascript: 'javascript',
  typescript: 'typescript',
  java: 'java',
  cpp: 'cpp',
  c: 'c',
  go: 'go',
  rust: 'rust',
};

// Tên hiển thị ngôn ngữ (đã dịch)
const LANGUAGE_DISPLAY: Record<string, string> = {
  python: 'Python 3',
  javascript: 'JavaScript',
  typescript: 'TypeScript',
  java: 'Java',
  cpp: 'C++',
  c: 'C',
  go: 'Go',
  rust: 'Rust',
};

export const MonacoEditor: React.FC<MonacoEditorProps> = ({
  code: initialCode,
  onChange,
  language = 'python',
  readOnly = false,
  height = '500px',
  theme = 'vs-dark',
  onSubmit,
  onSave,
  showToolbar = true,
  problemId,
  isSubmitting = false,
}) => {
  const [code, setCode] = useState(initialCode || DEFAULT_CODE);
  const [isFullscreen, setIsFullscreen] = useState(false);
  const [showShortcuts, setShowShortcuts] = useState(false);
  const [copySuccess, setCopySuccess] = useState(false);
  const [lineCount, setLineCount] = useState(0);
  const [charCount, setCharCount] = useState(0);
  const [isHovering, setIsHovering] = useState(false);
  const editorRef = useRef<any>(null);
  const containerRef = useRef<HTMLDivElement>(null);

  // Cập nhật số dòng và ký tự
  const updateStats = useCallback((value: string) => {
    const lines = value.split('\n').length;
    const chars = value.length;
    setLineCount(lines);
    setCharCount(chars);
  }, []);

  // Xử lý khi editor được gắn kết
  const handleEditorDidMount = (editor: any, monaco: any) => {
    editorRef.current = editor;
    
    // Cấu hình editor
    editor.updateOptions({
      fontSize: 14,
      fontFamily: 'Consolas, "Courier New", monospace',
      lineNumbers: 'on',
      minimap: { enabled: false },
      scrollBeyondLastLine: false,
      automaticLayout: true,
      tabSize: 4,
      insertSpaces: true,
      wordWrap: 'on',
      renderWhitespace: 'selection',
      formatOnPaste: true,
      formatOnType: true,
      quickSuggestions: true,
      suggestOnTriggerCharacters: true,
      parameterHints: true,
      cursorBlinking: 'smooth',
      cursorSmoothCaretAnimation: 'on',
      smoothScrolling: true,
    });

    // Thêm phím tắt
    editor.addCommand(monaco.KeyMod.CtrlCmd | monaco.KeyCode.KeyS, () => {
      if (onSave) onSave(code);
      else handleSave();
    });

    editor.addCommand(monaco.KeyMod.CtrlCmd | monaco.KeyCode.Enter, () => {
      if (onSubmit && !isSubmitting) onSubmit(code);
      else if (!isSubmitting) handleSubmit();
    });

    editor.addCommand(monaco.KeyMod.CtrlCmd | monaco.KeyCode.KeyZ, () => {
      editor.trigger('undo', 'undo', null);
    });

    editor.addCommand(monaco.KeyMod.CtrlCmd | monaco.KeyCode.KeyY, () => {
      editor.trigger('redo', 'redo', null);
    });

    editor.addCommand(monaco.KeyMod.CtrlCmd | monaco.KeyCode.KeyF, () => {
      editor.trigger('find', 'actions.find', null);
    });

    editor.addCommand(monaco.KeyMod.CtrlCmd | monaco.KeyCode.KeyH, () => {
      editor.trigger('replace', 'actions.replace', null);
    });

    // Cập nhật thống kê khi nội dung thay đổi
    editor.onDidChangeModelContent(() => {
      const value = editor.getValue();
      updateStats(value);
    });

    // Thống kê ban đầu
    updateStats(code);
  };

  // Xử lý thay đổi mã
  const handleCodeChange = (value: string | undefined) => {
    const newCode = value || '';
    setCode(newCode);
    onChange(newCode);
    updateStats(newCode);
  };

  // Xử lý nộp bài
  const handleSubmit = () => {
    if (onSubmit && !isSubmitting) {
      onSubmit(code);
    }
  };

  // Xử lý lưu mã
  const handleSave = () => {
    if (onSave) {
      onSave(code);
    }
    // Lưu vào localStorage
    if (problemId) {
      localStorage.setItem(`code_${problemId}`, code);
      showToast({ message: 'Đã lưu mã!', type: 'success' });
    }
  };

  // Xử lý đặt lại mã
  const handleReset = () => {
    if (window.confirm('Bạn có chắc chắn muốn đặt lại mã? Mọi thay đổi sẽ bị mất.')) {
      const resetCode = initialCode || DEFAULT_CODE;
      setCode(resetCode);
      onChange(resetCode);
      if (editorRef.current) {
        editorRef.current.setValue(resetCode);
      }
      updateStats(resetCode);
      showToast({ message: 'Đã đặt lại mã mặc định', type: 'info' });
    }
  };

  // Xử lý sao chép vào clipboard
  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(code);
      setCopySuccess(true);
      showToast({ message: 'Đã sao chép mã!', type: 'success' });
      setTimeout(() => setCopySuccess(false), 2000);
    } catch (err) {
      console.error('Sao chép thất bại:', err);
      showToast({ message: 'Sao chép mã thất bại', type: 'error' });
    }
  };

  // Xử lý tải mã xuống
  const handleDownload = () => {
    const extension = LANGUAGE_MAPPING[language] === 'python' ? '.py' : '.txt';
    const blob = new Blob([code], { type: 'text/plain' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `solution_${problemId || 'code'}${extension}`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
    showToast({ message: 'Đã tải mã xuống!', type: 'success' });
  };

  // Xử lý toàn màn hình
  const handleFullscreen = () => {
    if (!containerRef.current) return;
    
    if (!isFullscreen) {
      if (containerRef.current.requestFullscreen) {
        containerRef.current.requestFullscreen();
      }
    } else {
      if (document.exitFullscreen) {
        document.exitFullscreen();
      }
    }
    setIsFullscreen(!isFullscreen);
  };

  // Lắng nghe sự kiện thay đổi toàn màn hình
  useEffect(() => {
    const handleFullscreenChange = () => {
      setIsFullscreen(!!document.fullscreenElement);
    };
    
    document.addEventListener('fullscreenchange', handleFullscreenChange);
    return () => document.removeEventListener('fullscreenchange', handleFullscreenChange);
  }, []);

  // Tải mã đã lưu từ localStorage
  useEffect(() => {
    if (problemId && !initialCode) {
      const savedCode = localStorage.getItem(`code_${problemId}`);
      if (savedCode) {
        setCode(savedCode);
        onChange(savedCode);
        updateStats(savedCode);
      }
    }
  }, [problemId, initialCode]);

  // Lấy ngôn ngữ cho Monaco
  const editorLanguage = LANGUAGE_MAPPING[language] || 'python';
  const languageDisplay = LANGUAGE_DISPLAY[language] || language.toUpperCase();

  return (
    <Card className="code-editor-card shadow-lg border-0" style={{ overflow: 'hidden' }}>
      {showToolbar && (
        <Card.Header className="editor-header py-2" style={{ background: 'linear-gradient(135deg, #1a1a2e 0%, #16213e 100%)' }}>
          <Row className="align-items-center">
            <Col xs="auto">
              <div className="d-flex align-items-center">
                <div className="editor-icon me-2">
                  <FaCode />
                </div>
                <div>
                  <strong className="text-white">Trình soạn thảo mã</strong>
                  <Badge bg="info" className="ms-2" style={{ fontSize: '10px' }}>
                    {languageDisplay}
                  </Badge>
                </div>
              </div>
            </Col>
            <Col>
              <ButtonGroup size="sm" className="float-end">
                <Button
                  variant="outline-light"
                  onClick={handleReset}
                  title="Đặt lại mã"
                  disabled={isSubmitting}
                  className="toolbar-btn"
                >
                  <FaUndo />
                </Button>
                <Button
                  variant="outline-light"
                  onClick={handleCopy}
                  title="Sao chép mã"
                  disabled={isSubmitting}
                  className="toolbar-btn"
                >
                  <FaCopy />
                </Button>
                <Button
                  variant="outline-light"
                  onClick={handleDownload}
                  title="Tải mã xuống"
                  disabled={isSubmitting}
                  className="toolbar-btn"
                >
                  <FaDownload />
                </Button>
                <Button
                  variant="outline-light"
                  onClick={handleSave}
                  title="Lưu mã (Ctrl+S)"
                  disabled={isSubmitting}
                  className="toolbar-btn"
                >
                  <FaSave />
                </Button>
                <Button
                  variant="outline-light"
                  onClick={handleFullscreen}
                  title="Toàn màn hình"
                  disabled={isSubmitting}
                  className="toolbar-btn"
                >
                  {isFullscreen ? <FaCompress /> : <FaExpand />}
                </Button>
                <Button
                  variant="success"
                  onClick={handleSubmit}
                  disabled={isSubmitting}
                  title="Nộp bài (Ctrl+Enter)"
                  className="submit-btn"
                >
                  {isSubmitting ? (
                    <>
                      <Spinner as="span" animation="border" size="sm" className="me-1" />
                      Đang nộp...
                    </>
                  ) : (
                    <>
                      <FaPlay className="me-1" />
                      Chạy & Nộp
                    </>
                  )}
                </Button>
              </ButtonGroup>
            </Col>
          </Row>
        </Card.Header>
      )}
      
      <div 
        ref={containerRef} 
        className="editor-container"
        style={{ height: isFullscreen ? '100vh' : height }}
        onMouseEnter={() => setIsHovering(true)}
        onMouseLeave={() => setIsHovering(false)}
      >
        <Editor
          height="100%"
          language={editorLanguage}
          value={code}
          onChange={handleCodeChange}
          theme={theme}
          onMount={handleEditorDidMount}
          options={{
            readOnly: readOnly || isSubmitting,
            fontSize: 14,
            fontFamily: 'Consolas, "Courier New", monospace',
            lineNumbers: 'on',
            minimap: { enabled: false },
            scrollBeyondLastLine: false,
            automaticLayout: true,
            wordWrap: 'on',
            cursorBlinking: 'smooth',
            cursorSmoothCaretAnimation: 'on',
            smoothScrolling: true,
          }}
        />
      </div>
      
      {copySuccess && (
        <div className="position-fixed bottom-0 end-0 m-3" style={{ zIndex: 9999 }}>
          <Alert variant="success" onClose={() => setCopySuccess(false)} dismissible className="shadow-lg">
            <i className="bi bi-check-circle me-2"></i>
            Đã sao chép mã vào clipboard!
          </Alert>
        </div>
      )}
      
      <Card.Footer className="editor-footer bg-light text-muted small">
        <Row className="align-items-center">
          <Col>
            <div className="stats-container">
              <span className="stat-item">
                <i className="bi bi-file-text me-1"></i>
                {lineCount} dòng
              </span>
              <span className="stat-item ms-3">
                <i className="bi bi-text-paragraph me-1"></i>
                {charCount} ký tự
              </span>
            </div>
          </Col>
          <Col className="text-end">
            <Button
              variant="link"
              size="sm"
              className="shortcuts-toggle p-0"
              onClick={() => setShowShortcuts(!showShortcuts)}
            >
              <FaKeyboard className="me-1" />
              {showShortcuts ? 'Ẩn phím tắt' : 'Phím tắt'}
            </Button>
          </Col>
        </Row>
        {showShortcuts && (
          <Row className="mt-3 shortcuts-panel">
            <Col>
              <div className="shortcuts-grid">
                <div className="shortcut-item">
                  <kbd className="shortcut-key">Ctrl+S</kbd>
                  <span className="shortcut-desc">Lưu mã</span>
                </div>
                <div className="shortcut-item">
                  <kbd className="shortcut-key">Ctrl+Enter</kbd>
                  <span className="shortcut-desc">Nộp bài</span>
                </div>
                <div className="shortcut-item">
                  <kbd className="shortcut-key">Ctrl+Z</kbd>
                  <span className="shortcut-desc">Hoàn tác</span>
                </div>
                <div className="shortcut-item">
                  <kbd className="shortcut-key">Ctrl+Y</kbd>
                  <span className="shortcut-desc">Làm lại</span>
                </div>
                <div className="shortcut-item">
                  <kbd className="shortcut-key">Ctrl+F</kbd>
                  <span className="shortcut-desc">Tìm kiếm</span>
                </div>
                <div className="shortcut-item">
                  <kbd className="shortcut-key">Ctrl+H</kbd>
                  <span className="shortcut-desc">Thay thế</span>
                </div>
              </div>
            </Col>
          </Row>
        )}
      </Card.Footer>

      <style>{`
        .code-editor-card {
          border-radius: 12px;
          transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
          overflow: hidden;
        }
        
        .code-editor-card:hover {
          transform: translateY(-2px);
          box-shadow: 0 12px 24px rgba(0, 0, 0, 0.15) !important;
        }
        
        .editor-header {
          background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
          border-bottom: 1px solid rgba(255, 255, 255, 0.1);
        }
        
        [data-bs-theme="light"] .editor-header {
          background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        }
        
        .editor-icon {
          width: 32px;
          height: 32px;
          background: rgba(255, 255, 255, 0.1);
          border-radius: 8px;
          display: flex;
          align-items: center;
          justify-content: center;
          color: white;
          transition: all 0.3s ease;
        }
        
        .editor-icon:hover {
          transform: rotate(5deg) scale(1.05);
          background: rgba(255, 255, 255, 0.2);
        }
        
        .toolbar-btn {
          transition: all 0.2s ease;
          border-radius: 6px;
          margin: 0 2px;
        }
        
        .toolbar-btn:hover {
          transform: translateY(-2px);
          background-color: rgba(255, 255, 255, 0.2) !important;
        }
        
        .submit-btn {
          background: linear-gradient(135deg, #10b981 0%, #059669 100%);
          border: none;
          transition: all 0.2s ease;
          border-radius: 6px;
          margin-left: 8px;
        }
        
        .submit-btn:hover {
          transform: translateY(-2px);
          box-shadow: 0 4px 12px rgba(16, 185, 129, 0.4);
        }
        
        .submit-btn:active {
          transform: translateY(0);
        }
        
        .editor-container {
          transition: all 0.3s ease;
          background: #1e1e1e;
        }
        
        .editor-footer {
          background: linear-gradient(135deg, #f8f9fa 0%, #e9ecef 100%);
          border-top: 1px solid rgba(0, 0, 0, 0.05);
          transition: all 0.2s ease;
        }
        
        [data-bs-theme="dark"] .editor-footer {
          background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
          color: #adb5bd !important;
        }
        
        .stats-container {
          display: flex;
          gap: 16px;
        }
        
        .stat-item {
          font-size: 0.75rem;
          padding: 2px 8px;
          background: rgba(0, 0, 0, 0.05);
          border-radius: 12px;
          transition: all 0.2s ease;
        }
        
        .stat-item:hover {
          background: rgba(0, 0, 0, 0.1);
          transform: translateY(-1px);
        }
        
        [data-bs-theme="dark"] .stat-item {
          background: rgba(255, 255, 255, 0.05);
        }
        
        .shortcuts-toggle {
          font-size: 0.75rem;
          text-decoration: none;
          transition: all 0.2s ease;
        }
        
        .shortcuts-toggle:hover {
          transform: translateX(2px);
        }
        
        .shortcuts-panel {
          animation: slideDown 0.3s ease;
        }
        
        @keyframes slideDown {
          from {
            opacity: 0;
            transform: translateY(-10px);
          }
          to {
            opacity: 1;
            transform: translateY(0);
          }
        }
        
        .shortcuts-grid {
          display: grid;
          grid-template-columns: repeat(auto-fit, minmax(140px, 1fr));
          gap: 12px;
          padding: 8px 0;
        }
        
        .shortcut-item {
          display: flex;
          align-items: center;
          gap: 12px;
          padding: 6px 12px;
          background: rgba(0, 0, 0, 0.03);
          border-radius: 8px;
          transition: all 0.2s ease;
        }
        
        .shortcut-item:hover {
          background: rgba(102, 126, 234, 0.1);
          transform: translateX(4px);
        }
        
        [data-bs-theme="dark"] .shortcut-item {
          background: rgba(255, 255, 255, 0.03);
        }
        
        .shortcut-key {
          background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
          color: white;
          padding: 3px 8px;
          border-radius: 6px;
          font-family: monospace;
          font-size: 0.7rem;
          font-weight: 600;
          min-width: 80px;
          text-align: center;
          box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
        }
        
        .shortcut-desc {
          font-size: 0.75rem;
          color: #6c757d;
        }
        
        [data-bs-theme="dark"] .shortcut-desc {
          color: #adb5bd;
        }
        
        /* Fullscreen styles */
        .editor-container:fullscreen {
          background: #1e1e1e;
          border-radius: 0;
        }
        
        .editor-container:fullscreen .monaco-editor {
          border-radius: 0;
        }
        
        /* Responsive */
        @media (max-width: 768px) {
          .shortcuts-grid {
            grid-template-columns: 1fr;
          }
          
          .toolbar-btn {
            padding: 0.25rem 0.5rem;
          }
          
          .stats-container {
            gap: 8px;
          }
        }
        
        /* Loading animation */
        @keyframes shimmer {
          0% {
            background-position: -1000px 0;
          }
          100% {
            background-position: 1000px 0;
          }
        }
        
        /* Print styles */
        @media print {
          .editor-header,
          .editor-footer {
            display: none;
          }
          
          .code-editor-card {
            box-shadow: none;
            border: 1px solid #ddd;
          }
        }
      `}</style>
    </Card>
  );
};

export default MonacoEditor;