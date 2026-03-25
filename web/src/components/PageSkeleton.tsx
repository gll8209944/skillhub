import React from 'react';
import { Spin } from 'antd';

/** 路由级 lazy 加载占位（SH-22） */
const PageSkeleton: React.FC = () => (
  <div
    style={{
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      minHeight: '50vh',
      width: '100%',
    }}
  >
    <Spin size="large" tip="Loading module..." />
  </div>
);

export default PageSkeleton;
