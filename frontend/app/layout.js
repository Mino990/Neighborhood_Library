import "./globals.css";

export const metadata = {
  title: "Neighborhood Library",
  description: "Manage members, books, and loans",
};

export default function RootLayout({ children }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
