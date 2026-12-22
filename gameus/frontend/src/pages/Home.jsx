import { Navigate } from "react-router-dom";
import CategorySelector from "../components/CategorySelector";

export default function Home() {
  return <CategorySelector onSelectCategory={/* navega a /game?category=... */} />;
}