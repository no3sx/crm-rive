import { Navigate, Route, Routes } from 'react-router'
import { Layout } from './components/Layout'
import { RequireAuth } from './components/RequireAuth'
import { AddItemPage } from './pages/AddItemPage'
import { HomePage } from './pages/HomePage'
import { ItemPage } from './pages/ItemPage'
import { LoginPage } from './pages/LoginPage'
import { LotPage } from './pages/LotPage'
import { SalesPage } from './pages/SalesPage'
import { StockPage } from './pages/StockPage'

export default function App() {
  return (
    <Routes>
      <Route path="/connexion" element={<LoginPage />} />
      <Route element={<RequireAuth />}>
        <Route element={<Layout />}>
          <Route index element={<HomePage />} />
          <Route path="stock" element={<StockPage />} />
          <Route path="stock/ajouter" element={<AddItemPage />} />
          <Route path="stock/:id" element={<ItemPage />} />
          <Route path="lots/:id" element={<LotPage />} />
          <Route path="ventes" element={<SalesPage />} />
        </Route>
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}
