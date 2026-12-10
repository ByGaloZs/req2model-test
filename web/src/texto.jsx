// errores.md escribe temas y cargas entre comillas invertidas: aquí se muestran como código.
export function ConCodigo({ texto }) {
  return (texto ?? '').split('`').map((trozo, n) => (n % 2 ? <code key={n}>{trozo}</code> : trozo))
}
