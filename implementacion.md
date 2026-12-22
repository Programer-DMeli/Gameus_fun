# Guía de Implementación - Gameus

Esta guía paso a paso te ayudará a poner el código en cada archivo del proyecto. Empezaremos con las configuraciones más importantes y continuaremos con el resto de los componentes.

---

## Paso 1: Configuración de Variables de Entorno

El primer y paso más crítico es configurar las variables de entorno. El proyecto ya incluye un archivo `.env.example` con la estructura esperada.

### 1.1 Crear el archivo `.env`

Copia el `.env.example` a `.env` y ajusta los valores según tu entorno (especialmente `DATABASE_URL` si usas una base distinta).

**Archivo: `.env` (copiar desde `.env.example`)**

```env
# Gameus - Variables de Entorno
# Base de datos PostgreSQL
DATABASE_URL=postgresql://postgres:password@db:5432/gameus

# Redis para caché
REDIS_URL=redis://redis:6379/0

# Clave secreta para JWT (cambiar en producción)
SECRET_KEY=cambiar-por-clave-segura

# URL del frontend (para CORS)
FRONTEND_URL=http://localhost:5173
```

### 1.2 `backend/app/configs/settings.py`

Este archivo ya existe y lee las variables de entorno con `python-dotenv`. No requiere cambios si el `.env` está en la raíz del backend. Su contenido actual es:

```python
import os
from dotenv import load_dotenv

load_dotenv()

class Settings:
    DATABASE_URL: str = os.getenv("DATABASE_URL", "postgresql://postgres:password@db:5432/memorygame")
    REDIS_URL: str = os.getenv("REDIS_URL", "redis://redis:6379/0")
    SECRET_KEY: str = os.getenv("SECRET_KEY", "cambiar-por-clave-segura")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
```

**Nota:** Asegúrate de que el archivo `.env` esté en `backend/.env` o en la raíz del proyecto (el `docker-compose.yml` monta la raíz). Si está en la raíz, la carga funcionará correctamente.

---

## Paso 2: Configuración de la Base de Datos con SQLAlchemy

El proyecto usa SQLAlchemy para interactuar con PostgreSQL. Necesitas crear los modelos y la sesión de base de datos.

### 2.1 `backend/app/db.py` - Motor y sesión de base de datos

Crea este archivo para configurar el motor de SQLAlchemy:

```python
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from backend.app.configs.settings import Settings

settings = Settings()

engine = create_engine(settings.DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()
```

### 2.2 `backend/app/models/user.py` (ejemplo de modelo)

Define tus modelos aquí. Ejemplo básico:

```python
from backend.app.db import Base
from sqlalchemy import Column, Integer, String, Boolean
from datetime import datetime

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True)
    hashed_password = Column(String, index=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
```

### 2.3 Crear las tablas

Ejecutar `alembic init` o usar `Base.metadata.create_all(bind=engine)` al iniciar la aplicación para crear las tablas en la base de datos.

---

## Paso 3: Configuración del Backend FastAPI

### 3.1 `backend/app/main.py`

El archivo principal ya existe y crea la instancia de FastAPI. Asegúrate de incluir los routers aquí:

```python
from fastapi import FastAPI
from routes.categories import router as categories_router
from routes.game import router as game_router
from routes.scores import router as scores_router

app = FastAPI(title="Gameus API", version="1.0.0")

app.include_router(categories_router)
app.include_router(game_router)
app.include_router(scores_router)

@app.get("/")
def root():
    return {"message": "Bienvenido a Gameus"}
```

### 3.2 Los routers ya existen

Los routers de categorías, juego y puntuaciones ya están definidos en:
- `backend/app/routes/categories.py`
- `backend/app/routes/game.py`
- `backend/app/routes/scores.py`

No requieren modificaciones básicas, pero asegúrate de que las rutas coincidan con las esperadas en el frontend.

---

## Paso 4: Configuración del Frontend

### 4.1 `frontend/vite.config.js`

El archivo de configuración de Vite ya está listo. Solo verificar que la base sea la correcta:

```js
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  base: './',
})
```

### 4.2 `frontend/src/main.jsx`

Ya está configurado para renderizar la aplicación React:

```jsx
import { createRoot } from 'react-dom/client';
import App from './App.jsx';

const root = createRoot(document.getElementById('root'));
root.render(<App />);
```

### 4.3 `frontend/src/App.jsx`

Ya define las rutas principales:

```jsx
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import Home from './pages/Home.jsx';
import GamePage from './pages/GamePage.jsx';

function App() {
  return (
    <Router>
      <Routes>
        <Route path="/" element={<Home />} />
        <Route path="/game" element={<GamePage />} />
      </Routes>
    </Router>
  );
}
export default App;
```

### 4.4 `frontend/src/pages/Home.jsx`

Componente de inicio que selecciona categoría y navega al juego:

```jsx
import React from 'react';
import { useNavigate } from 'react-router-dom';
import { CategorySelector } from '../components/CategorySelector';

export const Home = () => {
  const navigate = useNavigate();

  const startGame = (category) => {
    navigate(`/game?category=${category}`);
  };

  return (
    <div className="home">
      <h1>Gameus - Juego de Memoria</h1>
      <p>Selecciona una categoría para comenzar:</p>
      <CategorySelector onSelect={startGame} />
    </div>
  );
};
```

### 4.5 `frontend/src/pages/GamePage.jsx`

Componente de la página del juego. Recibe la categoría de la ruta y renderiza el tablero:

```jsx
import React, { useState, useEffect } from 'react';
import { useSearchParams } from 'react-router-dom';
import { GameBoard } from '../components/GameBoard';
import { CategorySelector } from '../components/CategorySelector';

export const GamePage = () => {
  const [category, setCategory] = useState<string>('');
  const [cards, setCards] = useState<any[]>([]);
  const [flipped, setFlipped] = useState<Set<number>>(new Set());
  const [matched, setMatched] = useState<Set<number>>(new Set());
  const [moves, setMoves] = useState(0);
  const [timer, setTimer] = useState(0);
  const [timerId, setTimerId] = useState<NodeJS.Timeout | null>(null);
  const params = useSearchParams();
  const categoryFromRoute = params.get('category') || '';

  useEffect(() => {
    if (categoryFromRoute) {
      setCategory(categoryFromRoute);
    }
  }, [categoryFromRoute]);

  useEffect(() => {
    if (!category) return;
    // Fetch cards from backend API
    // placeholder: simulate cards
    const mockCards = Array.from({ length: 8 }, (_, i) => ({
      id: i,
      label: `item ${i}`,
    }));
    setCards(mockCards);
  }, [category]);

  const handleFlip = (id) => {
    setFlipped(prev => {
      const next = new Set(prev);
      next.add(id);
      return next;
    });
    setMoves(prev => prev + 1);
    // Lógica de match sencilla (placeholder)
    if (flipped.has(id)) {
      // check match
    }
  };

  return (
    <div className="game-page">
      <h2>Categoría: {category}</h2>
      <p>Movimientos: {moves}</p>
      <p>Tiempo: {timer} seg</p>
      <GameBoard cards={cards} onFlip={handleFlip} />
      <CategorySelector onSelect={() => {}} />
    </div>
  );
};
```

### 4.6 `frontend/src/components/CategorySelector.jsx`

Selector de categorías reutilizable:

```jsx
import React, { useState } from 'react';

const categories = ['animales', 'paises', 'ingles', 'figuras', 'frutas'];

export const CategorySelector = ({ onSelect }) => {
  return (
    <div className="category-selector">
      {categories.map((cat) => (
        <button
          key={cat}
          onClick={() => onSelect(cat)}
          className="category-btn"
        >
          {cat}
        </button>
      ))}
    </div>
  );
};
```

### 4.7 `frontend/src/components/GameBoard.jsx`

Tablero de juego que renderiza las cartas:

```jsx
import React from 'react';

interface CardProps {
  id: number;
  label: string;
  flipped: boolean;
  matched: boolean;
  onFlip: (id: number) => void;
}

export const GameBoard = ({ cards, onFlip }) => {
  return (
    <div className="game-board">
      {cards.map((card) => (
        <div
          key={card.id}
          className={`card ${card.flipped ? 'flipped' : ''} ${card.matched ? 'matched' : ''}`}
          onClick={() => onFlip(card.id)}
        >
          <span>{card.label}</span>
        </div>
      ))}
    </div>
  );
};
```

---

## Paso 5: Docker y docker-compose

### 5.1 `docker-compose.yml`

El archivo de docker-compose ya está configurado para levantar los cuatro servicios (frontend, backend, db, redis). Asegúrate de que las variables de entorno en el backend coincidan con los servicios:

```yaml
version: "3.9"
services:
  frontend:
    build:
      context: ./frontend
      dockerfile: Dockerfile
    ports:
      - "5173:5173"
    environment:
      - VITE_API_URL=http://backend:8000/api
    depends_on:
      - backend
    networks:
      - memorygame_net

  backend:
    build:
      context: ./backend
      dockerfile: Dockerfile
    ports:
      - "8000:8000"
    environment:
      - DATABASE_URL=postgresql://postgres:password@db:5432/gameus
      - REDIS_URL=redis://redis:6379/0
    depends_on:
      - db
      - redis
    networks:
      - memorygame_net

  db:
    image: postgres:15-alpine
    environment:
      - POSTGRES_DB=gameus
      - POSTGRES_USER=postgres
      - POSTGRES_PASSWORD=password
    volumes:
      - pg_data:/var/lib/postgresql/data
    networks:
      - memorygame_net

  redis:
    image: redis:7-alpine
    volumes:
      - redis_data:/data
    networks:
      - memorygame_net

volumes:
  pg_data:
  redis_data:

networks:
  memorygame_net:
    driver: bridge
```

### 5.2 Dockerfiles

- **Backend** (`backend/Dockerfile`): Ya está configurado para copiar `requirements.txt`, instalar dependencias y correr `uvicorn app.main:app`.
- **Frontend** (`frontend/Dockerfile`): Build stage con Node/Vite y etapa final con Nginx.

### 5.3 Ejecutar el proyecto

Desde la raíz del proyecto:

```bash
docker-compose up --build
```

Esto levantará:
- **Frontend** en `http://localhost:5173`
- **Backend** API en `http://localhost:8000`
- **PostgreSQL** en `puerto 5432`
- **Redis** en `puerto 6379`

---

## Próximos pasos (futuras guías)

- Implementar lógica completa de emparejamiento de cartas en el backend y frontend.
- Agregar autenticación JWT usando `settings.py`.
- Conectar la API real en `GamePage.jsx` en lugar de los mock cards.
- Estilos CSS personalizados.

---

*Esta guía cubre las configuraciones iniciales más importantes. Cada paso incluye el código necesario para los archivos clave del proyecto. Sigue el orden y asegúrate de que los archivos `.env` y `docker-compose.yml` tengan las valores correctos para tu entorno.*