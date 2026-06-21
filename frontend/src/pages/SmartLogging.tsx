import React, { useState, useRef, useEffect } from 'react';
import { UploadCloud, Map, Sparkles, Navigation, Search, Car, Loader2, CheckCircle2 } from 'lucide-react';
import { api } from '../services/api';

// ── Types ─────────────────────────────────────────────────────────────────────

interface RecentLog {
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

interface VisionResult {
  extracted_value: number;
  unit: string;
  confidence: string;
  type: string;
}

interface DistanceResult {
  distance_km: number;
  duration_mins: number;
  origin_address: string;
  destination_address: string;
}

const SmartLogging: React.FC = () => {
  const [origin, setOrigin] = useState('');
  const [destination, setDestination] = useState('');
  const [distanceInfo, setDistanceInfo] = useState<DistanceResult | null>(null);
  const [loadingMap, setLoadingMap] = useState(false);
  const [mapError, setMapError] = useState<string | null>(null);
  
  const [uploading, setUploading] = useState(false);
  const [visionResult, setVisionResult] = useState<VisionResult | null>(null);
  const [uploadError, setUploadError] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const [recentLogs, setRecentLogs] = useState<RecentLog[]>([]);
  const [logsLoading, setLogsLoading] = useState(true);

  useEffect(() => {
    const fetchRecent = async () => {
      try {
        const data = await api.get('/api/carbon/history?limit=5');
        setRecentLogs((data as RecentLog[]).reverse());
      } catch {
        // Non-critical — silently fail
      } finally {
        setLogsLoading(false);
      }
    };
    fetchRecent();
  }, []);

  const handleFileUpload = async (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (!file) return;

    setUploading(true);
    setVisionResult(null);
    setUploadError(null);
    const formData = new FormData();
    formData.append('file', file);

    try {
      const result = await api.post('/api/vision/parse-document', formData);
      setVisionResult(result as VisionResult);
    } catch (err) {
      console.error(err);
      setUploadError('Failed to parse document. Please enter the value manually.');
    } finally {
      setUploading(false);
    }
  };

  const handleCalculateDistance = async () => {
    if (!origin || !destination) return;
    setLoadingMap(true);
    setDistanceInfo(null);
    setMapError(null);
    try {
      const result = await api.get(`/api/maps/distance?origin=${encodeURIComponent(origin)}&destination=${encodeURIComponent(destination)}`);
      setDistanceInfo(result as DistanceResult);
    } catch (err) {
      console.error(err);
      setMapError('Failed to calculate distance. Please check the addresses and try again.');
    } finally {
      setLoadingMap(false);
    }
  };
  return (
    <div style={styles.page}>
      <div className="container" style={styles.container}>
        
        {/* Header Section */}
        <header style={styles.header}>
          <h1 className="text-headline-lg">Log Your Footprint</h1>
          <p className="text-body-lg" style={{ color: 'var(--color-on-surface-variant)' }}>
            Upload a bill, enter a commute, or log a meal.
          </p>
        </header>

        <div style={styles.grid}>
          {/* Smart Upload Card */}
          <div style={styles.card}>
            <div style={styles.cardHeader}>
              <h2 className="text-headline-md">Smart Upload</h2>
              <div style={styles.aiBadge}>
                <Sparkles size={14} color="var(--color-primary)" />
                <span className="text-label-sm" style={{ color: 'var(--color-primary)' }}>Powered by Gemini Vision</span>
              </div>
            </div>
            
            <div style={styles.dropZone} onClick={() => fileInputRef.current?.click()}>
                  {uploading ? (
                <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '16px' }}>
                  <Loader2 className="animate-spin" size={48} color="var(--color-primary)" aria-hidden="true" />
                  <p className="text-body-lg" aria-live="polite" aria-busy="true">Analyzing document...</p>
                </div>
              ) : visionResult ? (
                <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '8px' }}>
                  <CheckCircle2 color="var(--color-primary)" size={48} aria-hidden="true" />
                  <p className="text-headline-md" style={{ color: 'var(--color-primary)' }} aria-live="polite">
                    Found: {visionResult.extracted_value} {visionResult.unit}
                  </p>
                  <p className="text-label-md" style={{ color: 'var(--color-on-surface-variant)' }}>
                    Type: {visionResult.type} | Confidence: {visionResult.confidence}
                  </p>
                  <button
                    id="log-to-footprint-btn"
                    style={{...styles.primaryButton, marginTop: '16px'}}
                    aria-label="Use extracted value to log carbon footprint"
                  >
                    Log to Footprint
                  </button>
                </div>
              ) : uploadError ? (
                <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '8px' }}>
                  <p role="alert" style={{ color: 'var(--color-error)', textAlign: 'center' }}>{uploadError}</p>
                  <button
                    id="retry-upload-btn"
                    style={styles.primaryButton}
                    onClick={() => { setUploadError(null); fileInputRef.current?.click(); }}
                    aria-label="Retry document upload"
                  >
                    Try Again
                  </button>
                </div>
              ) : (
                <>
                  <UploadCloud size={48} color="var(--color-outline)" style={{ marginBottom: '16px' }} aria-hidden="true" />
                  <p className="text-body-lg" style={{ color: 'var(--color-on-surface)', marginBottom: '8px' }}>
                    Click to upload utility bills or travel receipts
                  </p>
                  <p className="text-body-md" style={{ color: 'var(--color-outline)', marginBottom: '24px' }}>
                    JPG, PNG, WEBP up to 10 MB
                  </p>
                  <input 
                    type="file" 
                    ref={fileInputRef} 
                    style={{ display: 'none' }} 
                    accept="image/*"
                    aria-label="Upload bill or receipt image"
                    onChange={handleFileUpload}
                  />
                  <button
                    id="browse-files-btn"
                    style={styles.primaryButton}
                    aria-label="Browse and select a file to upload"
                  >
                    Browse Files
                  </button>
                </>
              )}
            </div>
          </div>

          {/* Commute Map Card */}
          <div style={styles.card}>
            <h2 className="text-headline-md" style={{ marginBottom: '24px' }}>Commute Map</h2>
            
            <div style={styles.inputGroup}>
              <div style={styles.inputWrapper}>
                <Navigation size={18} color="var(--color-outline)" style={styles.inputIcon} />
                <input type="text" placeholder="Start Location" value={origin} onChange={(e) => setOrigin(e.target.value)} style={styles.input} />
              </div>
              <div style={styles.inputWrapper}>
                <MapPinIcon />
                <input type="text" placeholder="End Location" value={destination} onChange={(e) => setDestination(e.target.value)} style={styles.input} />
              </div>
            </div>

            <div style={styles.mapPlaceholder} aria-live="polite">
              {loadingMap ? (
                <Loader2 className="animate-spin" size={48} color="var(--color-primary)" aria-hidden="true" />
              ) : distanceInfo ? (
                <div style={{ textAlign: 'center' }}>
                  <h3 className="text-headline-md" style={{ color: 'var(--color-primary-container)' }}>
                    {distanceInfo.distance_km} km
                  </h3>
                  <p className="text-body-md">({distanceInfo.duration_mins} mins driving)</p>
                  <p className="text-label-sm" style={{ marginTop: '8px', opacity: 0.7 }}>
                    From: {distanceInfo.origin_address}<br/>To: {distanceInfo.destination_address}
                  </p>
                </div>
              ) : mapError ? (
                <p role="alert" style={{ color: 'var(--color-error)', padding: '16px', textAlign: 'center' }}>{mapError}</p>
              ) : (
                <>
                  <Map size={48} color="var(--color-outline-variant)" aria-hidden="true" />
                  <p className="text-label-md" style={{ color: 'var(--color-outline)', marginTop: '12px' }}>Enter locations above to calculate distance</p>
                </>
              )}
            </div>

            <button style={{ ...styles.primaryButton, width: '100%', marginTop: '24px' }} onClick={handleCalculateDistance} disabled={loadingMap}>
              {loadingMap ? 'Calculating...' : 'Calculate Distance'}
            </button>
          </div>
        </div>

        {/* Recent Logs Section */}
        <section style={styles.recentSection} aria-labelledby="recent-logs-title">
          <h2 id="recent-logs-title" className="text-headline-md" style={{ marginBottom: '16px' }}>Recent Logs</h2>
          {logsLoading ? (
            <p aria-live="polite" aria-busy="true">Loading recent logs...</p>
          ) : recentLogs.length === 0 ? (
            <p style={{ color: 'var(--color-outline)' }}>No logs yet. Upload a bill or calculate your footprint to get started.</p>
          ) : (
            <ul style={styles.recentList} aria-label="Recent carbon footprint logs">
              {recentLogs.map((log) => (
                <li key={log.id} style={styles.recentItem}>
                  <div style={styles.recentIcon} aria-hidden="true">
                    <Car size={20} color="var(--color-primary)" />
                  </div>
                  <div style={{ flex: 1 }}>
                    <p className="text-body-md" style={{ fontWeight: 500, color: 'var(--color-on-surface)' }}>
                      {new Date(log.created_at).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' })}
                    </p>
                    <p className="text-label-sm" style={{ color: 'var(--color-on-surface-variant)' }}>
                      Score: {log.overall_score}/100
                    </p>
                  </div>
                  <div>
                    <span className="text-label-md" style={{ color: 'var(--color-primary)' }} aria-label={`${log.total_kg_co2.toFixed(1)} kg CO2`}>
                      {log.total_kg_co2.toFixed(1)} kg CO₂
                    </span>
                  </div>
                </li>
              ))}
            </ul>
          )}
          </section>

      </div>
    </div>
  );
};

// Helper component for icon
const MapPinIcon = () => <Search size={18} color="var(--color-outline)" style={styles.inputIcon} />;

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
    marginBottom: '8px',
  },
  grid: {
    display: 'grid',
    gridTemplateColumns: '1fr 1fr',
    gap: 'var(--spacing-gutter)',
  },
  card: {
    backgroundColor: 'var(--color-surface-container-lowest)',
    borderRadius: 'var(--radius-xl)',
    padding: '32px',
    boxShadow: 'var(--shadow-level-1)',
    display: 'flex',
    flexDirection: 'column' as const,
  },
  cardHeader: {
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: '24px',
  },
  aiBadge: {
    display: 'flex',
    alignItems: 'center',
    gap: '6px',
    padding: '6px 12px',
    backgroundColor: 'var(--color-primary-fixed)',
    borderRadius: 'var(--radius-full)',
  },
  dropZone: {
    flex: 1,
    border: '2px dashed var(--color-outline-variant)',
    borderRadius: 'var(--radius-lg)',
    display: 'flex',
    flexDirection: 'column' as const,
    alignItems: 'center',
    justifyContent: 'center',
    padding: '48px 24px',
    backgroundColor: 'var(--color-surface)',
    transition: 'background-color 0.2s',
    cursor: 'pointer',
  },
  primaryButton: {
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
  },
  inputGroup: {
    display: 'flex',
    flexDirection: 'column' as const,
    gap: '16px',
    marginBottom: '24px',
  },
  inputWrapper: {
    position: 'relative' as const,
    display: 'flex',
    alignItems: 'center',
  },
  inputIcon: {
    position: 'absolute' as const,
    left: '16px',
  },
  input: {
    width: '100%',
    padding: '16px 16px 16px 48px',
    backgroundColor: 'var(--color-surface-container-lowest)',
    border: '1px solid var(--color-outline-variant)',
    borderRadius: 'var(--radius-md)',
    fontFamily: 'var(--font-family-mono)',
    fontSize: '14px',
    color: 'var(--color-on-surface)',
    outline: 'none',
  },
  mapPlaceholder: {
    height: '200px',
    backgroundColor: 'var(--color-surface-dim)',
    borderRadius: 'var(--radius-lg)',
    display: 'flex',
    flexDirection: 'column' as const,
    alignItems: 'center',
    justifyContent: 'center',
  },
  recentSection: {
    marginTop: '16px',
  },
  recentList: {
    display: 'flex',
    flexDirection: 'column' as const,
    gap: '12px',
  },
  recentItem: {
    display: 'flex',
    alignItems: 'center',
    gap: '16px',
    padding: '16px 24px',
    backgroundColor: 'var(--color-surface-container-lowest)',
    borderRadius: 'var(--radius-lg)',
    boxShadow: 'var(--shadow-level-1)',
  },
  recentIcon: {
    width: '40px',
    height: '40px',
    borderRadius: 'var(--radius-md)',
    backgroundColor: 'var(--color-surface)',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
  }
};

export default SmartLogging;
