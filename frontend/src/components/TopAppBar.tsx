import React from 'react';
import { Link, useLocation } from 'react-router-dom';
import { Leaf, LayoutDashboard, Target, Camera, MessageSquare } from 'lucide-react';

const TopAppBar: React.FC = () => {
  const location = useLocation();

  const navItems = [
    { path: '/dashboard', label: 'Dashboard', icon: <LayoutDashboard size={20} /> },
    { path: '/tracker', label: 'Action Plan', icon: <Target size={20} /> },
    { path: '/log', label: 'Log Footprint', icon: <Camera size={20} /> },
    { path: '/chat', label: 'AI Coach', icon: <MessageSquare size={20} /> },
  ];

  return (
    <header style={styles.header} role="banner">
      <div style={styles.container}>
        <div style={styles.logoContainer}>
          <Leaf color="var(--color-primary)" size={28} aria-hidden="true" />
          <span style={styles.logoText} aria-label="CarbonMind AI home">CarbonMind AI</span>
        </div>

        <nav style={styles.nav} aria-label="Main navigation">
          {navItems.map((item) => (
            <Link 
              key={item.path} 
              to={item.path} 
              style={{
                ...styles.navLink,
                ...(location.pathname === item.path ? styles.activeNavLink : {})
              }}
              aria-current={location.pathname === item.path ? 'page' : undefined}
              aria-label={item.label}
            >
              <span aria-hidden="true">{item.icon}</span>
              <span style={styles.navText}>{item.label}</span>
            </Link>
          ))}
        </nav>
        
        <div style={styles.profile} aria-label="User profile">
          <div style={styles.avatar} role="img" aria-label="User avatar">U</div>
        </div>
      </div>
    </header>
  );
};

const styles = {
  header: {
    backgroundColor: 'var(--color-surface)',
    borderBottom: '1px solid var(--color-surface-dim)',
    padding: '0 var(--spacing-gutter)',
    position: 'sticky' as const,
    top: 0,
    zIndex: 100,
  },
  container: {
    maxWidth: 'var(--spacing-container-max)',
    margin: '0 auto',
    height: '64px',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'space-between',
  },
  logoContainer: {
    display: 'flex',
    alignItems: 'center',
    gap: 'var(--spacing-base)',
  },
  logoText: {
    fontFamily: 'var(--font-family-display)',
    fontSize: '20px',
    fontWeight: 600,
    color: 'var(--color-primary-container)',
  },
  nav: {
    display: 'flex',
    gap: 'var(--spacing-gutter)',
  },
  navLink: {
    display: 'flex',
    alignItems: 'center',
    gap: '8px',
    color: 'var(--color-on-surface-variant)',
    fontFamily: 'var(--font-family-body)',
    fontSize: '14px',
    fontWeight: 500,
    padding: '8px 12px',
    borderRadius: 'var(--radius-md)',
    transition: 'all 0.2s',
  },
  activeNavLink: {
    backgroundColor: 'var(--color-primary-container)',
    color: 'var(--color-on-primary)',
  },
  navText: {
    display: 'inline-block',
  },
  profile: {
    display: 'flex',
    alignItems: 'center',
  },
  avatar: {
    width: '36px',
    height: '36px',
    borderRadius: 'var(--radius-full)',
    backgroundColor: 'var(--color-secondary-container)',
    color: 'var(--color-on-secondary-container)',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
    fontWeight: 600,
    fontFamily: 'var(--font-family-display)',
  }
};

export default TopAppBar;
