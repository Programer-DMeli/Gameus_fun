
import { useNavigate } from "react-router-dom";
import CategorySelector from "../components/CategorySelector";

export default function Home() {
  return (
    <div className="home-page">
      <h1 className="home-title">Gameus - Memoria</h1>
      <CategorySelector onSelectCategory={/* navega a /game?category=... */} />
    </div>
  );
}