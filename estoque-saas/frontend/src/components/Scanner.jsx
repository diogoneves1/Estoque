// Leitor de código de barras/QR pela câmera do celular.
// Usa html5-qrcode — dispensa coletor dedicado.
import { useEffect, useRef } from "react";
import { Html5Qrcode } from "html5-qrcode";

export default function Scanner({ aoLer, aoFechar }) {
  const ref = useRef(null);

  useEffect(() => {
    const leitor = new Html5Qrcode("leitor");
    ref.current = leitor;
    leitor
      .start(
        { facingMode: "environment" },
        { fps: 10, qrbox: { width: 240, height: 140 } },
        (texto) => {
          leitor.stop().catch(() => {});
          aoLer(texto.trim());
        }
      )
      .catch(() => aoFechar("Não foi possível acessar a câmera."));

    return () => {
      ref.current?.stop().catch(() => {});
    };
  }, []);

  return <div id="leitor" />;
}
