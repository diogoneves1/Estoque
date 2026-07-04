import { BrowserRouter, Routes, Route, NavLink, Navigate, useNavigate } from "react-router-dom";
import { getToken, setToken } from "./api";
import Login from "./pages/Login";
import Movimentar from "./pages/Movimentar";
import Saldos from "./pages/Saldos";
import Produtos from "./pages/Produtos";
import Enderecos from "./pages/Enderecos";

const Icon = {
  mov: (
    <svg viewBox="0 0 24 24" fill="none" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M7 16V4M7 4L3 8M7 4l4 4" /><path d="M17 8v12m0 0l4-4m-4 4l-4-4" />
    </svg>
  ),
  saldo: (
    <svg viewBox="0 0 24 24" fill="none" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <circle cx="11" cy="11" r="7" /><path d="m21 21-4.3-4.3" />
    </svg>
  ),
  prod: (
    <svg viewBox="0 0 24 24" fill="none" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M21 8l-9-5-9 5v8l9 5 9-5V8z" /><path d="M3 8l9 5 9-5M12 13v8" />
    </svg>
  ),
  end: (
    <svg viewBox="0 0 24 24" fill="none" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <rect x="3" y="3" width="7" height="7" rx="1" /><rect x="14" y="3" width="7" height="7" rx="1" />
      <rect x="3" y="14" width="7" height="7" rx="1" /><rect x="14" y="14" width="7" height="7" rx="1" />
    </svg>
  ),
};

function Brand() {
  return (
    <div className="brand">
      posição<span className="dot">.</span>
      <small>WMS</small>
    </div>
  );
}

function Layout({ children }) {
  const navigate = useNavigate();
  const sair = () => {
    setToken(null);
    navigate("/login");
  };

  const links = [
    { to: "/movimentar", label: "Movimentar", icon: Icon.mov },
    { to: "/saldos", label: "Saldos", icon: Icon.saldo },
    { to: "/produtos", label: "Produtos", icon: Icon.prod },
    { to: "/enderecos", label: "Endereços", icon: Icon.end },
  ];

  return (
    <div className="shell">
      <aside className="sidebar">
        <Brand />
        <nav>
          {links.map((l) => (
            <NavLink key={l.to} to={l.to} className={({ isActive }) => `nav-link${isActive ? " active" : ""}`}>
              <span className="nav-ind" />
              {l.label}
            </NavLink>
          ))}
        </nav>
        <div className="sidebar-foot">
          <strong>Conectado</strong>
          <button onClick={sair}>Sair</button>
        </div>
      </aside>

      <main className="main">{children}</main>

      <nav className="bottom-nav">
        {links.map((l) => (
          <NavLink key={l.to} to={l.to} className={({ isActive }) => (isActive ? "active" : "")}>
            {l.icon}
            {l.label}
          </NavLink>
        ))}
      </nav>
    </div>
  );
}

function Protegida({ children }) {
  if (!getToken()) return <Navigate to="/login" replace />;
  return <Layout>{children}</Layout>;
}

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={<Login />} />
        <Route path="/movimentar" element={<Protegida><Movimentar /></Protegida>} />
        <Route path="/saldos" element={<Protegida><Saldos /></Protegida>} />
        <Route path="/produtos" element={<Protegida><Produtos /></Protegida>} />
        <Route path="/enderecos" element={<Protegida><Enderecos /></Protegida>} />
        <Route path="*" element={<Navigate to="/movimentar" replace />} />
      </Routes>
    </BrowserRouter>
  );
}
