import { lazy, Suspense, type ReactNode } from 'react';
import { BrowserRouter, Routes, Route } from 'react-router-dom';
import AppLayout from './components/Layout';
import PageSkeleton from './components/PageSkeleton';
import { RouteErrorBoundary } from './components/RouteErrorBoundary';
import Marketplace from './pages/Marketplace';

function lazyWithRetry(factory: () => Promise<{ default: React.ComponentType }>) {
  return lazy(() =>
    factory().catch((err: unknown) => {
      const key = 'chunk_reload';
      if (!sessionStorage.getItem(key)) {
        sessionStorage.setItem(key, '1');
        window.location.reload();
      }
      throw err;
    }),
  );
}

const SkillDetail = lazyWithRetry(() => import('./pages/SkillDetail'));
const StatsPanel = lazyWithRetry(() => import('./pages/StatsPanel'));
const MySkills = lazyWithRetry(() => import('./pages/MySkills'));
const MarketplaceJsonPage = lazyWithRetry(() => import('./pages/MarketplaceJsonPage'));
const ClaudeCodeGuide = lazyWithRetry(() => import('./pages/ClaudeCodeGuide'));

function LazyPage({ children }: { children: ReactNode }) {
  return (
    <RouteErrorBoundary>
      <Suspense fallback={<PageSkeleton />}>{children}</Suspense>
    </RouteErrorBoundary>
  );
}

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<AppLayout />}>
          <Route index element={<Marketplace />} />
          <Route
            path="skills/:id"
            element={
              <LazyPage>
                <SkillDetail />
              </LazyPage>
            }
          />
          <Route
            path="stats"
            element={
              <LazyPage>
                <StatsPanel />
              </LazyPage>
            }
          />
          <Route
            path="my-skills"
            element={
              <LazyPage>
                <MySkills />
              </LazyPage>
            }
          />
          <Route
            path="marketplace-json"
            element={
              <LazyPage>
                <MarketplaceJsonPage />
              </LazyPage>
            }
          />
          <Route
            path="claude-code"
            element={
              <LazyPage>
                <ClaudeCodeGuide />
              </LazyPage>
            }
          />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}

export default App;
