import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { ConfigProvider, theme } from 'antd'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { AuthProvider } from 'react-oidc-context'
import { userManager } from './auth/oidc-config'
import { RateLimitError } from './api/client'
import './index.css'
import App from './App.tsx'

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: (failureCount, error) => {
        if (error instanceof RateLimitError) return failureCount < 3;
        return failureCount < 1;
      },
      retryDelay: (attemptIndex, error) => {
        if (error instanceof RateLimitError) {
          return (error as RateLimitError).retryAfterSeconds * 1000;
        }
        return Math.min(1000 * 2 ** attemptIndex, 30000);
      },
      refetchOnWindowFocus: false,
    },
  },
})

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <AuthProvider userManager={userManager}>
      <QueryClientProvider client={queryClient}>
        <ConfigProvider
          theme={{
            algorithm: theme.darkAlgorithm,
            token: {
              colorPrimary: '#00F0FF',
              colorBgBase: '#050505',
              colorBgContainer: '#0A0A0A',
              colorBorder: '#222225',
              fontFamily: "'JetBrains Mono', monospace",
              borderRadius: 0,
            },
            components: {
              Button: {
                borderRadius: 0,
                primaryShadow: '0 0 10px rgba(0,240,255,0.4)',
              },
              Card: {
                borderRadius: 0,
              },
              Input: {
                borderRadius: 0,
              }
            }
          }}
        >
          <App />
        </ConfigProvider>
      </QueryClientProvider>
    </AuthProvider>
  </StrictMode>,
)
