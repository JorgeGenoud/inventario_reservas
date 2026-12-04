import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import { CssBaseline, ThemeProvider } from '@mui/material';
import { mapeoTheme } from './theme/mapeoTheme';
import { AppConfigProvider } from './application/context/AppConfigContext';
import './styles/streamlit.css';
import App from './App.tsx';

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <ThemeProvider theme={mapeoTheme}>
      <CssBaseline />
      <AppConfigProvider>
        <App />
      </AppConfigProvider>
    </ThemeProvider>
  </StrictMode>
);
