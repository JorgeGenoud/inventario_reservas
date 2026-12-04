import React, { useState, useEffect } from 'react';
import {
  Alert,
  Box,
  Button,
  Dialog,
  DialogContent,
  DialogTitle,
  IconButton,
  Typography,
} from '@mui/material';
import CloseIcon from '@mui/icons-material/Close';

interface ActualQuarterModalProps {
  open: boolean;
  actualQuarter: string;
  selectedQuarter?: string | null;
  onClose: () => void;
  onSelectQuarter: (q: string) => Promise<void> | void;
}

const QUARTERS = ['Q1', 'Q2', 'Q3', 'Q4'] as const;

const NEXT_QUARTER_MAP: Record<string, string> = {
  Q1: 'Q2',
  Q2: 'Q3',
  Q3: 'Q4',
  Q4: 'Q1',
};

/**
 * Regla de negocio de trimestres habilitados:
 * Siempre el trimestre actual (q_actual) y el inmediatamente siguiente.
 */
export function getEnabledQuarters(qActual: string | null): string[] {
  const actual = (qActual || 'Q1').toUpperCase();
  const next = NEXT_QUARTER_MAP[actual] || 'Q2';
  return [actual, next];
}

export const ActualQuarterModal: React.FC<ActualQuarterModalProps> = ({
  open,
  actualQuarter,
  selectedQuarter,
  onClose,
  onSelectQuarter,
}) => {
  const [pendingQ, setPendingQ] = useState<string | null>(null);
  const [confirmIrreversible, setConfirmIrreversible] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  // Trimestres válidos para seleccionar (actual y siguiente)
  const enabledQuarters = getEnabledQuarters(actualQuarter);

  // Limpiar estado pendiente cuando el modal se abre o cierra
  useEffect(() => {
    if (!open) {
      setPendingQ(null);
      setConfirmIrreversible(false);
      setSubmitting(false);
      setErrorMsg(null);
    }
  }, [open]);

  const handleQuarterClick = (q: string) => {
    const targetQ = q.toUpperCase();
    const currentQ = (actualQuarter || 'Q3').toUpperCase();

    if (targetQ === currentQ) {
      // Si es el mismo Q actual, no requiere confirmación
      setPendingQ(null);
      setConfirmIrreversible(false);
      return;
    }

    // Si es un Q habilitado distinto de q_actual, activa la confirmación con el alert rojo
    setPendingQ(targetQ);
    setConfirmIrreversible(false);
  };

  const handleConfirmChange = () => {
    if (pendingQ) {
      setConfirmIrreversible(true);
    }
  };

  const handleFinalConfirm = async () => {
    if (!pendingQ || submitting) return;
    const newQ = pendingQ;
    setSubmitting(true);
    setErrorMsg(null);
    try {
      await onSelectQuarter(newQ);
      setPendingQ(null);
      setConfirmIrreversible(false);
    } catch (err) {
      const msg = err instanceof Error ? err.message : 'Error ejecutando el cambio de trimestre';
      setErrorMsg(msg);
    } finally {
      setSubmitting(false);
    }
  };

  const handleCancelChange = () => {
    if (submitting) return;
    setPendingQ(null);
    setConfirmIrreversible(false);
    setErrorMsg(null);
  };

  return (
    <Dialog open={open} onClose={onClose} maxWidth="xs" fullWidth>
      <DialogTitle
        sx={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          pb: 1,
        }}
      >
        <Typography variant="h6" component="span" sx={{ fontWeight: 700 }}>
          Seleccionar Trimestre
        </Typography>
        <IconButton size="small" onClick={onClose} aria-label="Cerrar">
          <CloseIcon fontSize="small" />
        </IconButton>
      </DialogTitle>

      <DialogContent sx={{ pt: 1, pb: 3 }}>
        <Box
          sx={{
            display: 'grid',
            gridTemplateColumns: 'repeat(4, 1fr)',
            gap: 1.5,
            mb: pendingQ ? 2 : 0,
          }}
        >
          {QUARTERS.map((q) => {
            const isEnabled = enabledQuarters.includes(q);
            const currentQ = (actualQuarter || 'Q3').toUpperCase();
            const isActual = currentQ === q;
            const isPending = pendingQ === q;

            return (
              <Button
                key={q}
                disabled={!isEnabled}
                variant={isPending ? 'contained' : isActual ? 'contained' : 'outlined'}
                color={isPending ? 'warning' : isActual ? 'primary' : 'inherit'}
                size="large"
                sx={{
                  fontWeight: 700,
                  fontSize: '1.1rem',
                  py: 1.5,
                  borderColor: isActual ? undefined : '#CBD5E1',
                }}
                onClick={() => handleQuarterClick(q)}
              >
                {q}
              </Button>
            );
          })}
        </Box>

        {/* Alert en rojo cuando se presiona un Q distinto de q_actual */}
        {pendingQ && !confirmIrreversible && (
          <Alert
            severity="error"
            variant="filled"
            sx={{
              mt: 2,
              borderRadius: 1.5,
              background: '#D32F2F',
              color: '#FFFFFF',
              boxShadow: '0 4px 12px rgba(211, 47, 47, 0.3)',
            }}
          >
            <Typography variant="subtitle2" sx={{ fontWeight: 700, mb: 0.5, fontSize: '0.95rem' }}>
              ⚠️ Cambio de Trimestre Actual
            </Typography>
            <Typography variant="body2" sx={{ mb: 2, fontSize: '0.875rem', lineHeight: 1.4 }}>
              Va a cambiar el valor del <strong>Q actual</strong> ({actualQuarter} → {pendingQ}).
              <br />
              El dato actual de trabajo va a pasar a <strong>histórico</strong>.
              <br />
              Y <strong>DRAFT</strong> va a pasar a <strong>ACTUAL</strong>
            </Typography>
            <Box sx={{ display: 'flex', gap: 1.5, justifyContent: 'flex-end', alignItems: 'center' }}>
              <Button
                variant="outlined"
                size="small"
                onClick={handleCancelChange}
                sx={{
                  color: '#FFFFFF',
                  borderColor: 'rgba(255,255,255,0.7)',
                  textTransform: 'none',
                  fontWeight: 600,
                  px: 2,
                  '&:hover': {
                    borderColor: '#FFFFFF',
                    background: 'rgba(255,255,255,0.1)',
                  },
                }}
              >
                No
              </Button>
              <Button
                variant="contained"
                size="small"
                onClick={handleConfirmChange}
                sx={{
                  background: '#FFFFFF',
                  color: '#D32F2F',
                  fontWeight: 700,
                  textTransform: 'none',
                  px: 2.5,
                  boxShadow: '0 2px 6px rgba(0,0,0,0.2)',
                  '&:hover': {
                    background: '#F1F5F9',
                  },
                }}
              >
                Sí
              </Button>
            </Box>
          </Alert>
        )}

        {/* Segundo Alert rojo de confirmación irreversible */}
        {pendingQ && confirmIrreversible && (
          <Alert
            severity="error"
            variant="filled"
            sx={{
              mt: 2,
              borderRadius: 1.5,
              background: '#B71C1C',
              color: '#FFFFFF',
              boxShadow: '0 4px 12px rgba(183, 28, 28, 0.4)',
            }}
          >
            <Typography variant="subtitle2" sx={{ fontWeight: 700, mb: 0.5, fontSize: '0.95rem' }}>
              Confirma la operacion?
            </Typography>
            <Typography variant="body2" sx={{ mb: 2, fontSize: '0.875rem', lineHeight: 1.4 }}>
              Una vez que se pasa <strong>DRAFT</strong> a <strong>ACTUAL</strong> <strong>NO SE PUEDE REVERTIR</strong>
            </Typography>
            <Box sx={{ display: 'flex', gap: 1.5, justifyContent: 'flex-end', alignItems: 'center' }}>
              <Button
                variant="outlined"
                size="small"
                disabled={submitting}
                onClick={handleCancelChange}
                sx={{
                  color: '#FFFFFF',
                  borderColor: 'rgba(255,255,255,0.7)',
                  textTransform: 'none',
                  fontWeight: 700,
                  px: 2,
                  '&:hover': {
                    borderColor: '#FFFFFF',
                    background: 'rgba(255,255,255,0.1)',
                  },
                }}
              >
                NO
              </Button>
              <Button
                variant="contained"
                size="small"
                disabled={submitting}
                onClick={handleFinalConfirm}
                sx={{
                  background: '#FFFFFF',
                  color: '#B71C1C',
                  fontWeight: 700,
                  textTransform: 'none',
                  px: 2.5,
                  boxShadow: '0 2px 6px rgba(0,0,0,0.25)',
                  '&:hover': {
                    background: '#F1F5F9',
                  },
                }}
              >
                {submitting ? 'Procesando...' : 'SI'}
              </Button>
            </Box>
            {errorMsg && (
              <Typography variant="caption" sx={{ display: 'block', mt: 1, color: '#FFCDD2', fontWeight: 600 }}>
                {errorMsg}
              </Typography>
            )}
          </Alert>
        )}
      </DialogContent>
    </Dialog>
  );
};
