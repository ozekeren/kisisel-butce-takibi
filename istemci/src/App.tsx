import { BrowserRouter, Navigate, Route, Routes } from 'react-router';
import { KorunanRota } from './bilesenler/KorunanRota';
import { Yerlesim } from './bilesenler/Yerlesim';
import { AuthProvider, useAuth } from './context/AuthContext';
import { ButcelerSayfasi } from './sayfalar/ButcelerSayfasi';
import { GirisSayfasi } from './sayfalar/GirisSayfasi';
import { HesapDetaySayfasi } from './sayfalar/HesapDetaySayfasi';
import { HesaplarSayfasi } from './sayfalar/HesaplarSayfasi';
import { IslemFormuSayfasi } from './sayfalar/IslemFormuSayfasi';
import { IslemlerSayfasi } from './sayfalar/IslemlerSayfasi';
import { KategorilerSayfasi } from './sayfalar/KategorilerSayfasi';
import { KayitSayfasi } from './sayfalar/KayitSayfasi';
import { OzetSayfasi } from './sayfalar/OzetSayfasi';
import { RaporlarSayfasi } from './sayfalar/RaporlarSayfasi';
import { YonetimKategorilerSayfasi } from './sayfalar/YonetimKategorilerSayfasi';
import { YonetimPaneli } from './sayfalar/YonetimPaneli';

function AnaSayfaYonlendirici() {
  const { kullanici } = useAuth();
  if (kullanici?.rol === 'yonetici') {
    return <Navigate to="/yonetim" replace />;
  }
  return <OzetSayfasi />;
}

function BilinmeyenRota() {
  const { kullanici } = useAuth();
  return (
    <Navigate
      to={kullanici?.rol === 'yonetici' ? '/yonetim' : '/'}
      replace
    />
  );
}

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
            <Route path="/" element={<AnaSayfaYonlendirici />} />

            <Route
              path="/islemler"
              element={
                <KorunanRota rol="kullanici">
                  <IslemlerSayfasi />
                </KorunanRota>
              }
            />
            <Route
              path="/islemler/yeni"
              element={
                <KorunanRota rol="kullanici">
                  <IslemFormuSayfasi />
                </KorunanRota>
              }
            />
            <Route
              path="/islemler/:id"
              element={
                <KorunanRota rol="kullanici">
                  <IslemFormuSayfasi />
                </KorunanRota>
              }
            />
            <Route
              path="/hesaplar"
              element={
                <KorunanRota rol="kullanici">
                  <HesaplarSayfasi />
                </KorunanRota>
              }
            />
            <Route
              path="/hesaplar/:id"
              element={
                <KorunanRota rol="kullanici">
                  <HesapDetaySayfasi />
                </KorunanRota>
              }
            />
            <Route
              path="/kategoriler"
              element={
                <KorunanRota rol="kullanici">
                  <KategorilerSayfasi />
                </KorunanRota>
              }
            />
            <Route
              path="/butceler"
              element={
                <KorunanRota rol="kullanici">
                  <ButcelerSayfasi />
                </KorunanRota>
              }
            />
            <Route
              path="/raporlar"
              element={
                <KorunanRota rol="kullanici">
                  <RaporlarSayfasi />
                </KorunanRota>
              }
            />

            <Route
              path="/yonetim"
              element={
                <KorunanRota rol="yonetici">
                  <YonetimPaneli />
                </KorunanRota>
              }
            />
            <Route
              path="/yonetim/kategoriler"
              element={
                <KorunanRota rol="yonetici">
                  <YonetimKategorilerSayfasi />
                </KorunanRota>
              }
            />
          </Route>

          <Route path="*" element={<BilinmeyenRota />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}
