import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import LandingPage from './pages/LandingPage';
import Dashboard from './pages/Dashboard';
import GoalTracker from './pages/GoalTracker';
import SmartLogging from './pages/SmartLogging';
import AICoaching from './pages/AICoaching';
import TopAppBar from './components/TopAppBar';
import { AuthProvider } from './contexts/AuthContext';
import './index.css';

function App() {
  return (
    <AuthProvider>
      <Router>
        <TopAppBar />
        <main id="main-content" tabIndex={-1} style={{ flex: 1 }}>
        <Routes>
          <Route path="/" element={<LandingPage />} />
          <Route path="/dashboard" element={<Dashboard />} />
          <Route path="/tracker" element={<GoalTracker />} />
          <Route path="/log" element={<SmartLogging />} />
          <Route path="/chat" element={<AICoaching />} />
        </Routes>
        </main>
      </Router>
    </AuthProvider>
  );
}

export default App;
