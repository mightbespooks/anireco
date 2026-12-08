import { BrowserRouter, Routes, Route } from 'react-router';
import Main from './components/Main';
import Presets from './components/Presets/Presets';
import Header from '@/components/Header/Header';
import './App.css'

function App() {
  return (
    <div>
      <BrowserRouter>
        <Header />
        <Routes>
            <Route path="/" element={<Main />} />
            <Route path="/presets" element={<Presets />} />
        </Routes>
      </BrowserRouter>
    </div>
  )
}

export default App