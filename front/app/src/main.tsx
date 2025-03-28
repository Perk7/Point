import { createRoot } from 'react-dom/client'
import { BrowserRouter, Routes, Route } from 'react-router-dom';
import './utils/Transaction'
import './index.css'

import Login  from './pages/Login';
import Registration from './pages/Registration';
import MainPage from './pages/MainPage';
import NotFound from './pages/NotFound';

createRoot(document.getElementById('root')!).render(
  <BrowserRouter>
    <Routes>
      <Route path="/" element={<MainPage />} />
      <Route path="/auth" element={<Login />} />
      <Route path="/registration" element={<Registration />} />
      <Route path="*" element={<NotFound />} />
    </Routes>
  </BrowserRouter>
)