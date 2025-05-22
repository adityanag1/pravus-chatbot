import React, { useState, useMemo } from 'react';
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import { ThemeProvider, createTheme } from '@mui/material/styles';
import CssBaseline from '@mui/material/CssBaseline';
import { Box, styled } from '@mui/material';

// Components
import Header from './components/Header';
import ProductSearch from './components/ProductSearch';
import ChatInterface from './components/ChatInterface';
import ManualScreen from './components/ManualScreen';

const RootContainer = styled(Box)({
  display: 'flex',
  flexDirection: 'column',
  minHeight: '100vh',
  width: '100%',
});

const MainContent = styled(Box)(({ theme }) => ({
  flexGrow: 1,
  width: '100%',
  marginTop: '55px',
  overflowX: 'hidden',
  overflowY: 'auto',
  WebkitOverflowScrolling: 'touch',
  // Hide scrollbar completely
  '&::-webkit-scrollbar': {
    display: 'none',
    width: 0,
  },
  // Firefox
  scrollbarWidth: 'none',
  msOverflowStyle: 'none', // IE/Edge
}));

const App: React.FC = () => {
  const [mode, setMode] = useState<'light' | 'dark'>('light');

  const theme = useMemo(
    () =>
      createTheme({
        palette: {
          mode,
          primary: {
            main: mode === 'dark' ? '#60A5FA' : '#2563EB',
            light: mode === 'dark' ? '#93C5FD' : '#3B82F6',
            dark: mode === 'dark' ? '#2563EB' : '#1D4ED8',
            contrastText: '#FFFFFF',
          },
          secondary: {
            main: mode === 'dark' ? '#F472B6' : '#EC4899',
            light: mode === 'dark' ? '#FBCFE8' : '#F9A8D4',
            dark: mode === 'dark' ? '#DB2777' : '#BE185D',
          },
          background: {
            default: mode === 'dark' ? '#111827' : '#F8FAFC',
            paper: mode === 'dark' ? '#1F2937' : '#FFFFFF',
          },
          text: {
            primary: mode === 'dark' ? '#F3F4F6' : '#1F2937',
            secondary: mode === 'dark' ? '#D1D5DB' : '#4B5563',
          },
          error: {
            main: '#EF4444',
          },
          warning: {
            main: '#F59E0B',
          },
          info: {
            main: '#3B82F6',
          },
          success: {
            main: '#10B981',
          },
        },
        typography: {
          fontFamily: '"Inter", "Segoe UI", "Roboto", "Arial", sans-serif',
          h1: {
            fontWeight: 700,
          },
          h2: {
            fontWeight: 700,
          },
          h3: {
            fontWeight: 600,
          },
          h4: {
            fontWeight: 600,
          },
          h5: {
            fontWeight: 600,
          },
          h6: {
            fontWeight: 600,
          },
        },
        shape: {
          borderRadius: 12,
        },
        components: {
          MuiButton: {
            styleOverrides: {
              root: {
                textTransform: 'none',
                borderRadius: 8,
                fontWeight: 500,
                padding: '8px 16px',
              },
            },
          },
          MuiCard: {
            styleOverrides: {
              root: {
                borderRadius: 16,
                border: mode === 'dark' ? '1px solid rgba(255, 255, 255, 0.05)' : '1px solid rgba(0, 0, 0, 0.05)',
              },
            },
          },
          MuiPaper: {
            styleOverrides: {
              root: {
                backgroundImage: 'none',
              },
            },
          },
        },
      }),
    [mode]
  );

  const toggleColorMode = () => {
    setMode((prevMode) => (prevMode === 'light' ? 'dark' : 'light'));
  };

  return (
    <ThemeProvider theme={theme}>
      <CssBaseline />
      <Router>
        <RootContainer>
          <Header
            mode={mode}
            toggleColorMode={toggleColorMode}
          />
          <MainContent>
            <Routes>
              <Route path="/" element={<ProductSearch />} />
              <Route path="/chat/:language" element={<ChatInterface mode={mode} toggleColorMode={toggleColorMode} />} />
              <Route path="/category/:categoryId" element={<ManualScreen />} />
            </Routes>
          </MainContent>
        </RootContainer>
      </Router>
    </ThemeProvider>
  );
};

export default App;
