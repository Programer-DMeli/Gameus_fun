import { ArrowLeft, Layers3 } from "lucide-react";
import { Link } from "react-router-dom";
import CategorySelector from "../components/CategorySelector";

export default function MemoryPage() {
  return (
    <section className="section-page" aria-labelledby="page-title">
      <Link to="/" className="back-link"><ArrowLeft size={18} aria-hidden="true" /> Volver a inicio</Link>
      <div className="section-heading">
        <span className="section-icon tone-lavender"><Layers3 size={27} strokeWidth={1.8} aria-hidden="true" /></span>
        <h1 id="page-title" tabIndex={-1}>Memoria visual</h1>
        <p>Elige una categoría, voltea las cartas y encuentra todas las parejas.</p>
      </div>
      <CategorySelector />
    </section>
  );
}
