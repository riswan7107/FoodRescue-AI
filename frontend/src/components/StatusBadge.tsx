import React from 'react';
import { CheckCircle2, Clock, AlertTriangle, ShieldCheck, Building2, XCircle, PhoneOff } from 'lucide-react';

export const VerificationBadge: React.FC<{ status: string }> = ({ status }) => {
  const styles: Record<string, { cls: string; icon: React.ReactNode }> = {
    Verified: {
      cls: 'bg-[#DCFCE7] text-[#15803D] border-[#86EFAC]',
      icon: <ShieldCheck className="w-3.5 h-3.5" />,
    },
    'Official Source': {
      cls: 'bg-blue-50 text-[#2563EB] border-blue-200',
      icon: <Building2 className="w-3.5 h-3.5" />,
    },
    'Publicly Listed': {
      cls: 'bg-slate-100 text-slate-700 border-slate-200',
      icon: <CheckCircle2 className="w-3.5 h-3.5" />,
    },
    'Pending Verification': {
      cls: 'bg-amber-50 text-amber-800 border-amber-200',
      icon: <Clock className="w-3.5 h-3.5" />,
    },
    'Contact Unavailable': {
      cls: 'bg-orange-50 text-orange-800 border-orange-200',
      icon: <PhoneOff className="w-3.5 h-3.5" />,
    },
    'Temporarily Inactive': {
      cls: 'bg-slate-100 text-slate-500 border-slate-200',
      icon: <Clock className="w-3.5 h-3.5" />,
    },
    Rejected: {
      cls: 'bg-red-50 text-[#DC2626] border-red-200',
      icon: <XCircle className="w-3.5 h-3.5" />,
    },
  };
  const cfg = styles[status] || styles['Publicly Listed'];
  return (
    <span className={`inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-medium border ${cfg.cls}`}>
      {cfg.icon}
      {status}
    </span>
  );
};

export const SafetyBadge: React.FC<{ status: string }> = ({ status }) => {
  let cls = 'bg-slate-100 text-slate-700 border-slate-200';
  let icon = <Clock className="w-3.5 h-3.5" />;

  if (status.includes('Information Complete')) {
    cls = 'bg-[#DCFCE7] text-[#15803D] border-[#86EFAC]';
    icon = <CheckCircle2 className="w-3.5 h-3.5" />;
  } else if (status.includes('Potentially Suitable')) {
    cls = 'bg-blue-50 text-[#2563EB] border-blue-200';
    icon = <CheckCircle2 className="w-3.5 h-3.5" />;
  } else if (status.includes('High Concern') || status.includes('Expired')) {
    cls = 'bg-red-50 text-[#DC2626] border-red-200';
    icon = <XCircle className="w-3.5 h-3.5" />;
  } else if (status.includes('Manual Inspection') || status.includes('Insufficient')) {
    cls = 'bg-amber-50 text-amber-800 border-amber-200';
    icon = <AlertTriangle className="w-3.5 h-3.5" />;
  }

  return (
    <span className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold border ${cls}`}>
      {icon}
      {status}
    </span>
  );
};

export const LifecycleBadge: React.FC<{ status: string }> = ({ status }) => {
  const map: Record<string, string> = {
    Completed: 'bg-[#DCFCE7] text-[#15803D] border-[#86EFAC]',
    Delivered: 'bg-emerald-50 text-emerald-700 border-emerald-200',
    Collected: 'bg-teal-50 text-teal-700 border-teal-200',
    'Pickup Scheduled': 'bg-blue-50 text-[#2563EB] border-blue-200',
    Accepted: 'bg-blue-50 text-[#2563EB] border-blue-200',
    'Offer Sent': 'bg-indigo-50 text-indigo-700 border-indigo-200',
    'Ready for Organisation Matching': 'bg-green-50 text-green-700 border-green-200',
    'Pending Human Review': 'bg-amber-50 text-amber-800 border-amber-200',
    'AI Screening': 'bg-sky-50 text-sky-700 border-sky-200',
    Draft: 'bg-slate-100 text-slate-600 border-slate-200',
    Expired: 'bg-red-50 text-[#DC2626] border-red-200',
    Rejected: 'bg-red-50 text-[#DC2626] border-red-200',
    Cancelled: 'bg-slate-100 text-slate-500 border-slate-200',
  };
  return (
    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border ${map[status] || 'bg-slate-100 text-slate-700 border-slate-200'}`}>
      {status}
    </span>
  );
};
