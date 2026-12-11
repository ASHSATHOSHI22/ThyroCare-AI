import React, { useEffect, useState } from 'react';
import { Link, NavLink, Outlet, useNavigate } from 'react-router-dom';
import {
  Activity,
  BarChart3,
  Bell,
  Calendar,
  ClipboardCheck,
  FileText,
  History,
  LayoutDashboard,
  LogOut,
  Menu,
  ScanSearch,
  ShieldCheck,
  Stethoscope,
  UserCircle,
  Users,
  X,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import api from '../services/api';
import { StatusBadge } from '../components/MedicalUI';

export default function DashboardLayout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [notifOpen, setNotifOpen] = useState(false);
  const [notifications, setNotifications] = useState([]);
  const [unreadCount, setUnreadCount] = useState(0);

  const isDoctor = user?.role === 'doctor';
  const doctorVerified = user?.doctor?.verification_status === 'verified';

  const patientLinks = [
    { to: '/patient/dashboard', label: 'Dashboard', icon: LayoutDashboard },
    { to: '/patient/ultrasound', label: 'Ultrasound Screening', icon: ScanSearch },
    { to: '/patient/reports', label: 'My Reports', icon: FileText },
    { to: '/patient/symptoms', label: 'Symptom Checker', icon: Activity },
    { to: '/patient/appointments', label: 'Appointments', icon: Calendar },
    { to: '/patient/history', label: 'Medical History', icon: History },
    { to: '/patient/profile', label: 'Profile & Security', icon: UserCircle },
    { to: '/model-insights', label: 'AI Model Insights', icon: BarChart3 },
  ];

  const doctorLinks = [
    { to: '/doctor/dashboard', label: 'Clinical Dashboard', icon: LayoutDashboard },
    { to: '/doctor/reports', label: 'Screening Reviews', icon: ClipboardCheck },
    { to: '/doctor/patients', label: 'Authorized Patients', icon: Users },
    { to: '/doctor/appointments', label: 'Appointments', icon: Calendar },
    { to: '/doctor/profile', label: 'Profile & Schedule', icon: UserCircle },
    { to: '/model-insights', label: 'AI Model Insights', icon: BarChart3 },
  ];

  const navLinks = isDoctor ? doctorLinks : patientLinks;

  const fetchNotifications = async () => {
    try {
      const res = await api.get('/notifications');
      setNotifications(res.data.notifications || []);
      setUnreadCount(res.data.unread_count || 0);
    } catch {
      // Non-blocking notification fetch
    }
  };

  useEffect(() => {
    fetchNotifications();
  }, []);

  const markRead = async (id) => {
    try {
      await api.patch(`/notifications/${id}`, { is_read: true });
      setNotifications((prev) => prev.map((n) => (n.id === id ? { ...n, is_read: true } : n)));
      setUnreadCount((c) => Math.max(0, c - 1));
    } catch {
      // Ignore
    }
  };

  const handleLogout = async () => {
    await logout();
    navigate('/login');
  };

  const SidebarContent = () => (
    <div className="flex h-full flex-col justify-between bg-slate-900 text-slate-100">
      <div>
        <div className="flex items-center justify-between border-b border-slate-800 px-5 py-4">
          <Link to="/" className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-teal-500 text-white shadow">
              <Stethoscope className="h-5 w-5" />
            </div>
            <div>
              <p className="font-display text-base font-bold tracking-tight text-white">ThyroCare AI</p>
              <p className="text-[11px] font-medium text-teal-300">
                {isDoctor ? 'Clinician Portal' : 'Patient Portal'}
              </p>
            </div>
          </Link>
          <button
            type="button"
            onClick={() => setSidebarOpen(false)}
            className="rounded-lg p-1 text-slate-400 hover:bg-slate-800 lg:hidden"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <nav className="space-y-1 px-3 py-4">
          {navLinks.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                onClick={() => setSidebarOpen(false)}
                className={({ isActive }) =>
                  `flex items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm font-medium transition ${
                    isActive
                      ? 'bg-teal-600 text-white shadow-sm'
                      : 'text-slate-300 hover:bg-slate-800 hover:text-white'
                  }`
                }
              >
                <Icon className="h-4 w-4 shrink-0" />
                <span>{item.label}</span>
              </NavLink>
            );
          })}
        </nav>
      </div>

      <div className="border-t border-slate-800 p-4">
        <div className="mb-3 rounded-xl bg-slate-800/80 p-3">
          <p className="truncate text-sm font-semibold text-white">{user?.full_name}</p>
          <p className="truncate text-xs text-slate-400">{user?.email}</p>
          <div className="mt-2 flex items-center gap-2">
            <span className="rounded-md bg-slate-700 px-2 py-0.5 text-[11px] font-medium text-teal-300">
              {isDoctor ? user?.doctor?.doctor_code : user?.patient?.patient_code}
            </span>
            {isDoctor && (
              <StatusBadge
                status={user?.doctor?.verification_status || 'pending'}
                label={doctorVerified ? 'Verified' : user?.doctor?.verification_status}
              />
            )}
          </div>
        </div>
        <button
          type="button"
          onClick={handleLogout}
          className="flex w-full items-center justify-center gap-2 rounded-xl border border-slate-700 px-3 py-2 text-sm font-medium text-slate-300 transition hover:bg-slate-800 hover:text-white"
        >
          <LogOut className="h-4 w-4" />
          Sign Out
        </button>
      </div>
    </div>
  );

  return (
    <div className="flex min-h-screen bg-slate-50">
      {/* Desktop Sidebar */}
      <aside className="hidden w-64 shrink-0 lg:block">
        <div className="sticky top-0 h-screen">
          <SidebarContent />
        </div>
      </aside>

      {/* Mobile Drawer */}
      {sidebarOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div className="fixed inset-0 bg-slate-900/60" onClick={() => setSidebarOpen(false)} />
          <div className="relative z-10 w-64 max-w-[80vw]">
            <SidebarContent />
          </div>
        </div>
      )}

      {/* Main Content */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-30 flex items-center justify-between border-b border-slate-200 bg-white/90 px-4 py-3 backdrop-blur sm:px-6">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setSidebarOpen(true)}
              className="rounded-lg border border-slate-200 p-2 text-slate-600 hover:bg-slate-50 lg:hidden"
            >
              <Menu className="h-5 w-5" />
            </button>
            <div className="hidden items-center gap-2 text-xs font-medium text-slate-500 sm:flex">
              <ShieldCheck className="h-4 w-4 text-teal-600" />
              <span>Secure HttpOnly Session • AI-Assisted Screening Portal</span>
            </div>
          </div>

          <div className="relative flex items-center gap-3">
            <Link
              to="/admin/verify-doctors"
              className="hidden rounded-lg border border-slate-200 px-2.5 py-1.5 text-xs font-medium text-slate-600 hover:bg-slate-50 md:inline-block"
            >
              Prototype Admin
            </Link>
            <button
              type="button"
              onClick={() => {
                setNotifOpen((o) => !o);
                fetchNotifications();
              }}
              className="relative rounded-xl border border-slate-200 bg-white p-2 text-slate-600 hover:bg-slate-50"
              aria-label="Notifications"
            >
              <Bell className="h-5 w-5" />
              {unreadCount > 0 && (
                <span className="absolute -right-1 -top-1 flex h-5 min-w-[20px] items-center justify-center rounded-full bg-teal-600 px-1 text-[10px] font-bold text-white">
                  {unreadCount}
                </span>
              )}
            </button>

            {notifOpen && (
              <div className="absolute right-0 top-12 z-40 w-80 rounded-2xl border border-slate-200 bg-white p-3 shadow-xl">
                <div className="mb-2 flex items-center justify-between border-b border-slate-100 pb-2">
                  <span className="text-sm font-semibold text-slate-900">Notifications</span>
                  <button
                    type="button"
                    onClick={() => setNotifOpen(false)}
                    className="text-xs text-slate-500 hover:text-slate-700"
                  >
                    Close
                  </button>
                </div>
                {notifications.length === 0 ? (
                  <p className="py-4 text-center text-xs text-slate-500">No notifications yet.</p>
                ) : (
                  <div className="max-h-72 space-y-2 overflow-y-auto">
                    {notifications.map((n) => (
                      <div
                        key={n.id}
                        onClick={() => !n.is_read && markRead(n.id)}
                        className={`cursor-pointer rounded-xl p-2.5 text-xs transition ${
                          n.is_read
                            ? 'bg-slate-50 text-slate-600'
                            : 'border border-teal-100 bg-teal-50/70 text-slate-900'
                        }`}
                      >
                        <p className="leading-snug">{n.message}</p>
                        <p className="mt-1 text-[10px] text-slate-400">
                          {new Date(n.created_at).toLocaleString()}
                        </p>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}
          </div>
        </header>

        <main className="mx-auto w-full max-w-7xl flex-1 p-4 sm:p-6">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
