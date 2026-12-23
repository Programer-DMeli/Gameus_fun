
import { useNavigate } from "react-router-dom";
import CategorySelector from "../components/CategorySelector";

export default function Home() {
  const navigate = useNavigate();

  const handleSelectCategory = (category) => {
    navigate(`/game?category=${encodeURIComponent(category)}`);
  };

  return (
    <div className="home-page">
      <h1 className="home-title">Gameus - Memoria</h1>
      <CategorySelector onSelectCategory={handleSelectCategory} />
    </div>
  );
}