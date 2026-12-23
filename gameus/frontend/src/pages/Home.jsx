import { ArrowUpRight } from "lucide-react";
import { Link } from "react-router-dom";
import { modules } from "../modules";

export default function Home() {
  return (
    <section className="home-page" aria-labelledby="page-title">
      <div className="home-heading">
        <h1 id="page-title" tabIndex={-1}>Juega y aprende</h1>
        <p>Elige un reto y descubre algo nuevo cada día</p>
      </div>
      <div className="module-grid">
        {modules.map(({ path, title, description, cover }, index) => (
          <Link key={path} to={path} className="module-card">
            <div className="module-image">
              <img src={cover} alt="" width="768" height="576" decoding="async" loading={index > 1 ? "lazy" : "eager"} />
            </div>
            <div className="module-card-body">
              <h2>{title}</h2>
              <p>{description}</p>
              <span className="card-arrow" aria-hidden="true"><ArrowUpRight size={20} strokeWidth={1.9} /></span>
            </div>
          </Link>
        ))}
      </div>
    </section>
  );
}
