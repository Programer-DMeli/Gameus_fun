import { useEffect, useState } from "react";
import { Apple, ArrowUpRight, Cat, CircleAlert, Globe, Languages, Layers3, Shapes } from "lucide-react";
import { Link } from "react-router-dom";
import axios from "axios";

export const categoriesInfo = {
  animales: { name: "Animales", description: "Recuerda a tus animales favoritos.", icon: Cat, tone: "lavender" },
  paises: { name: "Países", description: "Reconoce banderas del mundo.", icon: Globe, tone: "blue" },
  ingles: { name: "Inglés", description: "Practica palabras del día a día.", icon: Languages, tone: "teal" },
  figuras: { name: "Figuras", description: "Asocia formas y colores.", icon: Shapes, tone: "amber" },
  frutas: { name: "Frutas", description: "Encuentra cada par de frutas.", icon: Apple, tone: "rose" },
};

export function categoryInfo(category) {
  return categoriesInfo[category] || { name: category, description: "Encuentra todas las parejas.", icon: Layers3, tone: "lavender" };
}

export default function CategorySelector() {
  const [categories, setCategories] = useState(null);
  const [error, setError] = useState(false);
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    setCategories(null);
    setError(false);
    axios.get("/api/categories", { signal: controller.signal })
      .then(({ data }) => {
        if (!controller.signal.aborted) setCategories(data);
      })
      .catch(() => {
        if (!controller.signal.aborted) setError(true);
      });
    return () => controller.abort();
  }, [attempt]);

  if (error) {
    return (
      <div className="state-panel surface" role="alert">
        <CircleAlert size={29} aria-hidden="true" />
        <h2>No pudimos cargar las categorías</h2>
        <p>Comprueba tu conexión y vuelve a intentarlo.</p>
        <button className="primary-button" onClick={() => setAttempt((value) => value + 1)}>Reintentar</button>
      </div>
    );
  }

  if (categories === null) {
    return <div className="state-panel surface" role="status"><span className="spinner" aria-hidden="true" /> Cargando categorías…</div>;
  }

  if (!categories.length) {
    return <div className="state-panel surface" role="status"><Layers3 size={30} aria-hidden="true" /><h2>Aún no hay categorías disponibles</h2><button className="secondary-button" onClick={() => setAttempt((value) => value + 1)}>Actualizar</button></div>;
  }

  return (
    <div className="category-grid">
      {categories.map((category) => {
        const { name, description, icon: Icon, tone } = categoryInfo(category);
        return (
          <Link key={category} className="category-card surface" to={`/game?category=${encodeURIComponent(category)}`}>
            <span className={`category-icon tone-${tone}`}><Icon size={34} strokeWidth={1.65} aria-hidden="true" /></span>
            <div className="category-info"><h2>{name}</h2><p>{description}</p></div>
            <span className="card-arrow" aria-hidden="true"><ArrowUpRight size={20} /></span>
          </Link>
        );
      })}
    </div>
  );
}
