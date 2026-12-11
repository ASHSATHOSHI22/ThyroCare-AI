import React from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { AuthProvider } from './context/AuthContext';
import ProtectedRoute from './components/ProtectedRoute';
import DashboardLayout from './layouts/DashboardLayout';

import SplashPage from './pages/Splash/SplashPage';
import LandingPage from './pages/Landing/LandingPage';
import LoginPage from './pages/Auth/LoginPage';
import RegisterPatientPage from './pages/Auth/RegisterPatientPage';
import RegisterDoctorPage from './pages/Auth/RegisterDoctorPage';
import ForgotPasswordPage from './pages/Auth/ForgotPasswordPage';
import AdminVerificationPage from './pages/Auth/AdminVerificationPage';

import PatientDashboard from './pages/Patient/PatientDashboard';
import UltrasoundUploadPage from './pages/Patient/UltrasoundUploadPage';
import ReportsListPage from './pages/Patient/ReportsListPage';
import ReportDetailPage from './pages/Patient/ReportDetailPage';
import SymptomCheckerPage from './pages/Patient/SymptomCheckerPage';
import AppointmentsPage from './pages/Patient/AppointmentsPage';
import MedicalHistoryPage from './pages/Patient/MedicalHistoryPage';
import PatientProfilePage from './pages/Patient/PatientProfilePage';

import DoctorDashboard from './pages/Doctor/DoctorDashboard';
import DoctorReportsPage from './pages/Doctor/DoctorReportsPage';
import DoctorReviewPage from './pages/Doctor/DoctorReviewPage';
import DoctorPatientsPage from './pages/Doctor/DoctorPatientsPage';
import DoctorAppointmentsPage from './pages/Doctor/DoctorAppointmentsPage';
import DoctorProfilePage from './pages/Doctor/DoctorProfilePage';

import ModelInsightsPage from './pages/Common/ModelInsightsPage';

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<SplashPage />} />
          <Route path="/landing" element={<LandingPage />} />
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register/patient" element={<RegisterPatientPage />} />
          <Route path="/register/doctor" element={<RegisterDoctorPage />} />
          <Route path="/forgot-password" element={<ForgotPasswordPage />} />
          <Route path="/admin/verify-doctors" element={<AdminVerificationPage />} />
          <Route path="/model-insights" element={<ModelInsightsPage />} />

          {/* Patient Portal */}
          <Route
            element={
              <ProtectedRoute allowedRoles={['patient']}>
                <DashboardLayout />
              </ProtectedRoute>
            }
          >
            <Route path="/patient/dashboard" element={<PatientDashboard />} />
            <Route path="/patient/ultrasound" element={<UltrasoundUploadPage />} />
            <Route path="/patient/reports" element={<ReportsListPage />} />
            <Route path="/patient/reports/:reportId" element={<ReportDetailPage />} />
            <Route path="/patient/symptoms" element={<SymptomCheckerPage />} />
            <Route path="/patient/appointments" element={<AppointmentsPage />} />
            <Route path="/patient/history" element={<MedicalHistoryPage />} />
            <Route path="/patient/profile" element={<PatientProfilePage />} />
          </Route>

          {/* Doctor Portal */}
          <Route
            element={
              <ProtectedRoute allowedRoles={['doctor']}>
                <DashboardLayout />
              </ProtectedRoute>
            }
          >
            <Route path="/doctor/dashboard" element={<DoctorDashboard />} />
            <Route path="/doctor/reports" element={<DoctorReportsPage />} />
            <Route path="/doctor/reports/:reportId" element={<DoctorReviewPage />} />
            <Route path="/doctor/patients" element={<DoctorPatientsPage />} />
            <Route path="/doctor/appointments" element={<DoctorAppointmentsPage />} />
            <Route path="/doctor/profile" element={<DoctorProfilePage />} />
          </Route>

          <Route path="*" element={<Navigate to="/landing" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}
