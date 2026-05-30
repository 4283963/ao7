import { BrowserRouter as Router, Routes, Route } from "react-router-dom"
import Layout from "@/components/Layout"
import Dashboard from "@/pages/Dashboard"
import Topology from "@/pages/Topology"
import Detail from "@/pages/Detail"

export default function App() {
  return (
    <Router>
      <Layout>
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/topology" element={<Topology />} />
          <Route path="/detail/:id" element={<Detail />} />
        </Routes>
      </Layout>
    </Router>
  )
}
