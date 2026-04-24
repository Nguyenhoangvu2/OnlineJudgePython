// frontend/src/App.tsx

import React, { useEffect } from 'react';
import { RouterProvider } from 'react-router-dom';
import { router } from './router';
import { ToastProvider } from './components/Common/Toast';
import { useAuthStore } from './store/authStore';
import 'bootstrap/dist/css/bootstrap.min.css';
import './styles/globals.css';

function App() {
  const { checkAuth } = useAuthStore();

  useEffect(() => {
    // Check authentication on app start
    checkAuth();
  }, []);

  return (
    <ToastProvider>
      <RouterProvider router={router} />
    </ToastProvider>
  );
}

export default App;