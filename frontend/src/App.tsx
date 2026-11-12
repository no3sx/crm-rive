import { Navigate, Route, Routes } from 'react-router'
import { Layout } from './components/Layout'
import { RequireAuth } from './components/RequireAuth'
import { AddItemPage } from './pages/AddItemPage'
import { DashboardPage } from './pages/DashboardPage'
import { ItemPage } from './pages/ItemPage'
import { LoginPage } from './pages/LoginPage'
import { LotPage } from './pages/LotPage'
import { PricesPage } from './pages/PricesPage'
import { RegisterPage } from './pages/RegisterPage'
import { SalesPage } from './pages/SalesPage'
import { ServicesPage } from './pages/ServicesPage'
import { SettingsPage } from './pages/SettingsPage'
import { SimulatorPage } from './pages/SimulatorPage'
import { StockPage } from './pages/StockPage'

export default function App() {
  return (
    <Routes>
      <Route path="/connexion" element={<LoginPage />} />
      <Route element={<RequireAuth />}>
        <Route element={<Layout />}>
          <Route index element={<DashboardPage />} />
          <Route path="stock" element={<StockPage />} />
          <Route path="stock/ajouter" element={<AddItemPage />} />
          <Route path="stock/:id" element={<ItemPage />} />
          <Route path="lots/:id" element={<LotPage />} />
          <Route path="ventes" element={<SalesPage />} />
          <Route path="prestations" element={<ServicesPage />} />
          <Route path="reglages" element={<SettingsPage />} />
          <Route path="registre" element={<RegisterPage />} />
          <Route path="simulateur" element={<SimulatorPage />} />
          <Route path="prix" element={<PricesPage />} />
        </Route>
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}
