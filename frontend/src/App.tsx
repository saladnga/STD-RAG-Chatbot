import { Suspense, lazy } from "react";
import { BrowserRouter as Router, Routes, Route } from "react-router-dom";
import { ConfigProvider, App as AntApp, Spin } from "antd";
import Header from "./components/Header";
import Footer from "./components/Footer";

// Route-level code splitting - each page ships as its own chunk, fetched only when visited, instead of one bundle with every page up front.
const Login = lazy(() => import("./pages/Login"));
const Signup = lazy(() => import("./pages/Signup"));
const HomePage = lazy(() => import("./pages/HomePage"));
const Profile = lazy(() => import("./pages/Profile"));
const ChatLayout = lazy(() => import("./pages/ChatLayout"));
const ForgotPassword = lazy(() => import("./pages/ForgotPassword"));
const NotFound = lazy(() => import("./pages/NotFound"));
const About = lazy(() => import("./pages/About"));

function App() {
  return (
    <ConfigProvider
      theme={{
        token: {
          colorPrimary: "#c8102e",
          colorPrimaryHover: "#a00d25", // darker on hover, like the Tailwind buttons
          colorPrimaryActive: "#a00d25",
          controlItemBgHover: "#ece8e1", // dropdown option hover = troy-surface, not grey
          controlItemBgActive: "#dcd6cc", // selected option = troy-line, not pink
          colorBgContainer: "#ffffff",
          colorBgElevated: "#ffffff",
          colorBgLayout: "#f5f3ee",
          colorBorder: "#dcd6cc",
          colorText: "#1c1917",
          colorLink: "#c8102e",
          colorLinkHover: "#a00d25",
          colorLinkActive: "#a00d25",
          borderRadius: 0,
          fontFamily: "'Mona Sans Variable', system-ui, sans-serif",
        },
      }}
    >
      <AntApp>
        <Router>
          <Header />
          <Suspense
            fallback={
              <div
                style={{
                  display: "flex",
                  justifyContent: "center",
                  padding: "4rem",
                }}
              >
                <Spin size="large" />
              </div>
            }
          >
            <Routes>
              <Route path="/" element={<HomePage />} />
              <Route path="/login" element={<Login />} />
              <Route path="/signup" element={<Signup />} />
              <Route path="/forgot-password" element={<ForgotPassword />} />
              <Route path="/chat" element={<ChatLayout />} />
              <Route path="/profile" element={<Profile />} />
              <Route path="/about" element={<About />} />
              <Route path="*" element={<NotFound />} />
            </Routes>
          </Suspense>
          <Footer />
        </Router>
      </AntApp>
    </ConfigProvider>
  );
}

export default App;
