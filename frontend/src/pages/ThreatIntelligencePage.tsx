import React, { useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Activity,
  AlertTriangle,
  Cpu,
  Flag,
  Network,
  ShieldAlert,
  ShieldCheck,
} from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import api from '../services/api';
import type { CampaignCluster } from '../types';

interface GraphNode {
  id: string;
  node_type: string;
  label: string;
  category?: string;
  modality?: string;
  is_demo_synthetic?: boolean;
}

interface GraphEdge {
  source: string;
  target: string;
  type: string;
  evidence?: string;
}

interface ThreatIntelResponse {
  include_demo: boolean;
  total_reports: number;
  total_clusters: number;
  category_distribution: { category: string; count: number }[];
  clusters: CampaignCluster[];
  reports: {
    id: number;
    report_uid: string;
    modality: string;
    scam_category: string;
    masked_summary: string;
    moderation_status: string;
    is_demo_synthetic: boolean;
    created_at?: string;
  }[];
  graph: {
    nodes: GraphNode[];
    edges: GraphEdge[];
  };
}

const NODE_COLORS: Record<string, string> = {
  cluster: '#6366F1',
  report: '#06B6D4',
  entity: '#F59E0B',
};

export const ThreatIntelligencePage: React.FC = () => {
  const [data, setData] = useState<ThreatIntelResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [selectedCluster, setSelectedCluster] = useState<CampaignCluster | null>(null);
  const [selectedNodeId, setSelectedNodeId] = useState<string | null>(null);

  const loadData = async () => {
    setLoading(true);
    setError('');
    try {
      const res = await api.get<ThreatIntelResponse>('/threat-intelligence/campaigns', {
        params: { include_demo: false },
      });
      setData(res.data);
      if (res.data.clusters.length > 0) {
        setSelectedCluster(res.data.clusters[0]);
      } else {
        setSelectedCluster(null);
      }
    } catch {
      setError('Failed to load Threat Intelligence campaign data.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  // Compute deterministic coordinates for SVG campaign network visualization
  const positionedGraph = useMemo(() => {
    if (!data?.graph?.nodes?.length) {
      return { nodes: [], edges: [] };
    }
    const width = 760;
    const height = 400;
    const cx = width / 2;
    const cy = height / 2;

    const clusters = data.graph.nodes.filter((n) => n.node_type === 'cluster');
    const reports = data.graph.nodes.filter((n) => n.node_type === 'report');
    const entities = data.graph.nodes.filter((n) => n.node_type !== 'cluster' && n.node_type !== 'report');

    const coords = new Map<string, { x: number; y: number; node: GraphNode }>();

    clusters.forEach((n, i) => {
      const angle = (2 * Math.PI * i) / Math.max(1, clusters.length) - Math.PI / 2;
      const r = clusters.length === 1 ? 0 : 75;
      coords.set(n.id, { x: cx + r * Math.cos(angle), y: cy + r * Math.sin(angle), node: n });
    });

    reports.forEach((n, i) => {
      const angle = (2 * Math.PI * i) / Math.max(1, reports.length);
      coords.set(n.id, { x: cx + 150 * Math.cos(angle), y: cy + 125 * Math.sin(angle), node: n });
    });

    entities.forEach((n, i) => {
      const angle = (2 * Math.PI * i) / Math.max(1, entities.length) + 0.35;
      coords.set(n.id, { x: cx + 275 * Math.cos(angle), y: cy + 165 * Math.sin(angle), node: n });
    });

    return {
      nodes: Array.from(coords.values()),
      edges: data.graph.edges
        .map((e) => ({
          ...e,
          from: coords.get(e.source),
          to: coords.get(e.target),
        }))
        .filter((e) => e.from && e.to),
    };
  }, [data]);

  const activeModalitiesCount = useMemo(() => {
    if (!data?.reports?.length) return 0;
    return new Set(data.reports.map((r) => r.modality)).size;
  }, [data]);

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-6">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-[#6366F1]/15 text-[#6366F1] dark:text-[#06B6D4] text-xs font-bold mb-2">
            <Network className="w-3.5 h-3.5" />
            NetworkX Campaign Correlation Engine
          </div>
          <h1 className="text-3xl font-extrabold text-slate-900 dark:text-white">
            Threat Intelligence & Scam Campaigns
          </h1>
          <p className="text-sm text-slate-600 dark:text-slate-400 mt-1">
            Cross-modal correlation of reported scams across SMS, images, videos, URLs, audio, and QR codes using privacy-preserving masked fingerprints.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <Link
            to="/models"
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl border border-slate-300 dark:border-slate-700 text-xs font-bold text-slate-700 dark:text-slate-200 hover:border-[#6366F1]"
          >
            <Cpu className="w-3.5 h-3.5 text-[#06B6D4]" />
            Model Registry
          </Link>
          <Link
            to="/report-scam"
            className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-[#6366F1] hover:bg-[#4F46E5] text-white text-xs font-bold"
          >
            <Flag className="w-3.5 h-3.5" />
            Report Scam
          </Link>
        </div>
      </div>

      {error && (
        <div className="p-4 rounded-xl bg-red-500/10 border border-red-500/30 text-sm text-red-500">
          {error}
        </div>
      )}

      {/* Stats */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="bg-white dark:bg-[#172033] rounded-2xl p-5 border border-slate-200 dark:border-slate-700/80">
          <p className="text-xs font-bold uppercase text-slate-500 dark:text-slate-400">Indexed Reports</p>
          <p className="text-2xl font-extrabold text-slate-900 dark:text-white mt-1">
            {loading ? '...' : data?.total_reports ?? 0}
          </p>
        </div>
        <div className="bg-white dark:bg-[#172033] rounded-2xl p-5 border border-slate-200 dark:border-slate-700/80">
          <p className="text-xs font-bold uppercase text-slate-500 dark:text-slate-400">Correlated Clusters</p>
          <p className="text-2xl font-extrabold text-[#6366F1] dark:text-[#06B6D4] mt-1">
            {loading ? '...' : data?.total_clusters ?? 0}
          </p>
        </div>
        <div className="bg-white dark:bg-[#172033] rounded-2xl p-5 border border-slate-200 dark:border-slate-700/80">
          <p className="text-xs font-bold uppercase text-slate-500 dark:text-slate-400">Modalities Linked</p>
          <p className="text-2xl font-extrabold text-slate-900 dark:text-white mt-1">
            {loading ? '...' : activeModalitiesCount}
          </p>
        </div>
        <div className="bg-white dark:bg-[#172033] rounded-2xl p-5 border border-slate-200 dark:border-slate-700/80">
          <p className="text-xs font-bold uppercase text-slate-500 dark:text-slate-400">Top Category</p>
          <p className="text-base font-extrabold text-amber-500 mt-2 truncate">
            {loading ? '...' : data?.category_distribution?.[0]?.category || 'No verified incidents'}
          </p>
        </div>
      </div>

      {/* Interactive Network Graph + Cluster Inspector */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 bg-white dark:bg-[#172033] rounded-2xl p-5 border border-slate-200 dark:border-slate-700/80">
          <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
            <h2 className="text-lg font-bold text-slate-900 dark:text-white flex items-center gap-2">
              <Activity className="w-5 h-5 text-[#6366F1]" />
              Cross-Modal Campaign Graph
            </h2>
            <div className="flex items-center gap-3 text-xs text-slate-500 dark:text-slate-400">
              <span className="inline-flex items-center gap-1">
                <span className="w-2.5 h-2.5 rounded-full bg-[#6366F1]" /> Cluster
              </span>
              <span className="inline-flex items-center gap-1">
                <span className="w-2.5 h-2.5 rounded-full bg-[#06B6D4]" /> Report
              </span>
              <span className="inline-flex items-center gap-1">
                <span className="w-2.5 h-2.5 rounded-full bg-[#F59E0B]" /> Masked Indicator
              </span>
            </div>
          </div>

          {positionedGraph.nodes.length === 0 ? (
            <div className="h-[340px] flex flex-col items-center justify-center text-sm text-slate-500 dark:text-slate-400 border border-dashed border-slate-300 dark:border-slate-700 rounded-xl p-4 text-center">
              No correlated campaign clusters in the database yet. Submit scam reports with threat-intelligence consent to build live campaign correlation graphs.
            </div>
          ) : (
            <div className="overflow-x-auto bg-[#080D19] rounded-xl border border-slate-800 p-2">
              <svg viewBox="0 0 760 400" className="w-full h-[360px]">
                {positionedGraph.edges.map((edge, idx) => (
                  <line
                    key={`edge-${idx}`}
                    x1={edge.from!.x}
                    y1={edge.from!.y}
                    x2={edge.to!.x}
                    y2={edge.to!.y}
                    stroke="#334155"
                    strokeWidth={1.5}
                    strokeDasharray={edge.type === 'SEMANTIC_SIMILARITY' ? '4 3' : undefined}
                  />
                ))}
                {positionedGraph.nodes.map(({ x, y, node }) => {
                  const fill = NODE_COLORS[node.node_type] || '#94A3B8';
                  const isSelected = selectedNodeId === node.id;
                  const r = node.node_type === 'cluster' ? 18 : node.node_type === 'report' ? 12 : 10;
                  return (
                    <g
                      key={node.id}
                      onClick={() => {
                        setSelectedNodeId(node.id);
                        if (node.node_type === 'cluster' && data?.clusters) {
                          const match = data.clusters.find((c) => c.cluster_uid === node.id || c.title === node.label);
                          if (match) setSelectedCluster(match);
                        }
                      }}
                      className="cursor-pointer"
                    >
                      <circle
                        cx={x}
                        cy={y}
                        r={isSelected ? r + 3 : r}
                        fill={fill}
                        stroke={isSelected ? '#F8FAFC' : '#080D19'}
                        strokeWidth={isSelected ? 2.5 : 1.5}
                      />
                      <text
                        x={x}
                        y={y + r + 13}
                        textAnchor="middle"
                        fill="#CBD5E1"
                        fontSize="10"
                        fontWeight="600"
                      >
                        {node.label.length > 22 ? `${node.label.slice(0, 20)}..` : node.label}
                      </text>
                    </g>
                  );
                })}
              </svg>
            </div>
          )}
        </div>

        {/* Selected Cluster Detail */}
        <div className="bg-white dark:bg-[#172033] rounded-2xl p-5 border border-slate-200 dark:border-slate-700/80 space-y-4">
          <h2 className="text-lg font-bold text-slate-900 dark:text-white flex items-center gap-2">
            <ShieldAlert className="w-5 h-5 text-amber-500" />
            Campaign Cluster Details
          </h2>

          {selectedCluster ? (
            <div className="space-y-3 text-sm">
              <div className="flex flex-wrap items-center gap-2">
                <span className="px-2 py-0.5 rounded bg-[#6366F1]/15 text-[#6366F1] dark:text-[#06B6D4] font-mono text-xs font-bold">
                  {selectedCluster.cluster_uid}
                </span>
                <span className="px-2 py-0.5 rounded bg-amber-500/15 text-amber-500 text-xs font-bold">
                  {selectedCluster.correlation_strength} Correlation
                </span>
              </div>

              <div>
                <h3 className="font-bold text-slate-900 dark:text-white text-base">
                  {selectedCluster.title}
                </h3>
                <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
                  Category: {selectedCluster.campaign_category} • {selectedCluster.report_count} linked reports • Status:{' '}
                  {selectedCluster.verification_status}
                </p>
              </div>

              <p className="text-xs text-slate-700 dark:text-slate-300 leading-relaxed">
                {selectedCluster.summary}
              </p>

              <div>
                <p className="text-xs font-bold uppercase text-slate-500 dark:text-slate-400 mb-1">
                  Modalities Involved
                </p>
                <div className="flex flex-wrap gap-1.5">
                  {selectedCluster.modalities.map((m) => (
                    <span
                      key={m}
                      className="px-2 py-0.5 rounded bg-slate-100 dark:bg-slate-800 text-xs font-semibold uppercase text-slate-700 dark:text-slate-200"
                    >
                      {m}
                    </span>
                  ))}
                </div>
              </div>

              <div>
                <p className="text-xs font-bold uppercase text-slate-500 dark:text-slate-400 mb-1">
                  Masked Matching Identifiers
                </p>
                <div className="space-y-1">
                  {selectedCluster.masked_identifiers.map((ident, i) => (
                    <div
                      key={i}
                      className="px-2.5 py-1 rounded bg-slate-100 dark:bg-[#080D19] font-mono text-xs text-slate-700 dark:text-cyan-300"
                    >
                      {ident}
                    </div>
                  ))}
                </div>
              </div>

              <div>
                <p className="text-xs font-bold uppercase text-slate-500 dark:text-slate-400 mb-1">
                  Recommended Precautions
                </p>
                <ul className="space-y-1 text-xs text-slate-700 dark:text-slate-300 list-disc pl-4">
                  {selectedCluster.recommended_precautions.map((rec, i) => (
                    <li key={i}>{rec}</li>
                  ))}
                </ul>
              </div>
            </div>
          ) : (
            <p className="text-sm text-slate-500 dark:text-slate-400">
              Select a cluster below or click a node in the graph to inspect correlated signals.
            </p>
          )}
        </div>
      </div>

      {/* Category Distribution & Cluster List */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white dark:bg-[#172033] rounded-2xl p-5 border border-slate-200 dark:border-slate-700/80">
          <h2 className="text-lg font-bold text-slate-900 dark:text-white mb-4">
            Reported Scam Category Distribution
          </h2>
          {data?.category_distribution?.length ? (
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={data.category_distribution}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#334155" opacity={0.3} />
                  <XAxis dataKey="category" tick={{ fill: '#94A3B8', fontSize: 11 }} />
                  <YAxis allowDecimals={false} tick={{ fill: '#94A3B8', fontSize: 11 }} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: '#111827',
                      borderColor: '#334155',
                      borderRadius: '0.75rem',
                      color: '#F8FAFC',
                    }}
                  />
                  <Bar dataKey="count" fill="#6366F1" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <p className="text-sm text-slate-500 dark:text-slate-400">No distribution records yet.</p>
          )}
        </div>

        <div className="bg-white dark:bg-[#172033] rounded-2xl p-5 border border-slate-200 dark:border-slate-700/80 space-y-3">
          <h2 className="text-lg font-bold text-slate-900 dark:text-white">
            Campaign Clusters ({data?.clusters?.length || 0})
          </h2>
          <div className="space-y-2.5 max-h-64 overflow-y-auto pr-1">
            {data?.clusters?.map((cluster) => (
              <button
                key={cluster.cluster_uid}
                type="button"
                onClick={() => setSelectedCluster(cluster)}
                className={`w-full text-left p-3.5 rounded-xl border transition ${
                  selectedCluster?.cluster_uid === cluster.cluster_uid
                    ? 'border-[#6366F1] bg-[#6366F1]/10'
                    : 'border-slate-200 dark:border-slate-700 hover:border-[#6366F1]/50'
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="font-bold text-sm text-slate-900 dark:text-white">
                    {cluster.title}
                  </span>
                  <span className="text-xs font-mono text-[#06B6D4]">{cluster.report_count} reports</span>
                </div>
                <p className="text-xs text-slate-600 dark:text-slate-400 mt-1 line-clamp-2">
                  {cluster.summary}
                </p>
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Recent Consented / Verified Reports */}
      <div className="bg-white dark:bg-[#172033] rounded-2xl p-5 border border-slate-200 dark:border-slate-700/80">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-lg font-bold text-slate-900 dark:text-white flex items-center gap-2">
            <ShieldCheck className="w-5 h-5 text-green-500" />
            Recent Masked Threat Reports
          </h2>
          <span className="text-xs text-slate-500 dark:text-slate-400">
            Personal identifiers masked automatically
          </span>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-200 dark:border-slate-700 text-slate-500 dark:text-slate-400">
                <th className="py-2 pr-4">Report UID</th>
                <th className="py-2 pr-4">Modality</th>
                <th className="py-2 pr-4">Category</th>
                <th className="py-2 pr-4">Masked Summary</th>
                <th className="py-2 pr-4">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200 dark:divide-slate-800">
              {data?.reports?.map((rep) => (
                <tr key={rep.report_uid}>
                  <td className="py-2.5 pr-4 font-mono font-bold text-[#6366F1] dark:text-[#06B6D4]">
                    {rep.report_uid}
                  </td>
                  <td className="py-2.5 pr-4 uppercase font-semibold">{rep.modality}</td>
                  <td className="py-2.5 pr-4">{rep.scam_category}</td>
                  <td className="py-2.5 pr-4 text-slate-700 dark:text-slate-300 max-w-md truncate">
                    {rep.masked_summary}
                  </td>
                  <td className="py-2.5 pr-4">
                    <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded bg-slate-100 dark:bg-slate-800 font-semibold">
                      {rep.moderation_status}
                    </span>
                  </td>
                </tr>
              ))}
              {!data?.reports?.length && (
                <tr>
                  <td colSpan={5} className="py-4 text-center text-slate-500">
                    No reports available.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>

      <div className="p-3.5 rounded-xl bg-slate-100 dark:bg-[#111827] border border-slate-200 dark:border-slate-800 text-xs text-slate-600 dark:text-slate-400 flex items-center gap-2">
        <AlertTriangle className="w-4 h-4 text-amber-500 shrink-0" />
        Similarity scores and shared masked entities highlight correlated scam patterns for defensive awareness and triage; they do not establish legal guilt or attribute identity.
      </div>
    </div>
  );
};
