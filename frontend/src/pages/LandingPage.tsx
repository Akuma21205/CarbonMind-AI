import React, { useEffect, useState } from 'react';
import { useNavigate, Navigate } from 'react-router-dom';
import { Leaf, BarChart2, Brain, Target } from 'lucide-react';
import { useAuth } from '../contexts/AuthContext';
import './LandingPage.css';

const LandingPage: React.FC = () => {
  const navigate = useNavigate();
  const { signInWithGoogle, currentUser } = useAuth();
  const [scrolled, setScrolled] = useState(false);

  useEffect(() => {
    const handleScroll = () => {
      setScrolled(window.scrollY > 20);
    };
    window.addEventListener('scroll', handleScroll);
    return () => window.removeEventListener('scroll', handleScroll);
  }, []);

  if (currentUser) {
    return <Navigate to="/dashboard" replace />;
  }

  const handleLogin = async () => {
    try {
      await signInWithGoogle();
      navigate('/dashboard');
    } catch (error) {
      console.error("Login failed", error);
    }
  };

  return (
    <div className="lp-container">
      {/* Header */}
      <header className={`lp-header ${scrolled ? 'scrolled' : ''}`}>
        <div className="lp-header-content">
          <div className="lp-logo-group">
            <Leaf color="var(--color-primary)" size={28} />
            <span className="lp-logo-text">CarbonMind AI</span>
          </div>
          <nav className="lp-nav">
            <a href="#features">Features</a>
            <a href="#about">About</a>
          </nav>
          <div>
            <button className="lp-btn-primary lp-btn-sm" onClick={handleLogin}>
              <img 
                src="https://upload.wikimedia.org/wikipedia/commons/5/53/Google_%22G%22_Logo.svg" 
                alt="Google" 
                style={{ width: '16px', height: '16px' }}
              />
              Sign In
            </button>
          </div>
        </div>
      </header>

      <main>
        {/* Hero Section */}
        <section className="lp-hero">
          <div className="lp-hero-content">
            <h1 className="lp-hero-title">
              Track your Carbon Footprint. <span>Empower your future.</span>
            </h1>
            <p className="lp-hero-subtitle">
              Harness the power of AI to understand your environmental impact and receive personalized coaching for a sustainable lifestyle.
            </p>
            <div className="lp-hero-actions">
              <button className="lp-btn-primary lp-btn-lg" onClick={handleLogin}>
                <img 
                  src="https://upload.wikimedia.org/wikipedia/commons/5/53/Google_%22G%22_Logo.svg" 
                  alt="Google" 
                  style={{ width: '24px', height: '24px' }}
                />
                Get Started
              </button>
            </div>
          </div>
          <div className="lp-hero-image-wrapper">
            <img 
              src="https://images.unsplash.com/photo-1542273917363-3b1817f69a2d?auto=format&fit=crop&q=80&w=1200" 
              alt="Sustainable Tech" 
              className="lp-hero-image" 
            />
          </div>
        </section>

        {/* Features Section */}
        <section id="features" className="lp-features-section">
          <div className="lp-features-container">
            <div className="lp-features-header">
              <h2 className="lp-features-title">Why Choose CarbonMind?</h2>
              <div className="lp-features-divider"></div>
            </div>
            <div className="lp-features-grid">
              {/* Feature 1 */}
              <div className="lp-feature-card">
                <div className="lp-feature-icon-wrapper">
                  <BarChart2 className="lp-feature-icon" size={24} />
                </div>
                <h3 className="lp-feature-card-title">Smart Logging</h3>
                <p className="lp-feature-card-desc">
                  Automatically track your emissions from bills, commutes, and daily habits with high-precision AI algorithms that learn your routine.
                </p>
              </div>
              
              {/* Feature 2 */}
              <div className="lp-feature-card">
                <div className="lp-feature-icon-wrapper">
                  <Brain className="lp-feature-icon" size={24} />
                </div>
                <h3 className="lp-feature-card-title">AI Coaching</h3>
                <p className="lp-feature-card-desc">
                  Get personalized, real-time advice on how to reduce your footprint based on your specific lifestyle data and environmental goals.
                </p>
              </div>

              {/* Feature 3 */}
              <div className="lp-feature-card">
                <div className="lp-feature-icon-wrapper">
                  <Target className="lp-feature-icon" size={24} />
                </div>
                <h3 className="lp-feature-card-title">Goal Tracking</h3>
                <p className="lp-feature-card-desc">
                  Set sustainability targets and visualize your progress with intuitive dashboards and milestone tracking that keeps you motivated.
                </p>
              </div>
            </div>
          </div>
        </section>

        {/* CTA Section */}
        <section className="lp-cta-section">
          <div className="lp-cta-container">
            <div className="lp-cta-bg">
              <div className="lp-cta-circle-1"></div>
              <div className="lp-cta-circle-2"></div>
            </div>
            <h2 className="lp-cta-title">Ready to make a difference?</h2>
            <p className="lp-cta-desc">
              Join thousands of eco-conscious individuals and organizations using CarbonMind AI to create a greener future today.
            </p>
            <button className="lp-btn-cta" onClick={handleLogin}>
              <img 
                src="https://upload.wikimedia.org/wikipedia/commons/5/53/Google_%22G%22_Logo.svg" 
                alt="Google" 
                style={{ width: '20px', height: '20px' }}
              />
              Create Your Free Account
            </button>
          </div>
        </section>
      </main>

      {/* Footer */}
      <footer className="lp-footer">
        <div className="lp-footer-container">
          <div className="lp-logo-group">
            <Leaf color="var(--color-primary)" size={20} />
            <span className="lp-logo-text" style={{ fontSize: '18px' }}>CarbonMind AI</span>
          </div>
          <p className="lp-footer-copyright">
            © 2024 CarbonMind AI. All rights reserved.
          </p>
          <div className="lp-footer-links">
            <a href="#">Privacy Policy</a>
            <a href="#">Terms of Service</a>
          </div>
        </div>
      </footer>
    </div>
  );
};

export default LandingPage;
