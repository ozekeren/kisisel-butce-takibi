import { BrowserRouter, Navigate, Route, Routes } from 'react-router';
import { KorunanRota } from './bilesenler/KorunanRota';
import { Yerlesim } from './bilesenler/Yerlesim';
import { AuthProvider } from './context/AuthContext';
import { ButcelerSayfasi } from './sayfalar/ButcelerSayfasi';
import { GirisSayfasi } from './sayfalar/GirisSayfasi';
import { HesaplarSayfasi } from './sayfalar/HesaplarSayfasi';
import { IslemFormuSayfasi } from './sayfalar/IslemFormuSayfasi';
import { IslemlerSayfasi } from './sayfalar/IslemlerSayfasi';
import { KayitSayfasi } from './sayfalar/KayitSayfasi';
import { OzetSayfasi } from './sayfalar/OzetSayfasi';
import { YonetimPaneli } from './sayfalar/YonetimPaneli';

export function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/giris" element={<GirisSayfasi />} />
          <Route path="/kayit" element={<KayitSayfasi />} />

          <Route
            element={
              <KorunanRota>
                <Yerlesim />
              </KorunanRota>
            }
          >
            <Route path="/" element={<OzetSayfasi />} />
            <Route path="/islemler" element={<IslemlerSayfasi />} />
            <Route path="/islemler/yeni" element={<IslemFormuSayfasi />} />
            <Route path="/islemler/:id" element={<IslemFormuSayfasi />} />
            <Route path="/hesaplar" element={<HesaplarSayfasi />} />
            <Route path="/butceler" element={<ButcelerSayfasi />} />
            <Route
              path="/yonetim"
              element={
                <KorunanRota rol="yonetici">
                  <YonetimPaneli />
                </KorunanRota>
              }
            />
          </Route>

          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}
