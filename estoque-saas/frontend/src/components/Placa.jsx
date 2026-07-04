// Placa de endereço — assinatura visual do sistema.
// Renderiza "A-01-2-1" como segmentos, igual à etiqueta do porta-pallet.
export default function Placa({ codigo }) {
  if (!codigo) return null;
  const partes = codigo.split("-");
  return (
    <span className="placa" title={`Endereço ${codigo}`}>
      {partes.map((p, i) => (
        <span key={i}>{p}</span>
      ))}
    </span>
  );
}
