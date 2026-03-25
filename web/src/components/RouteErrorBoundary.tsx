import { Component, type ErrorInfo, type ReactNode } from 'react';
import { Alert, Button } from 'antd';

type Props = { children: ReactNode };
type State = { hasError: boolean; message?: string };

/**
 * lazy 路由加载或渲染失败时的兜底（SH-22）。
 */
export class RouteErrorBoundary extends Component<Props, State> {
  public state: State = { hasError: false, message: undefined };

  public static getDerivedStateFromError(error: Error): State {
    return { hasError: true, message: error.message };
  }

  public componentDidCatch(error: Error, info: ErrorInfo): void {
    console.error('[RouteErrorBoundary]', error, info.componentStack);
  }

  public render(): ReactNode {
    if (this.state.hasError) {
      return (
        <div style={{ padding: '2rem', maxWidth: 640 }}>
          <Alert
            type="error"
            showIcon
            message="页面模块加载失败"
            description={this.state.message ?? 'Unknown error'}
            style={{ marginBottom: 16 }}
          />
          <Button type="primary" onClick={() => window.location.reload()}>
            刷新页面
          </Button>
        </div>
      );
    }
    return this.props.children;
  }
}
