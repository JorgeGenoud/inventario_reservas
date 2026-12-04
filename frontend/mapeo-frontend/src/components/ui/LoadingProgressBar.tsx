import React from 'react';
import Box from '@mui/material/Box';
import LinearProgress from '@mui/material/LinearProgress';
import AutorenewIcon from '@mui/icons-material/Autorenew';
import CheckCircleIcon from '@mui/icons-material/CheckCircle';

export interface LoadingProgressBarProps {
  loading: boolean;
  progress: number; // 0 to 100
  stage?: string;
}

export const LoadingProgressBar: React.FC<LoadingProgressBarProps> = ({
  loading,
  progress,
  stage = 'Cargando datos...',
}) => {
  if (!loading && progress >= 100) return null;

  const clampedProgress = Math.min(100, Math.max(0, progress));

  return (
    <>
      {/* 1. Barra ultra delgada fijada al tope superior de la ventana (estilo YouTube/GitHub) */}
      {loading && (
        <Box
          sx={{
            position: 'fixed',
            top: 0,
            left: 0,
            right: 0,
            zIndex: 9999,
            height: '0.2188rem',
            backgroundColor: 'rgba(3, 191, 254, 0.2)',
          }}
        >
          <Box
            sx={{
              height: '100%',
              width: `${clampedProgress}%`,
              background: 'linear-gradient(90deg, #03BFFE 0%, #0065BD 100%)',
              boxShadow: '0 0 10px rgba(3, 191, 254, 0.8)',
              transition: 'width 0.25s ease-out',
            }}
          />
        </Box>
      )}

      {/* 2. Tarjeta interactiva de progreso visible en la cabecera */}
      {loading && (
        <Box
          sx={{
            backgroundColor: '#EBF8FF',
            border: '1.5px solid #7FD4FA',
            borderLeft: '5px solid #0065BD',
            borderRadius: '0.65rem',
            padding: '0.65rem 1rem',
            marginBottom: '0.9rem',
            boxShadow: '0 2px 8px rgba(0, 101, 189, 0.12)',
            animation: 'fadeIn 0.2s ease',
          }}
        >
          <Box
            sx={{
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              marginBottom: '0.45rem',
              gap: '0.75rem',
              flexWrap: 'wrap',
            }}
          >
            <Box sx={{ display: 'flex', alignItems: 'center', gap: '0.55rem' }}>
              <AutorenewIcon
                sx={{
                  color: '#0065BD',
                  fontSize: '1.25rem',
                  animation: 'spin 1.2s linear infinite',
                  '@keyframes spin': {
                    '0%': { transform: 'rotate(0deg)' },
                    '100%': { transform: 'rotate(360deg)' },
                  },
                }}
              />
              <span
                style={{
                  fontFamily: 'var(--st-font-display, "DIN", sans-serif)',
                  fontWeight: 700,
                  fontSize: '0.92rem',
                  color: '#00386B',
                }}
              >
                Cargando datos para vistas
              </span>
              <span style={{ fontSize: '0.82rem', color: '#52657A', fontWeight: 500 }}>
                · {stage}
              </span>
            </Box>

            <Box
              sx={{
                display: 'inline-flex',
                alignItems: 'center',
                gap: '0.35rem',
                backgroundColor: '#FFFFFF',
                border: '1px solid #7FD4FA',
                borderRadius: '9999px',
                padding: '0.15rem 0.65rem',
                fontSize: '0.8rem',
                fontWeight: 700,
                color: '#0065BD',
                fontFamily: 'var(--st-font-display, "DIN", sans-serif)',
              }}
            >
              {clampedProgress}%
            </Box>
          </Box>

          {/* Barra de progreso LinearProgress con paleta celeste YPF */}
          <LinearProgress
            variant="determinate"
            value={clampedProgress}
            sx={{
              height: 7,
              borderRadius: 4,
              backgroundColor: '#D8EFFC',
              '& .MuiLinearProgress-bar': {
                borderRadius: 4,
                background: 'linear-gradient(90deg, #03BFFE 0%, #0065BD 100%)',
                boxShadow: '0 1px 4px rgba(3, 191, 254, 0.4)',
                transition: 'transform 0.25s ease-out',
              },
            }}
          />
        </Box>
      )}
    </>
  );
};
