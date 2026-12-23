import { ArrowLeft, ArrowRight, Clock3 } from "lucide-react";
import { Link } from "react-router-dom";

export default function ModulePage({ module }) {
  return (
    <section className="section-page" aria-labelledby="page-title">
      <Link to="/" className="back-link"><ArrowLeft size={18} aria-hidden="true" /> Volver a inicio</Link>
      <div className="section-heading">
        <h1 id="page-title" tabIndex={-1}>{module.title}</h1>
        <p>{module.description}</p>
      </div>
      <div className="module-detail surface">
        <img src={module.cover} width="768" height="576" alt="" decoding="async" className="detail-image" />
        <div className="detail-content">
          <div className="module-status"><Clock3 size={17} aria-hidden="true" /> En preparación</div>
          <h2>Muy pronto</h2>
          <p>{module.upcoming}</p>
          <Link className="primary-button" to="/memoria">Practicar memoria <ArrowRight size={18} aria-hidden="true" /></Link>
        </div>
      </div>
    </section>
  );
}
