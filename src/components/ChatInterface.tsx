import React, { useState, useRef, useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import { useLocation, useNavigate, useParams } from 'react-router-dom';
import { 
  Box, 
  TextField, 
  Button, 
  Typography, 
  IconButton,
  CircularProgress,
  PaletteMode,
  Drawer,
  Divider,
  useMediaQuery,
  useTheme,
  styled,
  Tooltip,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  Rating,
  Alert,
} from '@mui/material';
import { 
  Send as SendIcon, 
  Menu as MenuIcon,
  Brightness4 as DarkModeIcon,
  Brightness7 as LightModeIcon,
  ThumbUp as ThumbUpIcon,
  ThumbDown as ThumbDownIcon,
  Star as StarIcon,
  Delete as DeleteIcon,
} from '@mui/icons-material';
// @ts-ignore
import ReactMarkdown from 'react-markdown';
import Header from './Header';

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
        pt: '2px',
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

interface FeedbackProps {
  onFeedbackSubmit: (isPositive: boolean) => void;
}

const FeedbackButtons = styled(Box)(({ theme }) => ({
  display: 'flex',
  gap: theme.spacing(1),
  marginTop: theme.spacing(2),
}));

const Feedback: React.FC<FeedbackProps> = ({ onFeedbackSubmit }) => {
  return (
    <FeedbackButtons>
      <Typography variant="body2" color="text.secondary" sx={{ mr: 1 }}>
        Did this help?
      </Typography>
      <Tooltip title="Yes, this helped">
        <IconButton 
          size="small" 
          onClick={() => onFeedbackSubmit(true)}
          sx={{ color: 'success.main' }}
        >
          <ThumbUpIcon fontSize="small" />
        </IconButton>
      </Tooltip>
      <Tooltip title="No, I need more help">
        <IconButton 
          size="small" 
          onClick={() => onFeedbackSubmit(false)}
          sx={{ color: 'error.main' }}
        >
          <ThumbDownIcon fontSize="small" />
        </IconButton>
      </Tooltip>
    </FeedbackButtons>
  );
};

interface Message {
  id: number;
  text: string;
  sender: 'user' | 'bot';
  showFeedback?: boolean;
  feedbackSubmitted?: boolean;
}

// Add these styled components
const ScrollableBox = styled(Box)(({ theme }) => ({
  flexGrow: 1,
  overflow: 'auto',
  display: 'flex',
  flexDirection: 'column',
  '&::-webkit-scrollbar': {
    width: '6px',
  },
  '&::-webkit-scrollbar-track': {
    background: 'transparent',
  },
  '&::-webkit-scrollbar-thumb': {
    background: theme.palette.mode === 'dark' ? 'rgba(255, 255, 255, 0.1)' : 'rgba(0, 0, 0, 0.1)',
    borderRadius: '3px',
  },
  '&::-webkit-scrollbar-thumb:hover': {
    background: theme.palette.mode === 'dark' ? 'rgba(255, 255, 255, 0.2)' : 'rgba(0, 0, 0, 0.2)',
  },
  // Firefox
  scrollbarWidth: 'thin',
  scrollbarColor: `${theme.palette.mode === 'dark' ? 'rgba(255, 255, 255, 0.1)' : 'rgba(0, 0, 0, 0.1)'} transparent`,
}));

const ChatInterface: React.FC<ChatInterfaceProps> = ({ toggleColorMode, mode }) => {
  const { t, i18n } = useTranslation();
  const location = useLocation();
  const navigate = useNavigate();
  const { language } = useParams<{ language: string }>();
  const manual = location.state?.manual;
  const categoryId = location.state?.categoryId;
  const currentLanguage = language || i18n.language;
  
  const [messages, setMessages] = useState<Message[]>([{
    id: 1,
    text: manual 
      ? `# 👋 ${t('chat.welcome')}\n\n` +
        `${t('chat.welcomeManual', { brand: manual.brand, model: manual.model })}\n\n` +
        `### 🔍 ${t('chat.features.title')}\n` +
        `• ${t('chat.features.understand')}\n` +
        `• ${t('chat.features.performance')}\n` +
        `• ${t('chat.features.discover')}\n\n` +
        `### 🛠️ ${t('chat.setup.title')}\n` +
        `• ${t('chat.setup.installation')}\n` +
        `• ${t('chat.setup.configuration')}\n` +
        `• ${t('chat.setup.troubleshooting')}\n\n` +
        `### 💡 ${t('chat.maintenance.title')}\n` +
        `• ${t('chat.maintenance.practices')}\n` +
        `• ${t('chat.maintenance.tips')}\n` +
        `• ${t('chat.maintenance.safety')}\n\n` +
        `*${t('chat.assistPrompt', { brand: manual.brand, model: manual.model })}*`
      : `# 👋 ${t('chat.welcome')}\n\n` +
        `${t('chat.welcomeGeneral')}\n\n` +
        `### 🌟 ${t('chat.capabilities.title')}\n` +
        `• ${t('chat.capabilities.features')}\n` +
        `• ${t('chat.capabilities.support')}\n` +
        `• ${t('chat.capabilities.troubleshooting')}\n` +
        `• ${t('chat.capabilities.maintenance')}\n\n` +
        `*${t('chat.generalPrompt')}*`,
    sender: 'bot'
  }]);
  const [inputValue, setInputValue] = useState('');
  const [isProcessing, setIsProcessing] = useState(false);
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [ratingDialogOpen, setRatingDialogOpen] = useState(false);
  const [rating, setRating] = useState<number | null>(null);
  const [ticketDialogOpen, setTicketDialogOpen] = useState(false);
  const [ticketDescription, setTicketDescription] = useState('');
  const [showTicketSuccess, setShowTicketSuccess] = useState(false);
  const [clearConfirmOpen, setClearConfirmOpen] = useState(false);

  const messagesEndRef = useRef<HTMLDivElement>(null);
  const theme = useTheme();
  const isMobile = useMediaQuery(theme.breakpoints.down('sm'));

  // Set the language from URL parameter
  useEffect(() => {
    if (language && language !== i18n.language) {
      i18n.changeLanguage(language);
    }
  }, [language, i18n]);

  // Update welcome message when language changes
  useEffect(() => {
    const welcomeMessage = manual 
      ? `# 👋 ${t('chat.welcome')}\n\n` +
        `${t('chat.welcomeManual', { brand: manual.brand, model: manual.model })}\n\n` +
        `### 🔍 ${t('chat.features.title')}\n` +
        `• ${t('chat.features.understand')}\n` +
        `• ${t('chat.features.performance')}\n` +
        `• ${t('chat.features.discover')}\n\n` +
        `### 🛠️ ${t('chat.setup.title')}\n` +
        `• ${t('chat.setup.installation')}\n` +
        `• ${t('chat.setup.configuration')}\n` +
        `• ${t('chat.setup.troubleshooting')}\n\n` +
        `### 💡 ${t('chat.maintenance.title')}\n` +
        `• ${t('chat.maintenance.practices')}\n` +
        `• ${t('chat.maintenance.tips')}\n` +
        `• ${t('chat.maintenance.safety')}\n\n` +
        `*${t('chat.assistPrompt', { brand: manual.brand, model: manual.model })}*`
      : `# 👋 ${t('chat.welcome')}\n\n` +
        `${t('chat.welcomeGeneral')}\n\n` +
        `### 🌟 ${t('chat.capabilities.title')}\n` +
        `• ${t('chat.capabilities.features')}\n` +
        `• ${t('chat.capabilities.support')}\n` +
        `• ${t('chat.capabilities.troubleshooting')}\n` +
        `• ${t('chat.capabilities.maintenance')}\n\n` +
        `*${t('chat.generalPrompt')}*`;

    setMessages(prev => [
      {
        id: 1,
        text: welcomeMessage,
        sender: 'bot'
      },
      ...prev.slice(1) // Keep all messages except the first welcome message
    ]);
  }, [currentLanguage, t, manual]);

  // Auto-scroll to bottom of messages
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const handleFeedbackSubmit = async (messageId: number, isPositive: boolean) => {
    if (isPositive) {
      setRatingDialogOpen(true);
    } else {
      setTicketDialogOpen(true);
    }

    setMessages(prev => prev.map(msg => 
      msg.id === messageId 
        ? { ...msg, feedbackSubmitted: true }
        : msg
    ));
  };

  const handleRatingSubmit = async () => {
    // Here you would typically send the rating to your backend
    setRatingDialogOpen(false);
    setRating(null);
  };

  const handleTicketSubmit = async () => {
    // Here you would typically send the ticket to your backend
    setTicketDialogOpen(false);
    setShowTicketSuccess(true);
    setTimeout(() => setShowTicketSuccess(false), 5000);
    setTicketDescription('');
  };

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
      const response = await fetch('http://localhost:5000/api/chat', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          message: inputValue,
          brand: manual?.brand || undefined,
          model: manual?.model || undefined,
          language: currentLanguage,
          responseLanguage: currentLanguage
        }),
      });

      const data = await response.json();
      
      const newBotMessage: Message = {
        id: messages.length + 2,
        text: data.response,
        sender: 'bot',
        showFeedback: true,
      };

      setMessages(prev => [...prev, newBotMessage]);
    } catch (error) {
      console.error('Error:', error);
      const errorMessage: Message = {
        id: messages.length + 2,
        text: t('errors.chatError'),
        sender: 'bot',
        showFeedback: true,
      };
      setMessages(prev => [...prev, errorMessage]);
    } finally {
      setIsProcessing(false);
    }
  };

  const handleBack = () => {
    // Navigate back to the specific category page
    if (categoryId) {
      navigate(`/category/${categoryId}`);
    } else {
      // Fallback: Navigate based on the manual's context
      if (manual?.product_type?.toLowerCase().includes('washing') || 
          manual?.product_type?.toLowerCase().includes('appliance')) {
        navigate('/category/home_appliances');
      } else if (manual?.product_type?.toLowerCase().includes('tv')) {
        navigate('/category/tv_video');
      } else {
        // Default fallback to home page
        navigate('/');
      }
    }
  };

  const handleClearDatabase = async () => {
    setClearConfirmOpen(false);
    try {
      const response = await fetch('http://localhost:5000/api/database/clear', {
        method: 'POST',
      });
      
      if (!response.ok) {
        console.error('Failed to clear database');
      } else {
        // Navigate back to home after clearing database
        navigate('/');
      }
    } catch (error) {
      console.error('Error clearing database:', error);
    }
  };

  return (
    <Box sx={{ display: 'flex', height: '100vh', overflow: 'hidden' }}>
      {/* Header */}
      <Header 
        mode={mode} 
        toggleColorMode={toggleColorMode} 
        showMobileMenu={isMobile}
        onMobileMenuClick={() => setDrawerOpen(!drawerOpen)}
        onBackClick={handleBack}
        hideLanguageSelector={true}
      />

      {/* Sidebar */}
      <Drawer
        variant={isMobile ? 'temporary' : 'persistent'}
        open={isMobile ? drawerOpen : true}
        onClose={() => setDrawerOpen(false)}
        sx={{
          width: drawerWidth,
          flexShrink: 0,
          '& .MuiDrawer-paper': {
            width: drawerWidth,
            boxSizing: 'border-box',
            backgroundColor: theme.palette.mode === 'dark' ? '#202123' : '#f7f7f8',
            border: 'none',
            marginTop: '64px', // Add margin to account for header height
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

          {manual && (
            <Box sx={{ mt: 2 }}>
              <Typography variant="subtitle2" color="text.secondary">
                Current Manual:
              </Typography>
              <Typography variant="body1" sx={{ mt: 1 }}>
                {manual.brand} {manual.model}
              </Typography>
              <Typography variant="body2" color="text.secondary">
                {manual.product_type}
              </Typography>
              <Typography variant="body2" color="text.secondary" sx={{ mt: 1 }}>
                Language: {currentLanguage.toUpperCase()}
              </Typography>
            </Box>
          )}
          
          <Box sx={{ flexGrow: 1 }} />
          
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
            startIcon={<DeleteIcon />}
            onClick={() => setClearConfirmOpen(true)}
            color="error"
            sx={{ justifyContent: 'flex-start', mb: 1 }}
          >
            Clear Database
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
        backgroundColor: theme.palette.mode === 'dark' ? '#343541' : '#ffffff',
        marginTop: '64px', // Add margin to account for header height
      }}>
        {/* Messages area */}
        <ScrollableBox>
          {messages.map((message) => (
            message.sender === 'user' ? (
              <UserMessage key={message.id}>
                <MessageContent>
                  <Avatar>U</Avatar>
                  <Typography variant="body1" sx={{ wordBreak: 'break-word', width: '100%', pt: '2px' }}>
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
                    {message.showFeedback && !message.feedbackSubmitted && (
                      <Feedback onFeedbackSubmit={(isPositive) => handleFeedbackSubmit(message.id, isPositive)} />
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
                <Box sx={{ display: 'flex', alignItems: 'center', pt: '2px' }}>
                  <CircularProgress size={20} sx={{ mr: 1 }} />
                  <Typography variant="body2">Thinking...</Typography>
                </Box>
              </MessageContent>
            </TypingIndicator>
          )}

          <div ref={messagesEndRef} />
        </ScrollableBox>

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
              placeholder="Ask a question about your manual..."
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

        {/* Rating Dialog */}
        <Dialog open={ratingDialogOpen} onClose={() => setRatingDialogOpen(false)}>
          <DialogTitle>Rate Your Experience</DialogTitle>
          <DialogContent>
            <Box sx={{ display: 'flex', flexDirection: 'column', alignItems: 'center', py: 2 }}>
              <Rating
                value={rating}
                onChange={(_, newValue) => setRating(newValue)}
                size="large"
              />
            </Box>
          </DialogContent>
          <DialogActions>
            <Button onClick={() => setRatingDialogOpen(false)}>Cancel</Button>
            <Button onClick={handleRatingSubmit} variant="contained" disabled={!rating}>
              Submit
            </Button>
          </DialogActions>
        </Dialog>

        {/* Ticket Dialog */}
        <Dialog open={ticketDialogOpen} onClose={() => setTicketDialogOpen(false)}>
          <DialogTitle>Create Support Ticket</DialogTitle>
          <DialogContent>
            <TextField
              autoFocus
              margin="dense"
              label="Describe your issue"
              type="text"
              fullWidth
              multiline
              rows={4}
              value={ticketDescription}
              onChange={(e) => setTicketDescription(e.target.value)}
            />
          </DialogContent>
          <DialogActions>
            <Button onClick={() => setTicketDialogOpen(false)}>Cancel</Button>
            <Button onClick={handleTicketSubmit} variant="contained" disabled={!ticketDescription.trim()}>
              Submit Ticket
            </Button>
          </DialogActions>
        </Dialog>

        {/* Clear Database Confirmation Dialog */}
        <Dialog open={clearConfirmOpen} onClose={() => setClearConfirmOpen(false)}>
          <DialogTitle>Clear Database</DialogTitle>
          <DialogContent>
            <Typography>
              Are you sure you want to clear the entire database? This will remove all uploaded manuals and their processed data. This action cannot be undone.
            </Typography>
          </DialogContent>
          <DialogActions>
            <Button onClick={() => setClearConfirmOpen(false)}>Cancel</Button>
            <Button onClick={handleClearDatabase} variant="contained" color="error">
              Clear Database
            </Button>
          </DialogActions>
        </Dialog>

        {/* Success Alert */}
        {showTicketSuccess && (
          <Alert 
            severity="success" 
            sx={{ 
              position: 'fixed', 
              bottom: 16, 
              left: '50%', 
              transform: 'translateX(-50%)',
              zIndex: theme.zIndex.snackbar
            }}
          >
            Ticket submitted successfully! Our team will contact you soon.
          </Alert>
        )}

        <Typography variant="caption" color="text.secondary" align="center" sx={{ p: 1, opacity: 0.7 }}>
          Powered by Pravus.AI - Responses are generated based on your manual content
        </Typography>
      </Box>
    </Box>
  );
};

export default ChatInterface; 