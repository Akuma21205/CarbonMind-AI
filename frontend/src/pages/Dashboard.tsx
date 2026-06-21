import React, { useEffect, useState } from 'react';
import { AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, BarChart, Bar, Cell } from 'recharts';
import { ArrowDownRight, ArrowUpRight, Leaf, Award } from 'lucide-react';
import { api } from '../services/api';

// ── Types ─────────────────────────────────────────────────────────────────────

interface UserProfile {
  id: number;
  name: string;
  email: string;
  streak_days: number;
  longest_streak: number;
}

interface CarbonHistoryEntry {
  id: number;
  total_kg_co2: number;
  overall_score: number;
  created_at: string;
  domain_scores: {
    transport: number;
    energy: number;
    food: number;
    shopping: number;
    waste: number;
  };
}

interface ChartPoint {
  name: string;
  co2: number;
}

interface CategoryDataPoint {
  name: string;
  value: number;
  fill: string;
}

const DOMAIN_COLORS: Record<string, string> = {
  transport: 'var(--color-primary)',
  energy: 'var(--color-secondary)',
  food: 'var(--color-tertiary-container)',
  shopping: '#6d9eeb',
  waste: '#e69138',
};

// ── Component ─────────────────────────────────────────────────────────────────

const Dashboard: React.FC = () => {
  const [userData, setUserData] = useState<UserProfile | null>(null);
  const [history, setHistory] = useState<CarbonHistoryEntry[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const fetchDashboardData = async () => {
      try {
        const [userRes, historyRes] = await Promise.all([
          api.get('/api/auth/me'),
          api.get('/api/carbon/history?limit=10'),
        ]);
        setUserData(userRes as UserProfile);
        // New paginated response: { items: CarbonHistoryEntry[], total_count, has_more }
        const historyItems: CarbonHistoryEntry[] = (historyRes as { items?: CarbonHistoryEntry[] }).items
          ?? (historyRes as CarbonHistoryEntry[]); // backward compat fallback
        setHistory([...historyItems].reverse()); // oldest → newest for chart
      } catch (err) {
        console.error('Failed to fetch dashboard data', err);
        setError('Failed to load dashboard data. Please refresh the page.');
      } finally {
        setLoading(false);
      }
    };

    fetchDashboardData();
  }, []);

  if (loading) {
    return (
      <div style={styles.page} role="main" aria-label="Dashboard loading">
        <div className="container" aria-live="polite" aria-busy="true">
          Loading Dashboard...
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div style={styles.page} role="main">
        <div className="container">
          <p role="alert" style={{ color: 'var(--color-error)' }}>{error}</p>
        </div>
      </div>
    );
  }

  // ── Derived data ─────────────────────────────────────────────────────────────

  const chartData: ChartPoint[] = history.map((log) => ({
    name: new Date(log.created_at).toLocaleDateString('en-IN', { weekday: 'short', day: 'numeric' }),
    co2: Math.round(log.total_kg_co2 * 10) / 10,
  }));

  const latestLog = history.length > 0 ? history[history.length - 1] : null;
  const prevLog = history.length > 1 ? history[history.length - 2] : null;
  const totalCO2 = latestLog ? latestLog.total_kg_co2 : 0;

  // Trend vs previous log
  const trendPercent = latestLog && prevLog
    ? Math.round(((latestLog.total_kg_co2 - prevLog.total_kg_co2) / prevLog.total_kg_co2) * 100)
    : null;
  const isImproving = trendPercent !== null && trendPercent < 0;

  // Build category breakdown from latest domain scores (real data)
  const categoryData: CategoryDataPoint[] = latestLog
    ? Object.entries(latestLog.domain_scores)
        .map(([domain, score]) => ({
          name: domain.charAt(0).toUpperCase() + domain.slice(1),
          value: score,
          fill: DOMAIN_COLORS[domain] || 'var(--color-primary)',
        }))
        .sort((a, b) => b.value - a.value)
    : [];

  return (
    <div style={styles.page} role="main">
      <div className="container" style={styles.container}>

        {/* Header Section */}
        <header style={styles.header}>
          <div>
            <h1 className="text-headline-lg">
              Welcome back, {userData?.name?.split(' ')[0] || 'User'}
            </h1>
            <p className="text-body-lg" style={{ color: 'var(--color-on-surface-variant)' }}>
              {latestLog
                ? `Your latest footprint: ${totalCO2.toFixed(1)} kg CO₂`
                : 'Log your first footprint to see your dashboard.'}
            </p>
          </div>
          <button
            id="log-impact-btn"
            style={styles.primaryButton}
            onClick={() => window.location.href = '/log'}
            aria-label="Log today's carbon impact"
          >
            <Leaf size={18} aria-hidden="true" />
            Log Today's Impact
          </button>
        </header>

        <div style={styles.grid} role="region" aria-label="Carbon footprint charts">
          {/* Main Chart Card */}
          <div style={{ ...styles.card, gridColumn: 'span 8' }} aria-labelledby="chart-title">
            <div style={styles.cardHeader}>
              <h2 id="chart-title" className="text-headline-md">Footprint History</h2>
              {trendPercent !== null && (
                <div
                  style={{
                    ...styles.trendBadge,
                    backgroundColor: isImproving
                      ? 'var(--color-secondary-container)'
                      : 'var(--color-error-container)',
                  }}
                  aria-label={`${Math.abs(trendPercent)}% ${isImproving ? 'improvement' : 'increase'} vs previous log`}
                >
                  {isImproving
                    ? <ArrowDownRight size={16} aria-hidden="true" />
                    : <ArrowUpRight size={16} aria-hidden="true" />}
                  <span className="text-label-md">
                    {Math.abs(trendPercent)}% vs last log
                  </span>
                </div>
              )}
            </div>
            <div style={{ height: '300px', marginTop: '24px' }}>
              {chartData.length > 0 ? (
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={chartData} aria-label="Carbon footprint over time area chart">
                    <defs>
                      <linearGradient id="colorCo2" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="5%" stopColor="var(--color-primary-fixed)" stopOpacity={0.8}/>
                        <stop offset="95%" stopColor="var(--color-primary-fixed)" stopOpacity={0}/>
                      </linearGradient>
                    </defs>
                    <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="var(--color-outline-variant)" />
                    <XAxis dataKey="name" axisLine={false} tickLine={false} tick={{ fill: 'var(--color-on-surface-variant)', fontSize: 12 }} dy={10} />
                    <YAxis axisLine={false} tickLine={false} tick={{ fill: 'var(--color-on-surface-variant)', fontSize: 12 }} dx={-10} unit=" kg" />
                    <Tooltip
                      contentStyle={{ borderRadius: '8px', border: 'none', boxShadow: 'var(--shadow-level-2)' }}
                      itemStyle={{ color: 'var(--color-primary)' }}
                      formatter={(value: unknown) => [`${Number(value).toFixed(1)} kg CO₂`, 'Footprint']}
                    />
                    <Area type="monotone" dataKey="co2" stroke="var(--color-primary)" strokeWidth={3} fillOpacity={1} fill="url(#colorCo2)" />
                  </AreaChart>
                </ResponsiveContainer>
              ) : (
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', height: '100%', color: 'var(--color-outline)' }}>
                  <p>No carbon logs yet. Start by logging your impact!</p>
                </div>
              )}
            </div>
          </div>

          {/* Category Breakdown Card */}
          <div style={{ ...styles.card, gridColumn: 'span 4' }} aria-labelledby="breakdown-title">
            <h2 id="breakdown-title" className="text-headline-md" style={{ marginBottom: '24px' }}>
              Domain Scores
            </h2>
            {categoryData.length > 0 ? (
              <>
                <div style={{ height: '200px' }}>
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={categoryData} layout="vertical" margin={{ left: 20 }} aria-label="Domain score bar chart">
                      <CartesianGrid strokeDasharray="3 3" horizontal={false} stroke="var(--color-outline-variant)" />
                      <XAxis type="number" hide domain={[0, 100]} />
                      <YAxis dataKey="name" type="category" axisLine={false} tickLine={false} tick={{ fontSize: 12 }} />
                      <Tooltip
                        cursor={{ fill: 'transparent' }}
                        formatter={(value: unknown) => [`${value}/100`, 'Score']}
                      />
                      <Bar dataKey="value" radius={[0, 4, 4, 0]} barSize={20}>
                        {categoryData.map((entry) => (
                          <Cell key={entry.name} fill={entry.fill} />
                        ))}
                      </Bar>
                    </BarChart>
                  </ResponsiveContainer>
                </div>
                <ul style={styles.legendContainer} aria-label="Domain score legend">
                  {categoryData.map((item) => (
                    <li key={item.name} style={styles.legendItem}>
                      <span
                        style={{ ...styles.legendDot, backgroundColor: item.fill }}
                        aria-hidden="true"
                      />
                      <span className="text-label-md">
                        {item.name}: {item.value}/100
                      </span>
                    </li>
                  ))}
                </ul>
              </>
            ) : (
              <p style={{ color: 'var(--color-outline)' }}>Log your footprint to see domain scores.</p>
            )}
          </div>

          {/* Streaks & Badges */}
          <div style={{ ...styles.card, gridColumn: 'span 4' }} aria-labelledby="streak-title">
            <div style={styles.iconCircle} aria-hidden="true">
              <Award size={24} color="var(--color-on-secondary-container)" />
            </div>
            <h3 id="streak-title" className="text-headline-md" style={{ marginTop: '16px' }}>
              {userData?.streak_days || 0}-Day Streak!
            </h3>
            <p className="text-body-md" style={{ color: 'var(--color-on-surface-variant)', marginTop: '8px' }}>
              Your longest streak is <strong>{userData?.longest_streak || 0}</strong> days. Keep it going!
            </p>
          </div>

          {/* Quick Action */}
          <div
            style={{ ...styles.card, gridColumn: 'span 8', backgroundColor: 'var(--color-secondary-container)' }}
            aria-labelledby="action-title"
          >
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', height: '100%' }}>
              <div>
                <h3 id="action-title" className="text-headline-md" style={{ color: 'var(--color-on-secondary-container)' }}>
                  Ready to build your action plan?
                </h3>
                <p className="text-body-md" style={{ color: 'var(--color-on-secondary-container)', opacity: 0.8, marginTop: '8px' }}>
                  Let CarbonMind AI generate a personalized 4-week CO₂ reduction plan for you.
                </p>
              </div>
              <button
                id="view-plan-btn"
                style={{ ...styles.primaryButton, backgroundColor: 'var(--color-on-secondary-container)', color: 'var(--color-secondary-container)' }}
                onClick={() => window.location.href = '/tracker'}
                aria-label="Navigate to goal tracker and action plan"
              >
                View Action Plan
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

// ── Styles ────────────────────────────────────────────────────────────────────

const styles = {
  page: {
    padding: '48px 0',
  },
  container: {
    display: 'flex',
    flexDirection: 'column' as const,
    gap: '32px',
  },
  header: {
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'center',
  },
  primaryButton: {
    display: 'flex',
    alignItems: 'center',
    gap: '8px',
    padding: '12px 24px',
    backgroundColor: 'var(--color-primary)',
    color: 'var(--color-on-primary)',
    borderRadius: 'var(--radius-lg)',
    fontFamily: 'var(--font-family-body)',
    fontSize: '16px',
    fontWeight: 500,
    border: 'none',
    boxShadow: 'var(--shadow-level-1)',
    cursor: 'pointer',
    transition: 'transform 0.2s, opacity 0.2s',
  },
  grid: {
    display: 'grid',
    gridTemplateColumns: 'repeat(12, 1fr)',
    gap: 'var(--spacing-gutter)',
  },
  card: {
    backgroundColor: 'var(--color-surface-container-lowest)',
    borderRadius: 'var(--radius-xl)',
    padding: '32px',
    boxShadow: 'var(--shadow-level-1)',
  },
  cardHeader: {
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'center',
  },
  trendBadge: {
    display: 'flex',
    alignItems: 'center',
    gap: '4px',
    padding: '4px 12px',
    borderRadius: 'var(--radius-full)',
    color: 'var(--color-on-secondary-container)',
  },
  legendContainer: {
    display: 'flex',
    flexDirection: 'column' as const,
    gap: '8px',
    marginTop: '16px',
    listStyle: 'none',
    padding: 0,
  },
  legendItem: {
    display: 'flex',
    alignItems: 'center',
    gap: '8px',
  },
  legendDot: {
    width: '10px',
    height: '10px',
    borderRadius: '50%',
    flexShrink: 0,
  },
  iconCircle: {
    width: '48px',
    height: '48px',
    borderRadius: 'var(--radius-full)',
    backgroundColor: 'var(--color-secondary)',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
  },
};

export default Dashboard;
