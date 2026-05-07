import React, { useState } from "react";
import { BrowserRouter, Routes, Route } from "react-router-dom";
import { ThemeProvider } from "./context/ThemeContext";
import { LanguageProvider } from "./context/LanguageContext";
import Navbar from "./components/Navbar";
import HeroSection from "./components/HeroSection";
import SocialProof from "./components/SocialProof";
import AboutSection from "./components/AboutSection";
import ProductCatalog from "./components/ProductCatalog";
import WhyChooseUs from "./components/WhyChooseUs";
import ServiceArea from "./components/ServiceArea";
import Testimonials from "./components/Testimonials";
import WholesaleCTA from "./components/WholesaleCTA";
import ContactSection from "./components/ContactSection";
import Footer from "./components/Footer";
import FloatingWhatsApp from "./components/FloatingWhatsApp";
import Analytics from "./components/Analytics";
import SEOHead from "./components/SEOHead";
import AdminLogin from "./pages/AdminLogin";
import AdminPanel from "./pages/AdminPanel";
import "./App.css";

const LandingPage = () => (
  <main>
    <HeroSection />
    <SocialProof />
    <AboutSection />
    <ProductCatalog />
    <WhyChooseUs />
    <ServiceArea />
    <Testimonials />
    <WholesaleCTA />
    <ContactSection />
    <Footer />
    <FloatingWhatsApp />
  </main>
);

const AdminRoute = () => {
  const [isAuth, setIsAuth] = useState(() => !!localStorage.getItem("az-admin-token"));
  return isAuth
    ? <AdminPanel onLogout={() => setIsAuth(false)} />
    : <AdminLogin onLogin={() => setIsAuth(true)} />;
};

function App() {
  return (
    <ThemeProvider>
      <LanguageProvider>
        <Analytics />
        <SEOHead />
        <div className="App">
          <BrowserRouter>
            <Routes>
              <Route
                path="/"
                element={
                  <>
                    <Navbar />
                    <LandingPage />
                  </>
                }
              />
              <Route path="/admin" element={<AdminRoute />} />
            </Routes>
          </BrowserRouter>
        </div>
      </LanguageProvider>
    </ThemeProvider>
  );
}

export default App;
