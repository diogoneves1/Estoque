// Cliente da API — todas as chamadas ao backend passam por aqui.
const BASE = import.meta.env.VITE_API_URL || "http://localhost:8000";

export function getToken() {
  return localStorage.getItem("token");
}

export function setToken(t) {
  if (t) localStorage.setItem("token", t);
  else localStorage.removeItem("token");
}

async function req(path, { method = "GET", body } = {}) {
  const headers = { "Content-Type": "application/json" };
  const token = getToken();
  if (token) headers.Authorization = `Bearer ${token}`;

  const res = await fetch(`${BASE}${path}`, {
    method,
    headers,
    body: body ? JSON.stringify(body) : undefined,
  });

  if (res.status === 401) {
    setToken(null);
    window.location.href = "/login";
    throw new Error("Sessão expirada. Entre novamente.");
  }

  const data = await res.json().catch(() => null);
  if (!res.ok) {
    const msg =
      typeof data?.detail === "string"
        ? data.detail
        : "Não foi possível completar a operação.";
    throw new Error(msg);
  }
  return data;
}

export const api = {
  login: (email, senha) =>
    req("/auth/login", { method: "POST", body: { email, senha } }),

  produtos: (busca) =>
    req(`/produtos${busca ? `?busca=${encodeURIComponent(busca)}` : ""}`),
  criarProduto: (dados) => req("/produtos", { method: "POST", body: dados }),
  criarLote: (dados) => req("/produtos/lotes", { method: "POST", body: dados }),

  enderecos: (rua) =>
    req(`/enderecos${rua ? `?rua=${encodeURIComponent(rua)}` : ""}`),
  criarEndereco: (dados) => req("/enderecos", { method: "POST", body: dados }),

  saldos: ({ sku, rua } = {}) => {
    const p = new URLSearchParams();
    if (sku) p.set("sku", sku);
    if (rua) p.set("rua", rua);
    const q = p.toString();
    return req(`/saldos${q ? `?${q}` : ""}`);
  },

  movimentar: (dados) => req("/movimentacoes", { method: "POST", body: dados }),
  movimentacoes: () => req("/movimentacoes?limite=50"),
};
