import "maplibre-gl/dist/maplibre-gl.css";
import "./style.css";
export const metadata = {
  title: "RuLive · Campus buses",
  description: "Independent Rutgers campus transit tracker",
};
export const viewport = {
  viewportFit: "cover",
  width: "device-width",
  initialScale: 1,
};
export default function Layout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
