import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import { CssBaseline, ThemeProvider } from '@mui/material';
import { mapeoTheme } from './theme/mapeoTheme';
import './styles/streamlit.css';
import App from './App.tsx';

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <ThemeProvider theme={mapeoTheme}>
      <CssBaseline />
      <App />
    </ThemeProvider>
  </StrictMode>
);
