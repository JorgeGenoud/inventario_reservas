import React from 'react';
import { Alert, Button } from '@mui/material';

interface SectionErrorBoundaryProps {
  sectionName: string;
  children: React.ReactNode;
}

interface SectionErrorBoundaryState {
  hasError: boolean;
  errorMessage: string;
}

/**
 * Error Boundary por sección/pestaña para aislar fallos de renderizado
 * sin desmontar el Sidebar ni interrumpir cargas asíncronas activas.
 */
export class SectionErrorBoundary extends React.Component<
  SectionErrorBoundaryProps,
  SectionErrorBoundaryState
> {
  constructor(props: SectionErrorBoundaryProps) {
    super(props);
    this.state = { hasError: false, errorMessage: '' };
  }

  static getDerivedStateFromError(error: Error): SectionErrorBoundaryState {
    return {
      hasError: true,
      errorMessage: error?.message || 'Error inesperado al renderizar la sección.',
    };
  }

  componentDidCatch(error: Error, info: React.ErrorInfo): void {
    console.error(`[SectionErrorBoundary:${this.props.sectionName}]`, error, info);
  }

  private handleReset = (): void => {
    this.setState({ hasError: false, errorMessage: '' });
  };

  render(): React.ReactNode {
    if (this.state.hasError) {
      return (
        <Alert
          severity="error"
          sx={{ my: 1.5 }}
          action={
            <Button color="inherit" size="small" onClick={this.handleReset}>
              Reintentar sección
            </Button>
          }
        >
          <strong>Error en {this.props.sectionName}:</strong> {this.state.errorMessage}
        </Alert>
      );
    }
    return this.props.children;
  }
}
