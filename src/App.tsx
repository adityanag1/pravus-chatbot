import React, { useState, useMemo } from 'react';
import { ThemeProvider, createTheme } from '@mui/material/styles';
import CssBaseline from '@mui/material/CssBaseline';
import { PaletteMode } from '@mui/material';
import ChatInterface from './components/ChatInterface';

function App() {
  const [mode, setMode] = useState<PaletteMode>('dark');

  const theme = useMemo(() => createTheme({
    palette: {
      mode,
      primary: {
        main: mode === 'dark' ? '#10a37f' : '#10a37f', // ChatGPT green
      },
      secondary: {
        main: '#f50057',
      },
      background: {
        default: mode === 'dark' ? '#343541' : '#ffffff',
        paper: mode === 'dark' ? '#444654' : '#f7f7f8',
      },
      text: {
        primary: mode === 'dark' ? '#f1f1f1' : '#2d2d2d',
      },
    },
    typography: {
      fontFamily: '"Söhne", "ui-sans-serif", "system-ui", "-apple-system", "Segoe UI", "Roboto", sans-serif',
      h6: {
        fontWeight: 600,
      },
      body1: {
        fontSize: '1rem',
      },
    },
    shape: {
      borderRadius: 8,
    },
    components: {
      MuiButton: {
        styleOverrides: {
          root: {
            textTransform: 'none',
            fontWeight: 500,
          },
        },
      },
    },
  }), [mode]);

  const toggleColorMode = () => {
    setMode((prevMode) => (prevMode === 'light' ? 'dark' : 'light'));
  };

  return (
    <ThemeProvider theme={theme}>
      <CssBaseline />
      <ChatInterface toggleColorMode={toggleColorMode} mode={mode} />
    </ThemeProvider>
  );
}

export default App;
