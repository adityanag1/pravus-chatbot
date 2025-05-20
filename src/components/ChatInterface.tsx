import React, { useState, useRef, useEffect } from 'react';
import { 
  Box, 
  TextField, 
  Button, 
  Typography, 
  AppBar, 
  Toolbar,
  IconButton,
  LinearProgress,
  Snackbar,
  Alert,
  styled,
  CircularProgress,
  PaletteMode,
  Drawer,
  Divider,
  useMediaQuery,
  useTheme,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  Rating,
  ButtonGroup
} from '@mui/material';
import { 
  Send as SendIcon, 
  AttachFile as AttachFileIcon, 
  Clear as ClearIcon, 
  Menu as MenuIcon,
  Brightness4 as DarkModeIcon,
  Brightness7 as LightModeIcon,
  Delete as DeleteIcon,
  Refresh as RefreshIcon,
  Star as StarIcon
} from '@mui/icons-material';
// @ts-ignore
import ReactMarkdown from 'react-markdown';
import * as apiService from '../services/api';
import './MarkdownStyles.css';

// Styled components
const MessageContainer = styled(Box)(({ theme }) => ({
  display: 'flex',
  flexDirection: 'column',
  padding: theme.spacing(2),
  marginBottom: theme.spacing(2),
  width: '100%',
  maxWidth: '850px',
  margin: '0 auto',
}));

// Styled component for markdown content
const MarkdownContent = styled(Box)(({ theme }) => ({
  '& p': {
    marginTop: theme.spacing(1),
    marginBottom: theme.spacing(1),
  },
  '& ul, & ol': {
    marginTop: theme.spacing(0.5),
    marginBottom: theme.spacing(0.5),
    paddingLeft: theme.spacing(3),
  },
  '& li': {
    marginTop: theme.spacing(0.5),
    marginBottom: theme.spacing(0.5),
  },
  '& h2, & h3, & h4': {
    marginTop: theme.spacing(2),
    marginBottom: theme.spacing(1),
    fontWeight: 600,
  },
  '& code': {
    backgroundColor: theme.palette.mode === 'dark' ? 'rgba(255, 255, 255, 0.1)' : 'rgba(0, 0, 0, 0.05)',
    padding: '2px 4px',
    borderRadius: 4,
    fontFamily: 'monospace',
  },
  '& strong': {
    fontWeight: 600,
    color: theme.palette.mode === 'dark' ? theme.palette.primary.light : theme.palette.primary.main,
  },
  '& a': {
    color: theme.palette.primary.main,
    textDecoration: 'underline',
  },
  '& img': {
    maxWidth: '100%',
    borderRadius: theme.shape.borderRadius,
  },
}));

const UserMessage = styled(MessageContainer)(({ theme }) => ({
  backgroundColor: theme.palette.mode === 'dark' ? '#444654' : '#f7f7f8',
  color: theme.palette.text.primary,
  borderTop: `1px solid ${theme.palette.mode === 'dark' ? '#444654' : '#e5e5e5'}`,
  borderBottom: `1px solid ${theme.palette.mode === 'dark' ? '#444654' : '#e5e5e5'}`,
}));

const BotMessage = styled(MessageContainer)(({ theme }) => ({
  backgroundColor: theme.palette.mode === 'dark' ? '#343541' : '#ffffff',
  color: theme.palette.text.primary,
  borderTop: `1px solid ${theme.palette.mode === 'dark' ? '#343541' : '#e5e5e5'}`,
  borderBottom: `1px solid ${theme.palette.mode === 'dark' ? '#343541' : '#e5e5e5'}`,
}));

const TypingIndicator = styled(Box)(({ theme }) => ({
  display: 'flex',
  alignItems: 'center',
  padding: theme.spacing(2),
  borderRadius: theme.shape.borderRadius,
  backgroundColor: theme.palette.mode === 'dark' ? '#343541' : '#ffffff',
  color: theme.palette.text.primary,
  width: '100%',
  maxWidth: '850px',
  margin: '0 auto',
}));

const MessageContent = styled(Box)({
  display: 'flex',
  alignItems: 'flex-start',
  maxWidth: '650px',
  margin: '0 auto',
  width: '100%',
  padding: '0',
});

const Avatar = styled(Box)(({ theme }) => ({
  width: 36,
  height: 36,
  minWidth: 36,
  minHeight: 36,
  borderRadius: '8px',
  marginRight: theme.spacing(2),
  backgroundColor: theme.palette.primary.main,
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'center',
  color: 'white',
  fontWeight: 'bold',
  flexShrink: 0,
  marginTop: '0',
  boxShadow: theme.palette.mode === 'dark' ? 'none' : '0 2px 4px rgba(0,0,0,0.1)',
}));

// Formatted message component with proper typing
interface FormattedMessageProps {
  text: string;
}

const FormattedMessage: React.FC<FormattedMessageProps> = ({ text }) => {
  const theme = useTheme();
  const darkModeClass = theme.palette.mode === 'dark' ? 'dark-mode' : '';
  
  return (
    <MarkdownContent 
      className={`markdown-content ${darkModeClass}`}
      sx={{ 
        width: '100%',
        pt: '2px', // Add top padding to align with avatar
      }}
    >
      <ReactMarkdown>{text}</ReactMarkdown>
    </MarkdownContent>
  );
};

const drawerWidth = 280;

interface ChatInterfaceProps {
  toggleColorMode: () => void;
  mode: PaletteMode;
}

// Message interface with feedback
interface Message {
  id: number;
  text: string;
  sender: 'user' | 'bot';
  showFeedback?: boolean;
  feedbackGiven?: boolean;
}

// Session storage keys
const SESSION_KEYS = {
  MESSAGES: 'pravus_messages',
  FILES: 'pravus_files',
  THEME: 'pravus_theme',
  SESSION_ID: 'pravus_session_id'
};

// Generate a unique session ID
const generateSessionId = () => {
  return `session_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
};

// Feedback Dialog Props
interface FeedbackDialogProps {
  open: boolean;
  onClose: () => void;
  onSubmit: (rating: number) => void;
}

// Rating Dialog Component
const FeedbackDialog: React.FC<FeedbackDialogProps> = ({ open, onClose, onSubmit }) => {
  const [rating, setRating] = useState<number | null>(null);

  const handleSubmit = () => {
    if (rating) {
      onSubmit(rating);
      onClose();
    }
  };

  return (
    <Dialog open={open} onClose={onClose}>
      <DialogTitle>Rate the Response</DialogTitle>
      <DialogContent>
        <Box sx={{ display: 'flex', flexDirection: 'column', alignItems: 'center', py: 2 }}>
          <Typography component="legend">How helpful was this response?</Typography>
          <Rating
            value={rating}
            onChange={(event, newValue) => {
              setRating(newValue);
            }}
            size="large"
            sx={{ mt: 2 }}
          />
        </Box>
      </DialogContent>
      <DialogActions>
        <Button onClick={onClose}>Cancel</Button>
        <Button onClick={handleSubmit} disabled={!rating} variant="contained">
          Submit
        </Button>
      </DialogActions>
    </Dialog>
  );
};

// Ticket Dialog Props
interface TicketDialogProps {
  open: boolean;
  onClose: () => void;
  onSubmit: (description: string) => void;
}

// Ticket Dialog Component
const TicketDialog: React.FC<TicketDialogProps> = ({ open, onClose, onSubmit }) => {
  const [description, setDescription] = useState('');

  const handleSubmit = () => {
    if (description.trim()) {
      onSubmit(description);
      onClose();
    }
  };

  return (
    <Dialog open={open} onClose={onClose}>
      <DialogTitle>Create Support Ticket</DialogTitle>
      <DialogContent>
        <Typography sx={{ mb: 2 }}>
          Please describe what you were looking for and why the response wasn't helpful.
        </Typography>
        <TextField
          autoFocus
          multiline
          rows={4}
          fullWidth
          value={description}
          onChange={(e) => setDescription(e.target.value)}
          placeholder="Describe your issue..."
        />
      </DialogContent>
      <DialogActions>
        <Button onClick={onClose}>Cancel</Button>
        <Button onClick={handleSubmit} disabled={!description.trim()} variant="contained">
          Submit Ticket
        </Button>
      </DialogActions>
    </Dialog>
  );
};

// Main component
const ChatInterface: React.FC<ChatInterfaceProps> = ({ toggleColorMode, mode }) => {
  // Initialize state with session data if available
  const [messages, setMessages] = useState<Message[]>(() => {
    const savedMessages = localStorage.getItem(SESSION_KEYS.MESSAGES);
    return savedMessages ? JSON.parse(savedMessages) : [{ 
      id: 1, 
      text: 'Hello! I am Pravus, your electronic manuals assistant. Please upload a manual using the "Upload Manual" button to get started. I can answer questions about your electronic devices based on the manuals you provide.', 
      sender: 'bot' 
    }];
  });

  const [inputValue, setInputValue] = useState('');
  const [isUploading, setIsUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [uploadSnackbarOpen, setUploadSnackbarOpen] = useState(false);
  const [uploadStatus, setUploadStatus] = useState<{ message: string, severity: 'success' | 'error' | 'info' }>({ 
    message: '', 
    severity: 'info' 
  });
  const [isProcessing, setIsProcessing] = useState(false);
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [uploadedFiles, setUploadedFiles] = useState<apiService.FileData[]>(() => {
    const savedFiles = localStorage.getItem(SESSION_KEYS.FILES);
    return savedFiles ? JSON.parse(savedFiles) : [];
  });
  
  const [sessionId] = useState(() => {
    const savedSessionId = localStorage.getItem(SESSION_KEYS.SESSION_ID);
    if (savedSessionId) return savedSessionId;
    const newSessionId = generateSessionId();
    localStorage.setItem(SESSION_KEYS.SESSION_ID, newSessionId);
    return newSessionId;
  });

  const fileInputRef = useRef<HTMLInputElement>(null);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const theme = useTheme();
  const isMobile = useMediaQuery(theme.breakpoints.down('sm'));

  const [ratingDialogOpen, setRatingDialogOpen] = useState(false);
  const [ticketDialogOpen, setTicketDialogOpen] = useState(false);
  const [currentMessageId, setCurrentMessageId] = useState<number | null>(null);

  // Save messages to session storage whenever they change
  useEffect(() => {
    localStorage.setItem(SESSION_KEYS.MESSAGES, JSON.stringify(messages));
  }, [messages]);

  // Save files to session storage whenever they change
  useEffect(() => {
    localStorage.setItem(SESSION_KEYS.FILES, JSON.stringify(uploadedFiles));
  }, [uploadedFiles]);

  // Save theme preference
  useEffect(() => {
    localStorage.setItem(SESSION_KEYS.THEME, mode);
  }, [mode]);

  // Load files from backend and merge with session storage on component mount
  useEffect(() => {
    const loadFiles = async () => {
      try {
        const serverFiles = await apiService.getFiles();
        
        // Merge server files with local files, preferring server versions
        const mergedFiles = serverFiles.reduce((acc, serverFile) => {
          const existingFileIndex = acc.findIndex(f => f.file_id === serverFile.file_id);
          if (existingFileIndex >= 0) {
            acc[existingFileIndex] = serverFile;
          } else {
            acc.push(serverFile);
          }
          return acc;
        }, [...uploadedFiles]);

        setUploadedFiles(mergedFiles);
      } catch (error) {
        console.error('Failed to fetch files:', error);
        setUploadSnackbarOpen(true);
        setUploadStatus({
          message: 'Failed to load files from server',
          severity: 'error'
        });
      }
    };

    loadFiles();
  }, []);

  // Auto-scroll to bottom of messages
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  // Handle feedback response
  const handleFeedback = (messageId: number, helpful: boolean) => {
    setCurrentMessageId(messageId);
    if (helpful) {
      setRatingDialogOpen(true);
    } else {
      setTicketDialogOpen(true);
    }
    
    // Mark feedback as given
    setMessages(prev => prev.map(msg => 
      msg.id === messageId ? { ...msg, feedbackGiven: true } : msg
    ));
  };

  // Handle rating submission
  const handleRatingSubmit = (rating: number) => {
    console.log(`Rating submitted for message ${currentMessageId}: ${rating}`);
    // Here you would typically send this to your backend
    setUploadSnackbarOpen(true);
    setUploadStatus({
      message: 'Thank you for your feedback!',
      severity: 'success'
    });
  };

  // Handle ticket submission
  const handleTicketSubmit = (description: string) => {
    console.log(`Ticket submitted for message ${currentMessageId}: ${description}`);
    // Here you would typically send this to your backend
    setUploadSnackbarOpen(true);
    setUploadStatus({
      message: 'Ticket created successfully. Our team will look into it.',
      severity: 'success'
    });
  };

  // Modify the message sending logic to include feedback option
  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!inputValue.trim()) return;

    const newUserMessage: Message = {
      id: messages.length + 1,
      text: inputValue,
      sender: 'user',
    };

    setMessages([...messages, newUserMessage]);
    setInputValue('');
    setIsProcessing(true);

    try {
      const response = await apiService.sendMessage(inputValue);
      
      const newBotMessage: Message = {
        id: messages.length + 2,
        text: response.response,
        sender: 'bot',
        showFeedback: true,
        feedbackGiven: false
      };
      
      setMessages(prev => [...prev, newBotMessage]);
    } catch (error) {
      console.error('Error sending message:', error);
      
      const errorMessage: Message = {
        id: messages.length + 2,
        text: "Sorry, I'm having trouble connecting to the server. Please try again later.",
        sender: 'bot',
        showFeedback: true,
        feedbackGiven: false
      };
      
      setMessages(prev => [...prev, errorMessage]);
    } finally {
      setIsProcessing(false);
    }
  };

  // Handle file upload
  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const files = e.target.files;
    if (!files || files.length === 0) return;

    const file = files[0];
    setIsUploading(true);
    setUploadProgress(0);

    // Simulate progress for better UX
    const progressInterval = setInterval(() => {
      setUploadProgress(prev => {
        if (prev >= 90) {
          clearInterval(progressInterval);
          return 90;
        }
        return prev + 10;
      });
    }, 300);

    try {
      // Upload file to backend - metadata will be extracted automatically
      const response = await apiService.uploadFile(file);
      
      // Update UI with the uploaded file
      const newFile: apiService.FileData = {
        name: response.filename,
        brand: response.brand,
        model: response.model,
        timestamp: response.timestamp || Date.now(),
        file_id: response.file_id
      };
      
      // Check if file with same name exists
      const existingFileIndex = uploadedFiles.findIndex(f => f.name === newFile.name);
      
      if (existingFileIndex >= 0) {
        // Replace existing file
        const updatedFiles = [...uploadedFiles];
        updatedFiles[existingFileIndex] = newFile;
        setUploadedFiles(updatedFiles);
      } else {
        // Add new file
        setUploadedFiles(prev => [...prev, newFile]);
      }
      
      setUploadSnackbarOpen(true);
      setUploadStatus({
        message: response.message,
        severity: 'success'
      });
    } catch (error) {
      console.error('Error uploading file:', error);
      setUploadSnackbarOpen(true);
      setUploadStatus({
        message: 'Failed to upload file',
        severity: 'error'
      });
    } finally {
      clearInterval(progressInterval);
      setUploadProgress(100);
      setTimeout(() => {
        setIsUploading(false);
        setUploadProgress(0);
      }, 500);
      
      // Clear the file input
      if (fileInputRef.current) {
        fileInputRef.current.value = '';
      }
    }
  };

  // Clear the file input
  const handleClearFile = () => {
    if (fileInputRef.current) {
      fileInputRef.current.value = '';
    }
  };
  
  // Toggle drawer
  const toggleDrawer = () => {
    setDrawerOpen(!drawerOpen);
  };
  
  // Format time
  const formatTime = (date: Date | number | string) => {
    // Handle string timestamps by converting to number
    if (typeof date === 'string') {
      // Try to parse ISO string or convert to number
      const parsed = Date.parse(date);
      if (!isNaN(parsed)) {
        date = parsed;
      } else {
        // Fallback to current time if parsing fails
        date = Date.now();
      }
    }
    
    const dateObj = typeof date === 'number' ? new Date(date) : date;
    return dateObj.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  };
  
  // Delete uploaded manual
  const handleDeleteFile = async (fileId?: string) => {
    if (!fileId) {
      console.error('No file ID provided');
      return;
    }
    
    try {
      const response = await apiService.deleteFile(fileId);
      
      if (response.success) {
        setUploadedFiles(prev => prev.filter(file => file.file_id !== fileId));
        
        setUploadSnackbarOpen(true);
        setUploadStatus({
          message: response.message,
          severity: 'info'
        });
      }
    } catch (error) {
      console.error('Error deleting file:', error);
      setUploadSnackbarOpen(true);
      setUploadStatus({
        message: 'Failed to delete file',
        severity: 'error'
      });
    }
  };

  // Reset chat function - now also clears session storage
  const handleResetChat = async () => {
    try {
      // Delete all files from server
      const deletePromises = uploadedFiles
        .filter(file => !!file.file_id)
        .map(file => apiService.deleteFile(file.file_id!));
      
      await Promise.all(deletePromises);
      
      // Clear all session data
      localStorage.removeItem(SESSION_KEYS.MESSAGES);
      localStorage.removeItem(SESSION_KEYS.FILES);
      
      // Reset state
      setMessages([{ 
        id: 1, 
        text: 'Hello! I am Pravus, your electronic manuals assistant. Please upload a manual using the "Upload Manual" button to get started. I can answer questions about your electronic devices based on the manuals you provide.', 
        sender: 'bot' 
      }]);
      setUploadedFiles([]);
      
      // Clear the file input if it has a value
      if (fileInputRef.current) {
        fileInputRef.current.value = '';
      }
      
      // Generate new session ID
      const newSessionId = generateSessionId();
      localStorage.setItem(SESSION_KEYS.SESSION_ID, newSessionId);
      
      setUploadSnackbarOpen(true);
      setUploadStatus({
        message: "Chat session has been reset",
        severity: 'info'
      });
    } catch (error) {
      console.error('Error resetting chat:', error);
      setUploadSnackbarOpen(true);
      setUploadStatus({
        message: 'Failed to reset session',
        severity: 'error'
      });
    }
  };

  return (
    <Box sx={{ display: 'flex', height: '100vh', overflow: 'hidden' }}>
      {/* Sidebar */}
      <Drawer
        variant={isMobile ? 'temporary' : 'persistent'}
        open={isMobile ? drawerOpen : true}
        onClose={toggleDrawer}
        sx={{
          width: drawerWidth,
          flexShrink: 0,
          '& .MuiDrawer-paper': {
            width: drawerWidth,
            boxSizing: 'border-box',
            backgroundColor: theme.palette.mode === 'dark' ? '#202123' : '#f7f7f8',
            border: 'none',
          },
        }}
      >
        <Box sx={{ 
          p: 2, 
          display: 'flex', 
          flexDirection: 'column', 
          height: '100%'
        }}>
          <Typography 
            variant="h6" 
            sx={{ 
              fontWeight: 'bold',
              pb: 2,
              borderBottom: `1px solid ${theme.palette.mode === 'dark' ? '#444654' : '#e5e5e5'}`
            }}
          >
            Pravus.AI
          </Typography>
          
          <Typography variant="caption" color="text.secondary" sx={{ mt: 1, mb: 2 }}>
            Session ID: {sessionId.split('_')[1]}
          </Typography>
          
          <Typography variant="subtitle2" color="text.secondary" sx={{ mt: 3, mb: 1, pl: 1 }}>
            Current Manuals
          </Typography>
          
          <Box sx={{ flexGrow: 1, overflow: 'auto' }}>
            {uploadedFiles.length > 0 ? (
              uploadedFiles.map((file, index) => (
                <Box 
                  key={index}
                  sx={{ 
                    p: 1.5,
                    mb: 1,
                    borderRadius: 1,
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'space-between',
                    backgroundColor: theme.palette.mode === 'dark' ? 'rgba(255, 255, 255, 0.05)' : 'rgba(0, 0, 0, 0.04)',
                  }}
                >
                  <Box sx={{ display: 'flex', alignItems: 'center', overflow: 'hidden' }}>
                    <AttachFileIcon 
                      fontSize="small" 
                      sx={{ mr: 1, color: theme.palette.primary.main }} 
                    />
                    <Box sx={{ overflow: 'hidden' }}>
                      <Typography noWrap variant="body2" sx={{ fontWeight: 500 }}>
                        {file.name}
                      </Typography>
                      {(file.brand || file.model) && 
                       !(file.brand === 'Unknown' && file.model === 'Unknown') && (
                        <Typography variant="caption" color="text.secondary">
                          {[
                            file.brand !== 'Unknown' ? file.brand : null,
                            file.model !== 'Unknown' ? file.model : null
                          ].filter(Boolean).join(' - ')}
                        </Typography>
                      )}
                      <Typography variant="caption" color="text.secondary" display="block">
                        {formatTime(file.timestamp)}
                      </Typography>
                    </Box>
                  </Box>
                  <IconButton 
                    size="small" 
                    onClick={() => handleDeleteFile(file.file_id)}
                    sx={{ color: theme.palette.error.main }}
                  >
                    <DeleteIcon fontSize="small" />
                  </IconButton>
                </Box>
              ))
            ) : (
              <Typography variant="body2" color="text.secondary" sx={{ pl: 1 }}>
                No manuals uploaded
              </Typography>
            )}
          </Box>
          
          <Divider sx={{ my: 2 }} />
          
          <Button 
            variant="text" 
            startIcon={mode === 'dark' ? <LightModeIcon /> : <DarkModeIcon />}
            onClick={toggleColorMode}
            color="inherit"
            sx={{ justifyContent: 'flex-start', mb: 1 }}
          >
            {mode === 'dark' ? 'Light Mode' : 'Dark Mode'}
          </Button>
          
          <Button 
            variant="text" 
            startIcon={<RefreshIcon />}
            onClick={handleResetChat}
            color="inherit"
            sx={{ justifyContent: 'flex-start', mb: 1 }}
          >
            Reset Chat
          </Button>
        </Box>
      </Drawer>

      {/* Main content */}
      <Box sx={{ 
        flexGrow: 1, 
        display: 'flex', 
        flexDirection: 'column',
        height: '100vh',
        overflow: 'hidden',
        backgroundColor: theme.palette.mode === 'dark' ? '#343541' : '#ffffff'
      }}>
        {/* App bar */}
        <AppBar 
          position="static" 
          elevation={0}
          sx={{ 
            backgroundColor: theme.palette.mode === 'dark' ? '#343541' : '#ffffff',
            borderBottom: `1px solid ${theme.palette.mode === 'dark' ? '#444654' : '#e5e5e5'}`
          }}
        >
          <Toolbar>
            {isMobile && (
              <IconButton 
                edge="start" 
                color="inherit" 
                onClick={toggleDrawer}
                sx={{ mr: 2 }}
              >
                <MenuIcon />
              </IconButton>
            )}
            <Box sx={{ flexGrow: 1 }} />
            
            <Box sx={{ display: 'flex', alignItems: 'center' }}>
              <input
                type="file"
                accept=".pdf,.txt,.doc,.docx"
                style={{ display: 'none' }}
                id="upload-manual"
                onChange={handleFileUpload}
                ref={fileInputRef}
              />
              <label htmlFor="upload-manual">
                <Button 
                  variant="contained" 
                  component="span"
                  startIcon={<AttachFileIcon />}
                  disabled={isUploading}
                  color="primary"
                  size="medium"
                  sx={{ 
                    py: 1, 
                    px: 2, 
                    fontWeight: 'bold',
                    boxShadow: '0 2px 5px rgba(0,0,0,0.1)',
                    '&:hover': {
                      boxShadow: '0 4px 8px rgba(0,0,0,0.15)'
                    }
                  }}
                >
                  Upload Manual
                </Button>
              </label>
              {fileInputRef.current?.value && (
                <IconButton onClick={handleClearFile} color="inherit">
                  <ClearIcon />
                </IconButton>
              )}
            </Box>
          </Toolbar>
        </AppBar>

        {isUploading && (
          <Box sx={{ width: '100%', position: 'relative' }}>
            <LinearProgress 
              variant="determinate" 
              value={uploadProgress} 
              color="primary" 
              sx={{ height: 4 }}
            />
            <Typography 
              variant="caption" 
              sx={{ 
                position: 'absolute', 
                top: '50%', 
                left: '50%', 
                transform: 'translate(-50%, -50%)',
                color: theme.palette.text.primary
              }}
            >
              {`${Math.round(uploadProgress)}%`}
            </Typography>
          </Box>
        )}

        {/* Messages area */}
        <Box 
          sx={{ 
            flexGrow: 1, 
            overflow: 'auto',
            display: 'flex',
            flexDirection: 'column'
          }}
        >
          {messages.map((message) => (
            message.sender === 'user' ? (
              <UserMessage key={message.id}>
                <MessageContent>
                  <Avatar>U</Avatar>
                  <Typography 
                    variant="body1" 
                    sx={{ 
                      wordBreak: 'break-word',
                      width: '100%',
                      pt: '2px' // Align with avatar
                    }}
                  >
                    {message.text}
                  </Typography>
                </MessageContent>
              </UserMessage>
            ) : (
              <BotMessage key={message.id}>
                <MessageContent>
                  <Avatar>P</Avatar>
                  <Box sx={{ width: '100%' }}>
                    <FormattedMessage text={message.text} />
                    {message.showFeedback && !message.feedbackGiven && (
                      <Box sx={{ mt: 2, display: 'flex', alignItems: 'center', gap: 1 }}>
                        <Typography variant="body2" color="text.secondary">
                          Did this help?
                        </Typography>
                        <ButtonGroup size="small">
                          <Button
                            onClick={() => handleFeedback(message.id, true)}
                            variant="outlined"
                            color="primary"
                          >
                            Yes
                          </Button>
                          <Button
                            onClick={() => handleFeedback(message.id, false)}
                            variant="outlined"
                            color="error"
                          >
                            No
                          </Button>
                        </ButtonGroup>
                      </Box>
                    )}
                  </Box>
                </MessageContent>
              </BotMessage>
            )
          ))}

          {isProcessing && (
            <TypingIndicator>
              <MessageContent>
                <Avatar>P</Avatar>
                <Box sx={{ 
                  display: 'flex', 
                  alignItems: 'center',
                  pt: '2px', // Align with avatar
                  width: '100%'
                }}>
                  <CircularProgress size={20} sx={{ mr: 1 }} />
                  <Typography variant="body2">Pravus is thinking...</Typography>
                </Box>
              </MessageContent>
            </TypingIndicator>
          )}

          <div ref={messagesEndRef} />
        </Box>

        {/* Input area */}
        <Box 
          component="form" 
          onSubmit={handleSubmit}
          sx={{ 
            p: 2,
            borderTop: `1px solid ${theme.palette.mode === 'dark' ? '#444654' : '#e5e5e5'}`,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            backgroundColor: theme.palette.mode === 'dark' ? '#343541' : '#ffffff'
          }}
        >
          <Box sx={{ 
            width: '100%', 
            maxWidth: '800px', 
            display: 'flex', 
            alignItems: 'center',
            position: 'relative',
            border: `1px solid ${theme.palette.mode === 'dark' ? '#565869' : '#e5e5e5'}`,
            borderRadius: theme.shape.borderRadius,
            p: '2px',
            '&:focus-within': {
              borderColor: theme.palette.primary.main,
            }
          }}>
            <TextField
              fullWidth
              placeholder="Ask a question about electronic manuals..."
              variant="standard"
              value={inputValue}
              onChange={(e) => setInputValue(e.target.value)}
              disabled={isProcessing}
              InputProps={{
                disableUnderline: true,
              }}
              sx={{ 
                mx: 1,
                '& .MuiInputBase-input': {
                  py: 1.5,
                }
              }}
            />
            <IconButton 
              type="submit" 
              size="small"
              color="primary" 
              disabled={!inputValue.trim() || isProcessing}
              sx={{ mr: 1 }}
            >
              <SendIcon fontSize="small" />
            </IconButton>
          </Box>
        </Box>

        <Typography variant="caption" color="text.secondary" align="center" sx={{ p: 1, opacity: 0.7 }}>
          Pravus AI may produce inaccurate information about electronic manuals.
        </Typography>
      </Box>

      <Snackbar
        open={uploadSnackbarOpen}
        autoHideDuration={6000}
        onClose={() => setUploadSnackbarOpen(false)}
        anchorOrigin={{ vertical: 'bottom', horizontal: 'right' }}
      >
        <Alert 
          onClose={() => setUploadSnackbarOpen(false)} 
          severity={uploadStatus.severity}
          sx={{ width: '100%' }}
        >
          {uploadStatus.message}
        </Alert>
      </Snackbar>

      {/* Feedback Dialogs */}
      <FeedbackDialog
        open={ratingDialogOpen}
        onClose={() => setRatingDialogOpen(false)}
        onSubmit={handleRatingSubmit}
      />
      <TicketDialog
        open={ticketDialogOpen}
        onClose={() => setTicketDialogOpen(false)}
        onSubmit={handleTicketSubmit}
      />
    </Box>
  );
};

export default ChatInterface; 